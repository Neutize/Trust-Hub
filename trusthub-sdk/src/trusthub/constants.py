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
    2: ECCCurve.P384,  # not P-256: browsers stop trusting authorities that use it in 2027
    3: ECCCurve.P384,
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
DID_CONTEXT_TRUSTHUB = "https://www.universaltrusthub.com/ns/v1"
CREDENTIAL_CONTEXT_TRUSTHUB = "https://www.universaltrusthub.com/credentials/v1"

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
    ASK = "ask"  # allowed once a person approves. Code that cannot ask has to refuse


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
    VAULT_TOKENIZE = "vault_tokenize"
    VAULT_DETOKENIZE = "vault_detokenize"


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


# ── ADR (Agent Detection & Response) ──


class BehaviorEventType(str, Enum):
    """Types of behavioral events monitored by ADR."""

    API_CALL = "api_call"
    DATA_ACCESS = "data_access"
    CREDENTIAL_USE = "credential_use"
    DELEGATION_REQUEST = "delegation_request"
    POLICY_OVERRIDE_ATTEMPT = "policy_override_attempt"
    SESSION_CREATION = "session_creation"
    IDENTITY_VERIFICATION = "identity_verification"
    TOOL_INVOCATION = "tool_invocation"
    CONTEXT_INJECTION_ATTEMPT = "context_injection_attempt"
    DATA_EXFILTRATION_ATTEMPT = "data_exfiltration_attempt"
    PRIVILEGE_ESCALATION_ATTEMPT = "privilege_escalation_attempt"
    SHADOW_ESCAPE_ATTEMPT = "shadow_escape_attempt"
    ANOMALOUS_PATTERN = "anomalous_pattern"
    LOGIN_ATTEMPT = "login_attempt"
    LOGOUT = "logout"
    CREDENTIAL_RESET = "credential_reset"


class ThreatType(str, Enum):
    """Classification of detected threats — applies to humans and agents."""

    CONTEXT_INJECTION = "context_injection"
    DATA_EXFILTRATION = "data_exfiltration"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    SHADOW_ESCAPE = "shadow_escape"
    IDENTITY_SPOOFING = "identity_spoofing"
    CREDENTIAL_STUFFING = "credential_stuffing"
    BRUTE_FORCE = "brute_force"
    SESSION_HIJACK = "session_hijack"
    ANOMALOUS_BEHAVIOR = "anomalous_behavior"
    SKILL_TAMPERING = "skill_tampering"
    UNAUTHORIZED_DELEGATION = "unauthorized_delegation"
    REPLAY_ATTACK = "replay_attack"
    RATE_ABUSE = "rate_abuse"
    SOCIAL_ENGINEERING = "social_engineering"


class ThreatSeverity(str, Enum):
    """Severity levels for detected threats."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ResponseAction(str, Enum):
    """Automated response actions for detected threats."""

    LOG_ONLY = "log_only"
    ALERT = "alert"
    THROTTLE = "throttle"
    BLOCK_REQUEST = "block_request"
    QUARANTINE = "quarantine"
    REVOKE_SESSION = "revoke_session"
    REVOKE_CREDENTIALS = "revoke_credentials"
    DISABLE_IDENTITY = "disable_identity"
    ESCALATE = "escalate"


# ADR defaults
DEFAULT_ADR_DB = "adr.db"
DEFAULT_BEHAVIOR_WINDOW_SECONDS = 300  # 5 minutes
DEFAULT_ANOMALY_THRESHOLD = 0.7
DEFAULT_MAX_EVENTS_PER_WINDOW = 100
ADR_REFUSALS_PER_WINDOW = 5  # policy refusals in one window that raise an alert
ADR_MIN_BASELINE_EVENTS = 30  # history needed before behavior is scored
ADR_MIN_BASELINE_WINDOWS = 5
ADR_BASELINE_MAX_EVENTS = 5_000
ADR_EVENT_RETENTION_DAYS = 30

# ── Skill IDs ──

DEFAULT_SKILL_REGISTRY_DB = "skillid.db"
SKILL_ID_HASH_ALGORITHM = "SHA3-256"

# ── AARTS (AI Agent Runtime Safety Standard) ──


class AARTSRole(str, Enum):
    """Roles in the AARTS protocol."""

    HOST = "host"
    ADAPTER = "adapter"
    SECURITY_ENGINE = "security_engine"


class AARTSDecision(str, Enum):
    """AARTS security engine decisions."""

    ALLOW = "allow"
    DENY = "deny"
    MODIFY = "modify"
    QUARANTINE = "quarantine"
    NEEDS_APPROVAL = "needs_approval"  # not yet: a person has to say yes first


# AARTS defaults — deny-by-default on engine failure
AARTS_DEFAULT_ON_ENGINE_FAILURE = AARTSDecision.DENY

# ── Beacon (Threat Intelligence Sharing) ──


class BeaconAlertType(str, Enum):
    """Types of threat intelligence beacon alerts."""

    COMPROMISED_IDENTITY = "compromised_identity"
    MALICIOUS_SKILL = "malicious_skill"
    ACTIVE_THREAT = "active_threat"
    VULNERABILITY_DISCLOSURE = "vulnerability_disclosure"
    POLICY_VIOLATION = "policy_violation"
    FEDERATION_BREACH = "federation_breach"


DEFAULT_BEACON_DB = "beacon.db"
DEFAULT_BEACON_TTL_SECONDS = 86400  # 24 hours

# ── RWA (Real-World Asset Tokenization) ──


class RWAAssetType(str, Enum):
    """Classification of real-world asset types for tokenization."""

    REAL_ESTATE = "real_estate"
    SECURITIES = "securities"
    COMMODITIES = "commodities"
    INFRASTRUCTURE = "infrastructure"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    PRIVATE_EQUITY = "private_equity"
    DEBT_INSTRUMENTS = "debt_instruments"


class GovernanceStatus(str, Enum):
    """Status of a governance evaluation or credential."""

    PENDING = "pending"
    CLEARED = "cleared"
    REJECTED = "rejected"
    SUSPENDED = "suspended"
    EXPIRED = "expired"
