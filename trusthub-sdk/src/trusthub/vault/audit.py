"""Signed vault events in the trust ledger. They never hold a value or a hash of one."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import base58

from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import LedgerEntryType, MLDSALevel
from trusthub.crypto.signing import PQCSigner
from trusthub.exceptions import LedgerIntegrityError, TrustHubError
from trusthub.identity.resolver import DIDResolver
from trusthub.ledger.integrity import build_merkle_root, verify_ledger_chain
from trusthub.ledger.models import LedgerEntry
from trusthub.ledger.store import LedgerStore

VAULT_EVENTS = (LedgerEntryType.VAULT_TOKENIZE, LedgerEntryType.VAULT_DETOKENIZE)

_LEVEL_BY_KEY_SIZE = {
    1312: MLDSALevel.LEVEL_2,
    1952: MLDSALevel.LEVEL_3,
    2592: MLDSALevel.LEVEL_5,
}


def signer_for(did: str, resolver: DIDResolver) -> tuple[PQCSigner, bytes]:
    """Return the verifier and public key for a registered identity."""
    method = resolver.resolve(did).verification_method[0]
    public_key = base58.b58decode(method.public_key_multibase[1:])
    return PQCSigner(_LEVEL_BY_KEY_SIZE[len(public_key)]), public_key


class VaultAudit:
    """Writes vault events, signed with ML-DSA by the service identity."""

    def __init__(self, ledger: LedgerStore, service: TrustAgent) -> None:
        self._ledger = ledger
        self._service = service

    def record(
        self, entry_type: LedgerEntryType, subject_did: str, session_id: str, **facts
    ) -> LedgerEntry:
        payload = {
            "event_id": uuid.uuid4().hex,
            "at": datetime.now(timezone.utc).isoformat(),
            "type": entry_type.value,
            "issuer": self._service.did,
            "subject": subject_did,
            "session_id": session_id,
            **facts,
        }
        signature = self._service.sign_message(_canonical(payload)).signature.hex()
        return self._ledger.append(
            entry_type, self._service.did, subject_did, payload, signature=signature
        )


@dataclass(frozen=True)
class VaultAuditReport:
    """Result of a check. Keep the root somewhere else: comparing it later also reveals
    entries removed from the end, which the chain alone cannot show."""

    entries: int
    vault_entries: int
    merkle_root: str


def verify_vault_audit(
    path: Path, resolver: DIDResolver, service_did: str
) -> VaultAuditReport:
    """Check the ledger's hash chain and the signature on every vault event.

    Raises LedgerIntegrityError if anything was changed, reordered or forged.
    """
    _, total = verify_ledger_chain(path)
    ledger = LedgerStore(path=path)
    signer, public_key = signer_for(service_did, resolver)
    checked = 0
    for entry_type in VAULT_EVENTS:
        for entry in ledger.query(entry_type=entry_type, limit=max(total, 1)):
            payload = json.loads(entry.payload_json)
            expected = (entry.entry_type.value, entry.issuer_did, entry.subject_did)
            signed = (payload.get("type"), payload.get("issuer"), payload.get("subject"))
            if entry.issuer_did != service_did or expected != signed:
                raise LedgerIntegrityError(f"Vault event {entry.entry_id} is not genuine")
            try:
                signer.verify(_canonical(payload), bytes.fromhex(entry.signature), public_key)
            except (TrustHubError, ValueError):
                raise LedgerIntegrityError(
                    f"Vault event {entry.entry_id} has a bad signature"
                ) from None
            checked += 1
    return VaultAuditReport(total, checked, build_merkle_root(path))


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
