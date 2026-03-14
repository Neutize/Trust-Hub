"""Trust Hub — Post-quantum trust infrastructure for AI agents and humans."""

from trusthub._version import __version__
from trusthub.agent.trust_agent import TrustAgent
from trusthub.constants import EntityType, PolicyEffect
from trusthub.crypto.keys import KeyPair, SignedMessage
from trusthub.crypto.signing import PQCSigner
from trusthub.crypto.kem import PQCKeyExchange
from trusthub.identity.did import TrustHubDID
from trusthub.identity.document import TrustHubDIDDocument
from trusthub.identity.registry import DIDRegistry
from trusthub.identity.resolver import DIDResolver
from trusthub.audit.logger import AuditLogger
from trusthub.policy.models import PolicyRule, PolicySet, Role, RoleBinding
from trusthub.policy.engine import PolicyEngine
from trusthub.policy.loader import load_policy_file
from trusthub.ledger.store import LedgerStore
from trusthub.ledger.credentials import CredentialManager
from trusthub.ledger.delegation import DelegationManager
from trusthub.ledger.scoring import TrustScorer, TrustScoringConfig
from trusthub.credentials.issuer import CredentialIssuer
from trusthub.credentials.verifier import CredentialVerifier
from trusthub.credentials.holder import CredentialHolder
from trusthub.credentials.models import W3CVerifiableCredential, VerifiablePresentation
from trusthub.federation.resolver import FederatedResolver
from trusthub.federation.models import FederationConfig, CrossOrgTrustRecord

__all__ = [
    "__version__",
    "TrustAgent",
    "EntityType",
    "PolicyEffect",
    "KeyPair",
    "SignedMessage",
    "PQCSigner",
    "PQCKeyExchange",
    "TrustHubDID",
    "TrustHubDIDDocument",
    "DIDRegistry",
    "DIDResolver",
    "AuditLogger",
    "PolicyRule",
    "PolicySet",
    "PolicyEngine",
    "Role",
    "RoleBinding",
    "load_policy_file",
    "LedgerStore",
    "CredentialManager",
    "DelegationManager",
    "TrustScorer",
    "TrustScoringConfig",
    "CredentialIssuer",
    "CredentialVerifier",
    "CredentialHolder",
    "W3CVerifiableCredential",
    "VerifiablePresentation",
    "FederatedResolver",
    "FederationConfig",
    "CrossOrgTrustRecord",
]
