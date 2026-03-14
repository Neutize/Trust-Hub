"""Handshake and transport message models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class HandshakeInit(BaseModel):
    """Step 1: Initiator sends signed DID doc + ephemeral KEM public key."""

    model_config = ConfigDict(frozen=True)

    sender_did: str
    did_document_json: str
    ephemeral_kem_public_key: bytes
    signature: bytes
    timestamp: datetime


class HandshakeResponse(BaseModel):
    """Step 2: Responder sends signed DID doc + KEM ciphertext + own ephemeral KEM key."""

    model_config = ConfigDict(frozen=True)

    sender_did: str
    did_document_json: str
    ephemeral_kem_public_key: bytes
    kem_ciphertext: bytes
    signature: bytes
    timestamp: datetime


class HandshakeConfirm(BaseModel):
    """Step 3: Initiator sends KEM ciphertext + HMAC confirmation."""

    model_config = ConfigDict(frozen=True)

    sender_did: str
    kem_ciphertext: bytes
    confirm_hmac: bytes
    timestamp: datetime


class HandshakeComplete(BaseModel):
    """Step 4: Responder sends HMAC confirmation back."""

    model_config = ConfigDict(frozen=True)

    sender_did: str
    confirm_hmac: bytes
    timestamp: datetime
