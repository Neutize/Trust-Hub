"""W3C-aligned Verifiable Credential models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from trusthub.constants import CREDENTIAL_CONTEXT_TRUSTHUB


class CredentialProof(BaseModel):
    """Proof attached to a verifiable credential or presentation."""

    model_config = ConfigDict(frozen=True)

    type: str = "MLDSASignature2024"
    created: datetime
    verification_method: str
    proof_purpose: str = "assertionMethod"
    proof_value: str  # hex-encoded signature


class W3CVerifiableCredential(BaseModel):
    """W3C Verifiable Credential."""

    model_config = ConfigDict(frozen=True)

    context: list[str] = Field(
        default_factory=lambda: [
            "https://www.w3.org/2018/credentials/v1",
            CREDENTIAL_CONTEXT_TRUSTHUB,
        ],
        alias="@context",
    )
    id: str  # urn:uuid:...
    type: list[str] = Field(default_factory=lambda: ["VerifiableCredential"])
    issuer: str  # DID
    issuance_date: datetime
    expiration_date: datetime | None = None
    credential_subject: dict  # must have "id" key (subject DID) + arbitrary claims
    proof: CredentialProof | None = None
    status: str = "active"


class PresentationRequest(BaseModel):
    """What a verifier requests from a holder."""

    model_config = ConfigDict(frozen=True)

    id: str
    requested_types: list[str]
    requested_issuer: str | None = None
    purpose: str


class VerifiablePresentation(BaseModel):
    """Holder's response containing one or more verifiable credentials."""

    model_config = ConfigDict(frozen=True)

    context: list[str] = Field(
        default_factory=lambda: [
            "https://www.w3.org/2018/credentials/v1",
            CREDENTIAL_CONTEXT_TRUSTHUB,
        ],
        alias="@context",
    )
    id: str
    type: list[str] = Field(default_factory=lambda: ["VerifiablePresentation"])
    holder: str  # DID
    verifiable_credential: list[W3CVerifiableCredential]
    proof: CredentialProof | None = None
