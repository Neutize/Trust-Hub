"""Trust Vault: who may hide values, who may bring them back, and the record of both."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any

from trusthub.adr.models import BehaviorEvent
from trusthub.adr.responder import IncidentResponder
from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import (
    BehaviorEventType,
    EntityType,
    LedgerEntryType,
    PolicyEffect,
)
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.models import W3CVerifiableCredential
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.exceptions import (
    AgentQuarantinedError,
    TrustHubError,
    VaultAccessDeniedError,
    VaultApprovalError,
)
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.store import LedgerStore
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.models import PolicyRule, PolicySet
from trusthub.vault.audit import VaultAudit, signer_for
from trusthub.vault.resolvers import SensitivityResolver
from trusthub.vault.streaming import StreamingDetokenizer
from trusthub.vault.tokenizer import SemanticTokenizer
from trusthub.vault.tokens import TOKEN, TokenVault

TOKENIZE, DETOKENIZE, APPROVE = "vault:tokenize", "vault:detokenize", "vault:approve"
LOOKUP = "vault:lookup"
APPROVAL_TYPE = "VaultRestoreApproval"

# Never restores a value, whatever the policy says: this is what keeps the model blind
_BLIND = (EntityType.AGENT, EntityType.ORCHESTRATOR)


def default_vault_policy() -> PolicySet:
    """Agents hide values; people approve and view; the service restores once approved."""
    rules = [
        ("agents-tokenize", "entity:agent", TOKENIZE),
        ("orchestrators-tokenize", "entity:orchestrator", TOKENIZE),
        ("people-tokenize", "entity:human", TOKENIZE),
        ("people-view", "entity:human", DETOKENIZE),
        ("people-approve", "entity:human", APPROVE),
        ("service-restores", "entity:organization", DETOKENIZE),
    ]
    return PolicySet(
        default_effect=PolicyEffect.DENY,
        rules=[
            PolicyRule(name=name, subject=subject, action=action, resource="vault:*")
            for name, subject, action in rules
        ],
    )


class TrustVault:
    """Creates vault sessions for one deployment.

    Args:
        service: The deployment's own identity (entity type ``organization``). It signs the
            audit events and is the only non-human that can restore values.
        resolver: The deployment's identity registry. It decides who counts as a person.
        ledger: Where the signed events go.
        policy: Rules for ``vault:tokenize``, ``vault:detokenize`` and ``vault:approve`` on
            resources such as ``vault:SSN``, and ``vault:lookup`` on ``tool:<name>``.
        responder: Threat detection. A quarantined identity loses access at once.
        resolvers: What counts as sensitive. Defaults to the built-in patterns and
            well-known field names.
        approvals_required: How many different people must approve a restore by the service.
        trust_score: Optional score lookup, used with ``min_trust_score``.
    """

    def __init__(
        self,
        service: TrustAgent,
        resolver: DIDResolver,
        ledger: LedgerStore,
        policy: PolicySet | None = None,
        responder: IncidentResponder | None = None,
        resolvers: Sequence[SensitivityResolver] | None = None,
        approvals_required: int = 1,
        trust_score: Callable[[str], float] | None = None,
        min_trust_score: float = 0.0,
    ) -> None:
        if approvals_required < 1:
            raise ValueError("At least one approval is required")
        self.service = service
        self.resolver = resolver
        self.policy = PolicyEngine(policy or default_vault_policy(), resolver=resolver)
        self.audit = VaultAudit(ledger, service)
        self.responder = responder
        self.resolvers = resolvers
        self.approvals_required = approvals_required
        self._trust_score = trust_score
        self._min_trust_score = min_trust_score
        if self.entity_type(service.did) != EntityType.ORGANIZATION:
            raise ValueError("The service identity must have entity type 'organization'")

    def session(self, agent: TrustAgent) -> VaultSession:
        """Start a session for the identity whose model calls will be protected."""
        self.authenticate(agent)
        return VaultSession(self, agent.did)

    # ── Checks shared by sessions ──

    def entity_type(self, did: str) -> EntityType:
        return self.resolver.resolve(did).trust_hub.entity_type

    def authenticate(self, identity: TrustAgent) -> None:
        """Check that the caller holds the private key behind its registered DID."""
        challenge = secrets.token_bytes(32)
        try:
            signer, public_key = signer_for(identity.did, self.resolver)
            signer.verify(challenge, identity.sign_message(challenge).signature, public_key)
        except (TrustHubError, KeyError):
            raise VaultAccessDeniedError("The identity could not be verified") from None

    def standing_problem(self, did: str) -> str | None:
        """Why this identity may not use the vault right now, if there is a reason."""
        if self.responder and self.responder.monitor.is_quarantined(did):
            return "quarantined"
        if self.resolver.resolve(did).deactivated:
            return "deactivated"
        if self._trust_score and self._trust_score(did) < self._min_trust_score:
            return "trust score too low"
        return None

    def allows(self, did: str, action: str, kind: str) -> bool:
        return self.policy.evaluate(did, action, f"vault:{kind}").effect == PolicyEffect.ALLOW


class VaultSession:
    """One conversation or job. Values live in memory until ``close()``.

    Use it as a context manager so the values are dropped at the end.
    """

    def __init__(self, vault: TrustVault, agent_did: str) -> None:
        self.session_id = secrets.token_hex(16)
        self._vault = vault
        self._agent_did = agent_did
        self._tokens = TokenVault()
        self._tokenizer = SemanticTokenizer(self._tokens, vault.resolvers)
        self._used_approvals: set[str] = set()

    def __enter__(self) -> VaultSession:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"<VaultSession {self.session_id[:8]} {self._tokens!r}>"

    def close(self) -> None:
        self._tokens.close()

    # ── Hiding values ──

    def tokenize(self, data: Any) -> Any:
        """Replace sensitive values in text or JSON-like data before it is sent anywhere."""
        return self._tokenize(self._tokenizer.tokenize, data)

    def tokenize_csv(self, text: str) -> str:
        """Replace sensitive values in a CSV table whose first row holds the column names."""
        return self._tokenize(self._tokenizer.tokenize_csv, text)

    def tokenize_xml(self, xml: str) -> str:
        """Replace sensitive values in an XML document."""
        return self._tokenize(self._tokenizer.tokenize_xml, xml)

    def _tokenize(self, method: Callable[[Any], Any], data: Any) -> Any:
        problem = self._vault.standing_problem(self._agent_did)
        if problem is None and not self._vault.allows(self._agent_did, TOKENIZE, "ANY"):
            problem = "policy"
        if problem:
            self._record(LedgerEntryType.VAULT_TOKENIZE, self._agent_did, "denied", reason=problem)
            raise VaultAccessDeniedError(f"Not allowed to use the vault: {problem}")
        clean = method(data)
        self._record(
            LedgerEntryType.VAULT_TOKENIZE, self._agent_did, "done",
            kinds=self._kinds_in(clean), content=_digest(clean),
        )
        return clean

    # ── Looking things up ──

    def look_up(
        self,
        service: TrustAgent,
        name: str,
        tool: Callable[..., Any],
        arguments: Mapping[str, Any],
    ) -> Any:
        """Run a read-only tool with the real values and hide its result again.

        The agent wrote ``arguments`` with codes in them. The service fills in the values,
        runs the tool on your systems and returns an answer the agent may see. No person
        approves each call, so your policy must first allow this agent ``vault:lookup`` on
        ``tool:<name>``, which the default policy does not. Allow it only for tools that
        change nothing and send nothing outside: use approvals for everything else.

        An error raised by the tool is passed on and may contain real values.
        """
        vault, agent = self._vault, self._agent_did
        vault.authenticate(service)
        if service.did != vault.service.did:
            self._refuse(service.did, "not the service identity")
        if problem := self._standing_problem(service.did):
            self._refuse(service.did, problem)
        if vault.policy.evaluate(agent, LOOKUP, f"tool:{name}").effect != PolicyEffect.ALLOW:
            self._refuse(service.did, "policy does not allow this lookup")
        used: dict[str, str] = {}

        def fill_in(match: re.Match[str]) -> str:
            value = self._tokens.value_of(match.group())
            if value is None:
                return match.group()
            used[match.group()] = value
            return value

        real = _map_strings(dict(arguments), lambda text: TOKEN.sub(fill_in, text))
        self._record(
            LedgerEntryType.VAULT_DETOKENIZE, service.did, "looked up",
            kinds=self._kinds_in(arguments), tool=name,
        )
        result = tool(**real)

        def hide_used(text: str) -> str:  # also values too short to be noticed elsewhere
            for token, value in used.items():
                text = re.sub(rf"(?<!\w){re.escape(value)}(?!\w)", lambda _, t=token: t, text)
            return text

        return self.tokenize(_map_strings(result, hide_used))

    # ── Bringing values back ──

    def approve(
        self, content: Any, approver: TrustAgent, ttl_seconds: int = 900
    ) -> W3CVerifiableCredential:
        """A person approves restoring exactly this content, once, in this session."""
        self._vault.authenticate(approver)
        self._require_person(approver.did)
        return CredentialIssuer(approver._signer, approver._signing_keypair).issue(
            issuer_did=approver.did,
            subject_did=self._vault.service.did,
            credential_types=[APPROVAL_TYPE],
            claims={"session_id": self.session_id, "content": _digest(content)},
            ttl_seconds=ttl_seconds,
        )

    def restore(
        self,
        content: Any,
        requester: TrustAgent,
        approvals: Iterable[W3CVerifiableCredential] = (),
    ) -> Any:
        """Put the real values back.

        A person sees the kinds their policy allows; other tokens stay. The service
        identity also needs approvals for this exact content. Agents are always refused,
        and the attempt is reported to threat detection.

        Values that were numbers come back as text.
        """
        approvals = list(approvals)
        self._authorize(requester, _digest(content), approvals)
        allowed, withheld = self._split_kinds(requester.did, self._kinds_in(content))
        restored = _map_strings(
            content, lambda text: TOKEN.sub(lambda m: self._value(m.group(), allowed), text)
        )
        self._record(
            LedgerEntryType.VAULT_DETOKENIZE, requester.did, "done",
            kinds=allowed, withheld=withheld, content=_digest(content),
            approvals=[a.id for a in approvals],
        )
        return restored

    def restore_stream(self, requester: TrustAgent) -> StreamingDetokenizer:
        """Restore a streamed answer for a person reading it.

        Only people can use this: the service needs approval of the finished content,
        which a stream does not have yet. Access is checked again for every token, so a
        quarantine takes effect in the middle of a stream.
        """
        if self._vault.entity_type(requester.did) != EntityType.HUMAN:
            self._refuse(requester.did, "only a person can read a restored stream")
        self._authorize(requester, None, [])
        self._record(LedgerEntryType.VAULT_DETOKENIZE, requester.did, "stream opened")

        def value(token: str) -> str | None:
            if self._standing_problem(requester.did):
                return None
            kind = TOKEN.fullmatch(token).group(1)
            if not self._vault.allows(requester.did, DETOKENIZE, kind):
                return None
            return self._tokens.value_of(token)

        return StreamingDetokenizer(value)

    # ── Helpers ──

    def _authorize(
        self,
        requester: TrustAgent,
        content: str | None,
        approvals: list[W3CVerifiableCredential],
    ) -> None:
        did = requester.did
        try:
            self._vault.authenticate(requester)
        except VaultAccessDeniedError:
            self._refuse(did, "identity not verified")
        entity = self._vault.entity_type(did)
        if entity in _BLIND:
            self._report_attempt(did, entity)
            self._refuse(did, "agents cannot restore values")
        if problem := self._standing_problem(did):
            self._refuse(did, problem)
        if entity == EntityType.HUMAN:
            return
        if did != self._vault.service.did:
            self._refuse(did, "not the service identity")
        try:
            self._check_approvals(content, approvals)
        except VaultApprovalError as e:
            self._record(LedgerEntryType.VAULT_DETOKENIZE, did, "denied", reason=str(e))
            raise

    def _standing_problem(self, did: str) -> str | None:
        # If the agent was hijacked, what it produced must not be acted on either
        problem = self._vault.standing_problem(self._agent_did)
        return f"session agent {problem}" if problem else self._vault.standing_problem(did)

    def _check_approvals(
        self, content: str | None, approvals: list[W3CVerifiableCredential]
    ) -> None:
        people = set()
        for approval in approvals:
            subject = approval.credential_subject
            if (
                APPROVAL_TYPE not in approval.type
                or subject.get("id") != self._vault.service.did
                or subject.get("session_id") != self.session_id
                or subject.get("content") != content
            ):
                raise VaultApprovalError("The approval is for something else")
            if approval.id in self._used_approvals:
                raise VaultApprovalError("The approval was already used")
            if approval.expiration_date is None:
                raise VaultApprovalError("The approval has no end date")
            try:
                signer, _ = signer_for(approval.issuer, self._vault.resolver)
                valid = CredentialVerifier(self._vault.resolver, signer).verify(approval)
                self._require_person(approval.issuer)
            except (TrustHubError, KeyError, ValueError):
                valid = False
            if not valid:
                raise VaultApprovalError("The approval is not valid")
            people.add(approval.issuer)
        if len(people) < self._vault.approvals_required:
            raise VaultApprovalError(
                f"Approvals needed: {self._vault.approvals_required}, given: {len(people)}"
            )
        self._used_approvals.update(a.id for a in approvals)

    def _require_person(self, did: str) -> None:
        vault = self._vault
        if vault.entity_type(did) != EntityType.HUMAN or not vault.allows(did, APPROVE, "ANY"):
            raise VaultAccessDeniedError("This identity may not approve a restore")
        if vault.standing_problem(did):
            raise VaultAccessDeniedError("This identity is suspended")

    def _refuse(self, did: str, reason: str) -> None:
        self._record(LedgerEntryType.VAULT_DETOKENIZE, did, "denied", reason=reason)
        raise VaultAccessDeniedError(f"Restore refused: {reason}")

    def _report_attempt(self, did: str, entity: EntityType) -> None:
        if self._vault.responder is None:
            return
        try:
            self._vault.responder.observe(
                BehaviorEvent(
                    identity_did=did,
                    entity_type=entity,
                    event_type=BehaviorEventType.PRIVILEGE_ESCALATION_ATTEMPT,
                    resource="vault",
                    details={"action": DETOKENIZE},
                ),
                can_block=True,
            )
        except AgentQuarantinedError:
            pass  # Already stopped

    def _split_kinds(
        self, did: str, kinds: dict[str, int]
    ) -> tuple[dict[str, int], dict[str, int]]:
        allowed, withheld = {}, {}
        for kind, count in kinds.items():
            ok = self._vault.allows(did, DETOKENIZE, kind)
            (allowed if ok else withheld)[kind] = count
        return allowed, withheld

    def _value(self, token: str, allowed: dict[str, int]) -> str:
        if TOKEN.fullmatch(token).group(1) not in allowed:
            return token
        value = self._tokens.value_of(token)
        return token if value is None else value

    def _kinds_in(self, content: Any) -> dict[str, int]:
        counts: Counter[str] = Counter()

        def count(text: str) -> str:
            counts.update(
                m.group(1) for m in TOKEN.finditer(text)
                if self._tokens.value_of(m.group()) is not None
            )
            return text

        _map_strings(content, count)
        return dict(counts)

    def _record(self, entry_type: LedgerEntryType, did: str, outcome: str, **facts) -> None:
        self._vault.audit.record(entry_type, did, self.session_id, outcome=outcome, **facts)


def _map_strings(data: Any, change: Callable[[str], str]) -> Any:
    if isinstance(data, str):
        return change(data)
    if isinstance(data, dict):
        return {
            change(k) if isinstance(k, str) else k: _map_strings(v, change)
            for k, v in data.items()
        }
    if isinstance(data, (list, tuple)):
        return [_map_strings(v, change) for v in data]
    return data


def _digest(clean: Any) -> str:
    """Hash of tokenized content. Never call this on content holding real values."""
    text = clean if isinstance(clean, str) else json.dumps(clean, sort_keys=True)
    return hashlib.sha3_256(text.encode("utf-8")).hexdigest()
