"""Credential Exchange Example — W3C Verifiable Credential lifecycle.

Demonstrates issuing, holding, presenting, and verifying W3C VCs
using post-quantum cryptography.
"""

from pathlib import Path
from tempfile import mkdtemp

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import MLDSALevel
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.crypto.signing import PQCSigner
from trusthub.identity.resolver import DIDResolver


def main():
    tmp = Path(mkdtemp())
    resolver = DIDResolver()
    signer = PQCSigner(MLDSALevel.LEVEL_3)

    # Create agents
    issuer_agent = TrustAgent.create(
        org="acme", entity_type="human", resolver=resolver,
        audit_path=tmp / "audit.db",
    )
    holder_agent = TrustAgent.create(
        org="acme", entity_type="agent", resolver=resolver,
        audit_path=tmp / "audit.db",
    )

    print(f"Issuer DID: {issuer_agent.did}")
    print(f"Holder DID: {holder_agent.did}")

    # 1. Issue a credential
    credential = issuer_agent.credential_issuer().issue(
        issuer_did=issuer_agent.did,
        subject_did=holder_agent.did,
        credential_types=["VerifiableCredential", "AgentCapability"],
        claims={"capability": "tool:search", "level": "advanced"},
    )
    print(f"\n[+] Issued credential: {credential.id}")
    print(f"    Types: {credential.type}")

    # 2. The holder signs a presentation of it
    presentation = holder_agent.present([credential])
    print(f"[+] Created presentation: {presentation.id}")
    print(f"    Credentials: {len(presentation.verifiable_credential)}")

    # 3. Verifier checks the credential
    verifier = CredentialVerifier(resolver=resolver, signer=signer)
    print(f"\n[+] Credential verification: {'VALID' if verifier.verify(credential) else 'INVALID'}")

    # 4. Verify the presentation
    result = verifier.verify_presentation(presentation)
    print(f"[+] Presentation verification: {'VALID' if result['valid'] else 'INVALID'}")

    # 5. A copied credential is refused when someone else presents it
    stolen = verifier.verify_presentation(issuer_agent.present([credential]))
    print(f"[+] Same credential, other holder: {'VALID' if stolen['valid'] else 'REFUSED'}")



if __name__ == "__main__":
    main()
