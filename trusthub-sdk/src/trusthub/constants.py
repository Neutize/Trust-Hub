"""Trust Hub constants and algorithm mappings."""

from enum import Enum


class MLDSALevel(str, Enum):
    """ML-DSA (Dilithium) security levels mapped to NIST standards."""

    LEVEL_2 = "ML-DSA-44"
    LEVEL_3 = "ML-DSA-65"
    LEVEL_5 = "ML-DSA-87"


class MLKEMLevel(str, Enum):
    """ML-KEM (Kyber) security levels mapped to NIST standards."""

    LEVEL_1 = "ML-KEM-512"
    LEVEL_3 = "ML-KEM-768"
    LEVEL_5 = "ML-KEM-1024"


class ECCCurve(str, Enum):
    """ECC curves for hybrid mode."""

    P256 = "P-256"
    P384 = "P-384"


class EntityType(str, Enum):
    """Types of Trust Hub participants."""

    HUMAN = "human"
    AGENT = "agent"
    ORGANIZATION = "organization"
    ORCHESTRATOR = "orchestrator"


# DID method constants
DID_METHOD = "trusthub"
DID_PREFIX = f"did:{DID_METHOD}"

# Default security level
DEFAULT_SECURITY_LEVEL = 3

# Map security levels to algorithm parameters
SECURITY_LEVEL_TO_MLDSA: dict[int, MLDSALevel] = {
    2: MLDSALevel.LEVEL_2,
    3: MLDSALevel.LEVEL_3,
    5: MLDSALevel.LEVEL_5,
}

SECURITY_LEVEL_TO_MLKEM: dict[int, MLKEMLevel] = {
    1: MLKEMLevel.LEVEL_1,
    3: MLKEMLevel.LEVEL_3,
    5: MLKEMLevel.LEVEL_5,
}

# Map NIST security levels to ECC curves for hybrid mode
SECURITY_LEVEL_TO_ECC: dict[int, ECCCurve] = {
    2: ECCCurve.P256,
    3: ECCCurve.P256,
    5: ECCCurve.P384,
}

# Session defaults
DEFAULT_SESSION_TTL_SECONDS = 3600  # 1 hour
MAX_SESSION_TTL_SECONDS = 86400  # 24 hours

# Audit chain
GENESIS_HASH = "0" * 64  # SHA3-256 of empty for the first entry

# Keystore defaults
DEFAULT_KEYSTORE_DIR = ".trusthub"
DEFAULT_KEYSTORE_DB = "keystore.db"
DEFAULT_AUDIT_DB = "audit.db"
DEFAULT_REGISTRY_DB = "registry.db"

# Verification method types
VM_TYPE_PQC_SIGNATURE = "PostQuantumSignature2024"
VM_TYPE_PQC_KEY_AGREEMENT = "PostQuantumKeyAgreement2024"
VM_TYPE_ECC_SIGNATURE = "EcdsaSecp256r1VerificationKey2019"
VM_TYPE_ECC_P384_SIGNATURE = "EcdsaSecp384r1VerificationKey2019"

# DID document contexts
DID_CONTEXT_W3C = "https://www.w3.org/ns/did/v1"
DID_CONTEXT_TRUSTHUB = "https://trusthub.dev/ns/v1"

# Gateway defaults
DEFAULT_GATEWAY_HOST = "127.0.0.1"
DEFAULT_GATEWAY_PORT = 8700
DEFAULT_RATE_LIMIT_RPM = 60
DEFAULT_POLICY_DB = "policy.db"


class PolicyEffect(str, Enum):
    """Policy decision effects."""

    ALLOW = "allow"
    DENY = "deny"
    AUDIT_ONLY = "audit_only"


# Ledger defaults
DEFAULT_LEDGER_DB = "ledger.db"
MAX_DELEGATION_CHAIN_DEPTH = 5


class LedgerEntryType(str, Enum):
    """Types of ledger entries."""

    TRUST_PROOF = "trust_proof"
    CREDENTIAL = "credential"
    DELEGATION = "delegation"
    REVOCATION = "revocation"
    TRUST_SCORE = "trust_score"


class TrustProofType(str, Enum):
    """Types of trust proofs."""

    IDENTITY_VERIFIED = "identity_verified"
    HANDSHAKE_COMPLETED = "handshake_completed"
    MESSAGE_SIGNED = "message_signed"
    POLICY_EVALUATED = "policy_evaluated"


class CredentialStatus(str, Enum):
    """Credential lifecycle statuses."""

    ACTIVE = "active"
    REVOKED = "revoked"
    SUSPENDED = "suspended"
    EXPIRED = "expired"


class RevocationType(str, Enum):
    """Types of revocation targets."""

    CREDENTIAL = "credential"
    DELEGATION = "delegation"
    TRUST_PROOF = "trust_proof"
