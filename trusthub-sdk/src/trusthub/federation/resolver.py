"""Federated DID resolver — resolves DIDs across organizations.

Wraps the local DIDResolver and adds cross-organization resolution
with configurable trust policies per federation agreement.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from trusthub.exceptions import DIDNotFoundError
from trusthub.federation.models import (
    CrossOrgTrustRecord,
    FederationConfig,
)
from trusthub.identity.document import TrustHubDIDDocument
from trusthub.identity.resolver import DIDResolver


class FederatedResolver:
    """Resolves DIDs across federated organizations.

    Routes resolution requests to the appropriate resolver based on the
    organization prefix in the DID string (did:trusthub:<org>:<id>).
    """

    def __init__(self, local_resolver: DIDResolver, local_org: str) -> None:
        self._local = local_resolver
        self._local_org = local_org
        self._remote_resolvers: dict[str, DIDResolver] = {}
        self._federation_configs: dict[str, FederationConfig] = {}
        self._trust_records: list[CrossOrgTrustRecord] = []

    def add_remote_resolver(
        self,
        org_id: str,
        resolver: DIDResolver,
        config: FederationConfig | None = None,
    ) -> None:
        """Register a remote organization's resolver.

        Args:
            org_id: The remote organization identifier.
            resolver: The remote org's DID resolver.
            config: Federation trust config. Uses defaults if None.
        """
        self._remote_resolvers[org_id] = resolver
        if config is None:
            config = FederationConfig(
                org_id=self._local_org,
                remote_org_id=org_id,
            )
        self._federation_configs[org_id] = config

    def resolve(self, did_string: str) -> TrustHubDIDDocument:
        """Resolve a DID, routing to the appropriate resolver.

        Args:
            did_string: The DID to resolve.

        Returns:
            The resolved DID document.

        Raises:
            DIDNotFoundError: If the DID cannot be resolved.
        """
        org = self._extract_org(did_string)

        # Try local first
        if org == self._local_org:
            return self._local.resolve(did_string)

        # Try remote
        remote = self._remote_resolvers.get(org)
        if remote is None:
            raise DIDNotFoundError(
                f"No resolver configured for org '{org}' (DID: {did_string})"
            )

        # Check federation trust
        config = self._federation_configs.get(org)
        if config and config.expires_at:
            if config.expires_at <= datetime.now(timezone.utc):
                raise DIDNotFoundError(
                    f"Federation with org '{org}' has expired"
                )

        return remote.resolve(did_string)

    def is_federated(self, org_id: str) -> bool:
        """Check if an organization is in the federation."""
        return org_id in self._remote_resolvers

    def get_federation_config(self, org_id: str) -> FederationConfig | None:
        """Get the federation config for a remote org."""
        return self._federation_configs.get(org_id)

    def list_federated_orgs(self) -> list[str]:
        """List all federated organization IDs."""
        return list(self._remote_resolvers.keys())

    def record_cross_org_trust(
        self,
        source_did: str,
        target_did: str,
        trust_type: str = "federation",
        trust_score: float = 0.5,
        evidence: list[str] | None = None,
    ) -> CrossOrgTrustRecord:
        """Record a cross-organization trust interaction.

        Args:
            source_did: The source DID (local org).
            target_did: The target DID (remote org).
            trust_type: Type of trust relationship.
            trust_score: Trust score for this interaction.
            evidence: List of evidence entry IDs.

        Returns:
            The recorded CrossOrgTrustRecord.
        """
        source_org = self._extract_org(source_did)
        target_org = self._extract_org(target_did)

        record = CrossOrgTrustRecord(
            record_id=str(uuid.uuid4()),
            source_org=source_org,
            target_org=target_org,
            source_did=source_did,
            target_did=target_did,
            trust_type=trust_type,
            trust_score=trust_score,
            evidence=evidence or [],
        )
        self._trust_records.append(record)
        return record

    def get_cross_org_trust_records(
        self, org_id: str | None = None
    ) -> list[CrossOrgTrustRecord]:
        """Get cross-org trust records, optionally filtered by org."""
        if org_id is None:
            return list(self._trust_records)
        return [
            r for r in self._trust_records
            if r.source_org == org_id or r.target_org == org_id
        ]

    def compute_cross_org_trust(self, target_org: str) -> float:
        """Compute aggregate trust score for a remote organization.

        Combines federation config trust_level with recorded trust interactions.

        Args:
            target_org: The remote organization to evaluate.

        Returns:
            Trust score between 0.0 and 1.0.
        """
        config = self._federation_configs.get(target_org)
        base_trust = config.trust_level if config else 0.0

        # Average trust from recorded interactions
        records = [
            r for r in self._trust_records
            if r.target_org == target_org or r.source_org == target_org
        ]
        if not records:
            return base_trust

        interaction_trust = sum(r.trust_score for r in records) / len(records)

        # Weighted combination: 60% config, 40% interactions
        return round(min(1.0, 0.6 * base_trust + 0.4 * interaction_trust), 4)

    def _extract_org(self, did_string: str) -> str:
        """Extract the organization from a did:trusthub:<org>:<id> string."""
        parts = did_string.split(":")
        if len(parts) >= 4 and parts[0] == "did" and parts[1] == "trusthub":
            return parts[2]
        return "unknown"
