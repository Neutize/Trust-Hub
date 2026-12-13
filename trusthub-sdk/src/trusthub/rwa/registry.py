"""Jurisdiction registry — manages recognized jurisdictions and trust relationships."""

from __future__ import annotations

from pathlib import Path

from trusthub.rwa.models import JurisdictionConfig
from trusthub.saved import saved_dict


class JurisdictionRegistry:
    """Registry of recognized jurisdictions and their trust relationships.

    Maintains a set of jurisdiction configurations and bi-directional trust
    relationships between them, enabling cross-border governance evaluation.
    """

    def __init__(self, path: Path | None = None) -> None:
        self._jurisdictions: dict[str, JurisdictionConfig] = saved_dict(
            path, "jurisdictions", JurisdictionConfig
        )
        # (from, to) -> config
        self._trust_relationships: dict[tuple[str, str], dict] = saved_dict(path, "trust", dict)

    def register(self, config: JurisdictionConfig) -> JurisdictionConfig:
        """Register a jurisdiction configuration.

        Args:
            config: The jurisdiction configuration to register.

        Returns:
            The registered jurisdiction configuration.
        """
        self._jurisdictions[config.jurisdiction_code] = config
        return config

    def get(self, code: str) -> JurisdictionConfig | None:
        """Get a jurisdiction by its ISO 3166-1 alpha-2 code.

        Args:
            code: The jurisdiction code (e.g. "KE", "US").

        Returns:
            The jurisdiction configuration, or None if not found.
        """
        return self._jurisdictions.get(code)

    def list_all(self) -> list[JurisdictionConfig]:
        """List all registered jurisdictions.

        Returns:
            A list of all jurisdiction configurations.
        """
        return list(self._jurisdictions.values())

    def establish_trust(
        self,
        source: str,
        target: str,
        trust_level: str = "mutual",
        recognized_credentials: list[str] | None = None,
    ) -> dict:
        """Establish a trust relationship between two jurisdictions.

        Args:
            source: Source jurisdiction code.
            target: Target jurisdiction code.
            trust_level: Trust level — "mutual", "one_way", or "conditional".
            recognized_credentials: Credential types recognized across the trust boundary.

        Returns:
            A dict describing the trust relationship.

        Raises:
            ValueError: If either jurisdiction is not registered.
        """
        if source not in self._jurisdictions:
            raise ValueError(f"Jurisdiction '{source}' is not registered")
        if target not in self._jurisdictions:
            raise ValueError(f"Jurisdiction '{target}' is not registered")

        relationship = {
            "source": source,
            "target": target,
            "trust_level": trust_level,
            "recognized_credentials": recognized_credentials or [],
        }

        self._trust_relationships[(source, target)] = relationship
        if trust_level == "mutual":
            self._trust_relationships[(target, source)] = {
                "source": target,
                "target": source,
                "trust_level": trust_level,
                "recognized_credentials": recognized_credentials or [],
            }

        return relationship

    def check_trust(self, source: str, target: str) -> bool:
        """Check whether a trust relationship exists between two jurisdictions.

        Args:
            source: Source jurisdiction code.
            target: Target jurisdiction code.

        Returns:
            True if a trust relationship exists from source to target.
        """
        return (source, target) in self._trust_relationships

    def get_trust_relationship(self, source: str, target: str) -> dict | None:
        """Get the trust relationship configuration between two jurisdictions.

        Args:
            source: Source jurisdiction code.
            target: Target jurisdiction code.

        Returns:
            The trust relationship dict, or None if no relationship exists.
        """
        return self._trust_relationships.get((source, target))

    def revoke_trust(self, source: str, target: str) -> None:
        """Revoke a trust relationship between two jurisdictions.

        Removes both directions if the relationship was mutual.

        Args:
            source: Source jurisdiction code.
            target: Target jurisdiction code.
        """
        relationship = self._trust_relationships.pop((source, target), None)
        if relationship and relationship.get("trust_level") == "mutual":
            self._trust_relationships.pop((target, source), None)
