"""Console Ledger Viewer API routes."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Request

from trusthub.constants import LedgerEntryType

router = APIRouter(prefix="/console/ledger", tags=["console-ledger"])


@router.get("/entries")
async def list_entries(
    request: Request,
    entry_type: str | None = None,
    issuer_did: str | None = None,
    subject_did: str | None = None,
    limit: int = 100,
):
    """List ledger entries with filters."""
    store = request.app.state.ledger_store
    et = LedgerEntryType(entry_type) if entry_type else None
    entries = store.query(
        entry_type=et,
        issuer_did=issuer_did,
        subject_did=subject_did,
        limit=limit,
    )
    return {
        "entries": [
            {
                "entry_id": e.entry_id,
                "entry_type": e.entry_type.value,
                "timestamp": e.timestamp.isoformat(),
                "issuer_did": e.issuer_did,
                "subject_did": e.subject_did,
                "payload_hash": e.payload_hash,
                "entry_hash": e.entry_hash,
                "sequence": e.sequence,
            }
            for e in entries
        ],
        "count": len(entries),
    }


@router.get("/entries/{entry_id}")
async def get_entry(request: Request, entry_id: str):
    """Get a single ledger entry with payload."""
    store = request.app.state.ledger_store
    try:
        entry = store.get(entry_id)
        return {
            "entry_id": entry.entry_id,
            "entry_type": entry.entry_type.value,
            "timestamp": entry.timestamp.isoformat(),
            "issuer_did": entry.issuer_did,
            "subject_did": entry.subject_did,
            "payload": json.loads(entry.payload_json),
            "payload_hash": entry.payload_hash,
            "previous_hash": entry.previous_hash,
            "entry_hash": entry.entry_hash,
            "signature": entry.signature,
            "sequence": entry.sequence,
        }
    except Exception:
        raise HTTPException(status_code=404, detail="Entry not found")


@router.get("/credentials")
async def list_credentials(
    request: Request,
    subject_did: str | None = None,
    limit: int = 100,
):
    """List credentials from the ledger."""
    store = request.app.state.ledger_store
    entries = store.query(
        entry_type=LedgerEntryType.CREDENTIAL,
        subject_did=subject_did,
        limit=limit,
    )
    creds = []
    for e in entries:
        payload = json.loads(e.payload_json)
        creds.append({
            "entry_id": e.entry_id,
            "entry_type": e.entry_type.value,
            "timestamp": e.timestamp.isoformat(),
            "issuer_did": e.issuer_did,
            "subject_did": e.subject_did,
            "payload": payload,
        })
    return {"credentials": creds, "count": len(creds)}


@router.get("/delegations")
async def list_delegations(
    request: Request,
    delegate_did: str | None = None,
    limit: int = 100,
):
    """List delegations from the ledger."""
    store = request.app.state.ledger_store
    entries = store.query(
        entry_type=LedgerEntryType.DELEGATION,
        subject_did=delegate_did,
        limit=limit,
    )
    delegations = []
    for e in entries:
        payload = json.loads(e.payload_json)
        delegations.append({
            "entry_id": e.entry_id,
            "entry_type": e.entry_type.value,
            "timestamp": e.timestamp.isoformat(),
            "issuer_did": e.issuer_did,
            "subject_did": e.subject_did,
            "payload": payload,
        })
    return {"delegations": delegations, "count": len(delegations)}


@router.get("/scores/{did:path}")
async def get_trust_score(request: Request, did: str):
    """Compute trust score for a DID."""
    from trusthub.ledger.scoring import TrustScorer
    store = request.app.state.ledger_store
    scorer = TrustScorer(store)
    entry = scorer.compute_score(did)
    return {
        "subject_did": did,
        "score": entry.score,
        "components": entry.components,
        "computed_from_count": len(entry.computed_from),
    }


@router.get("/verify")
async def verify_chain(request: Request):
    """Verify ledger chain integrity."""
    from trusthub.exceptions import LedgerIntegrityError
    from trusthub.ledger.integrity import verify_ledger_chain
    config = request.app.state.config
    ledger_path = getattr(config, "ledger_path", None)
    try:
        valid, count = verify_ledger_chain(path=ledger_path)
        return {"valid": valid, "count": count}
    except LedgerIntegrityError as e:
        return {"valid": False, "error": str(e)}


@router.get("/merkle-root")
async def merkle_root(request: Request):
    """Get the current Merkle root."""
    from trusthub.ledger.integrity import build_merkle_root
    config = request.app.state.config
    ledger_path = getattr(config, "ledger_path", None)
    root = build_merkle_root(path=ledger_path)
    return {"merkle_root": root}


@router.get("/proof/{entry_id}")
async def get_proof(request: Request, entry_id: str):
    """Generate a Merkle inclusion proof for an entry."""
    from trusthub.ledger.integrity import generate_inclusion_proof
    config = request.app.state.config
    ledger_path = getattr(config, "ledger_path", None)
    try:
        proof = generate_inclusion_proof(path=ledger_path, entry_id=entry_id)
        return {
            "leaf_hash": proof.leaf_hash,
            "proof_hashes": proof.proof_hashes,
            "directions": proof.directions,
            "root_hash": proof.root_hash,
            "leaf_index": proof.leaf_index,
            "tree_size": proof.tree_size,
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
