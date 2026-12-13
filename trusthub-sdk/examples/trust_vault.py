"""Trust Vault: let a model work on sensitive text without seeing the sensitive parts.

All people, numbers and companies here are invented. Run it with:

    python examples/trust_vault.py
"""

import tempfile
from pathlib import Path

from trusthub import DIDResolver, LedgerStore, TrustAgent, load_policy_file
from trusthub.exceptions import VaultAccessDeniedError
from trusthub.vault import (
    FieldNameResolver,
    FieldRuleResolver,
    KnownValuesResolver,
    PatternResolver,
    StreamingDetokenizer,
    TrustVault,
    verify_vault_audit,
)

SAMPLES = {
    "Benefits caseworker": (
        "Applicant: Rosa Lindqvist, SSN 531-28-4417, DOB 02/19/1974. Rent went up in May and she "
        "asks whether her housing benefit changes."
    ),
    "311 and court": (
        "Caller at 418 Oak Hollow Dr reports a blocked drain. Same address as Case No. 24-CR-001873."
    ),
    "Hospital note": "Pt seen by Dr. Alan Reyes, MRN A-883120. Follow up in two weeks, call (704) 555-0186.",
    "Bank chat": "My card 4111 1111 1111 1111 was charged twice, email me at rosa.l@mailbox.example",
}


def model(prompt: str) -> str:
    """Stands in for an outside AI model. It only ever receives the prompt below."""
    return f"Summary: {prompt}"


def main() -> None:
    folder = Path(tempfile.mkdtemp())
    resolver = DIDResolver()

    def identity(kind: str) -> TrustAgent:
        return TrustAgent.create(
            org="acme", entity_type=kind, resolver=resolver, audit_path=folder / "audit.db"
        )

    service, agent, alice, bob = (
        identity(kind) for kind in ("organization", "agent", "human", "human")
    )
    vault = TrustVault(
        service,
        resolver,
        LedgerStore(path=folder / "ledger.db"),
        policy=load_policy_file(Path(__file__).parent / "vault_policy.yaml"),
        resolvers=[
            PatternResolver(strict=True),
            FieldNameResolver(),
            KnownValuesResolver({"ORG": ["Northwind Traders"]}),
            FieldRuleResolver({"$.vendor.bank_account": "ACCOUNT", "$.lines[*].price": "AMOUNT"}),
        ],
        approvals_required=2,
    )

    for title, text in SAMPLES.items():
        with vault.session(agent) as session:
            prompt = session.tokenize(text)
            answer = model(prompt)
            print(f"\n{title}\n  model sees:  {prompt}\n  staff sees:  {session.restore(answer, alice)}")

    print("\nPurchase order: the agent works blind, two people approve, the service acts")
    order = {
        "vendor": {"name": "Northwind Traders", "bank_account": "000123456789"},
        "lines": [{"item": "Pump", "price": 1250.0, "quantity": 2}],
    }
    with vault.session(agent) as session:
        proposal = session.tokenize(order)
        print("  model sees: ", proposal)
        try:
            session.restore(proposal, agent)
        except VaultAccessDeniedError as e:
            print("  agent asks for the values:", e)
        approvals = [session.approve(proposal, person) for person in (alice, bob)]
        print("  service gets:", session.restore(proposal, service, approvals))

        print("\nStreaming: a code split across chunks is put back together")
        token = proposal["vendor"]["name"]
        stream: StreamingDetokenizer = session.restore_stream(alice)
        print("  ", list(stream.stream(["Order for ", token[:4], token[4:9], token[9:], " is ready."])))

    print("\nAudit:", verify_vault_audit(folder / "ledger.db", resolver, service.did))


if __name__ == "__main__":
    main()
