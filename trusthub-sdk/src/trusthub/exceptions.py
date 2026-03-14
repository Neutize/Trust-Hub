"""Trust Hub exceptions."""


class TrustHubError(Exception):
    """Base exception for all Trust Hub errors."""


# Crypto errors
class CryptoError(TrustHubError):
    """Base exception for cryptographic operations."""


class KeyGenerationError(CryptoError):
    """Failed to generate a keypair."""


class SigningError(CryptoError):
    """Failed to sign a message."""


class VerificationError(CryptoError):
    """Signature verification failed."""


class InvalidSignatureError(VerificationError):
    """The signature is invalid for the given message and public key."""


class EncryptionError(CryptoError):
    """Failed to encrypt data."""


class DecryptionError(CryptoError):
    """Failed to decrypt data."""


# Identity errors
class IdentityError(TrustHubError):
    """Base exception for identity operations."""


class InvalidDIDError(IdentityError):
    """The DID string is malformed or invalid."""


class DIDNotFoundError(IdentityError):
    """The requested DID was not found in the registry."""


class DIDDocumentError(IdentityError):
    """Failed to construct or validate a DID document."""


# Keystore errors
class KeyStoreError(TrustHubError):
    """Base exception for key storage operations."""


class KeyStoreLockedError(KeyStoreError):
    """The keystore is locked and must be unlocked first."""


class KeyNotFoundError(KeyStoreError):
    """The requested key was not found in the keystore."""


class InvalidPassphraseError(KeyStoreError):
    """The provided passphrase is incorrect."""


# Transport errors
class TransportError(TrustHubError):
    """Base exception for transport operations."""


class HandshakeError(TransportError):
    """The PQuAKE handshake failed."""


class SessionExpiredError(TransportError):
    """The secure session has expired."""


class ReplayAttackError(TransportError):
    """A replay attack was detected (duplicate or out-of-order sequence number)."""


# Audit errors
class AuditError(TrustHubError):
    """Base exception for audit operations."""


class ChainIntegrityError(AuditError):
    """The audit chain has been tampered with."""


# Policy errors
class PolicyError(TrustHubError):
    """Base exception for policy operations."""


class PolicyDeniedError(PolicyError):
    """The request was denied by policy."""


class PolicyLoadError(PolicyError):
    """Failed to load policy configuration."""


# Gateway errors
class GatewayError(TrustHubError):
    """Base exception for gateway operations."""


class RateLimitExceededError(GatewayError):
    """Request rate limit exceeded."""


class UpstreamServiceError(GatewayError):
    """Failed to communicate with upstream service."""


# Ledger errors
class LedgerError(TrustHubError):
    """Base exception for ledger operations."""


class LedgerEntryNotFoundError(LedgerError):
    """The requested ledger entry was not found."""


class LedgerIntegrityError(LedgerError):
    """The ledger hash chain has been tampered with."""


class CredentialExpiredError(LedgerError):
    """The credential has expired."""


class CredentialRevokedError(LedgerError):
    """The credential has been revoked."""


class DelegationExpiredError(LedgerError):
    """The delegation has expired."""


class InvalidMerkleProofError(LedgerError):
    """The Merkle inclusion proof is invalid."""


# Federation errors
class FederationError(TrustHubError):
    """Base exception for federation operations."""


class FederationExpiredError(FederationError):
    """The federation agreement has expired."""


class FederationNotFoundError(FederationError):
    """The requested federation was not found."""
