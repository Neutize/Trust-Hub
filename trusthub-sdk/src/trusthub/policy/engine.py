"""Policy engine — evaluates access control rules against agent requests."""

from __future__ import annotations

import fnmatch

from trusthub.constants import PolicyEffect
from trusthub.exceptions import PolicyDeniedError
from trusthub.identity.resolver import DIDResolver
from trusthub.policy.models import PolicyDecision, PolicyRule, PolicySet, RoleBinding


class PolicyEngine:
    """Evaluates policy rules to determine if an agent can perform an action.

    Rules are evaluated in priority order (highest first). At the same priority,
    deny rules take precedence over allow rules.
    """

    def __init__(
        self,
        policy_set: PolicySet,
        resolver: DIDResolver | None = None,
    ) -> None:
        self._policy_set = policy_set
        self._resolver = resolver
        # Pre-sort rules: highest priority first, deny before allow at same priority
        self._sorted_rules = sorted(
            policy_set.rules,
            key=lambda r: (-r.priority, 0 if r.effect == PolicyEffect.DENY else 1),
        )

    @property
    def policy_set(self) -> PolicySet:
        return self._policy_set

    def update_policy(self, policy_set: PolicySet) -> None:
        """Hot-reload the policy set."""
        self._policy_set = policy_set
        self._sorted_rules = sorted(
            policy_set.rules,
            key=lambda r: (-r.priority, 0 if r.effect == PolicyEffect.DENY else 1),
        )

    def evaluate(
        self,
        agent_did: str,
        action: str,
        resource: str,
    ) -> PolicyDecision:
        """Evaluate policy rules for the given agent, action, and resource.

        Args:
            agent_did: The agent's DID string.
            action: The action being attempted (e.g., "tool_call").
            resource: The target resource (e.g., "tool:payment_api").

        Returns:
            A PolicyDecision with the effect and matched rule.
        """
        agent_roles = self._resolve_roles(agent_did)
        agent_entity_type = self._resolve_entity_type(agent_did)

        for rule in self._sorted_rules:
            if self._matches_subject(rule.subject, agent_did, agent_roles, agent_entity_type):
                if self._matches_pattern(rule.action, action):
                    if self._matches_pattern(rule.resource, resource):
                        return PolicyDecision(
                            effect=rule.effect,
                            matched_rule=rule,
                            reason=f"Matched rule '{rule.name}'",
                        )

        # No rule matched — use default effect
        return PolicyDecision(
            effect=self._policy_set.default_effect,
            matched_rule=None,
            reason="No matching rule; using default policy",
        )

    def evaluate_or_raise(
        self,
        agent_did: str,
        action: str,
        resource: str,
    ) -> PolicyDecision:
        """Like evaluate(), but raises PolicyDeniedError if denied."""
        decision = self.evaluate(agent_did, action, resource)
        if decision.effect == PolicyEffect.DENY:
            raise PolicyDeniedError(
                f"Policy denied: agent={agent_did}, action={action}, "
                f"resource={resource}. {decision.reason}"
            )
        return decision

    def check_capabilities(
        self,
        agent_did: str,
        required: list[str],
    ) -> bool:
        """Check if an agent's DID document capabilities satisfy requirements.

        Args:
            agent_did: The agent's DID.
            required: List of required capability patterns.

        Returns:
            True if all required capabilities are satisfied.
        """
        agent_caps = self._resolve_capabilities(agent_did)
        for req in required:
            if not any(
                fnmatch.fnmatch(req, cap) or fnmatch.fnmatch(cap, req)
                for cap in agent_caps
            ):
                return False
        return True

    def _resolve_roles(self, agent_did: str) -> set[str]:
        """Resolve which roles apply to this agent DID."""
        roles: set[str] = set()
        agent_entity_type = self._resolve_entity_type(agent_did)

        for binding in self._policy_set.bindings:
            for subject_pattern in binding.subjects:
                if self._matches_subject_pattern(subject_pattern, agent_did, agent_entity_type):
                    roles.add(binding.role)
        return roles

    def _resolve_entity_type(self, agent_did: str) -> str | None:
        """Look up the entity type from the DID document."""
        if self._resolver is None:
            return None
        try:
            doc = self._resolver.resolve(agent_did)
            return doc.trust_hub.entity_type.value if doc.trust_hub else None
        except Exception:
            return None

    def _resolve_capabilities(self, agent_did: str) -> list[str]:
        """Look up capabilities from the DID document."""
        if self._resolver is None:
            return []
        try:
            doc = self._resolver.resolve(agent_did)
            return doc.trust_hub.capabilities if doc.trust_hub else []
        except Exception:
            return []

    def _matches_subject(
        self,
        pattern: str,
        agent_did: str,
        agent_roles: set[str],
        agent_entity_type: str | None,
    ) -> bool:
        """Check if a rule's subject pattern matches the agent."""
        if pattern == "*":
            return True

        # Role-based: "role:operator"
        if pattern.startswith("role:"):
            role_name = pattern[5:]
            return role_name in agent_roles

        # Entity-type based: "entity:agent"
        if pattern.startswith("entity:"):
            entity = pattern[7:]
            return agent_entity_type == entity

        # DID pattern (exact or glob)
        return fnmatch.fnmatch(agent_did, pattern)

    def _matches_subject_pattern(
        self,
        pattern: str,
        agent_did: str,
        agent_entity_type: str | None,
    ) -> bool:
        """Check if a binding's subject pattern matches (for role resolution)."""
        if pattern == "*":
            return True
        if pattern.startswith("entity:"):
            entity = pattern[7:]
            return agent_entity_type == entity
        return fnmatch.fnmatch(agent_did, pattern)

    @staticmethod
    def _matches_pattern(pattern: str, value: str) -> bool:
        """Match a glob pattern against a value."""
        if pattern == "*":
            return True
        return fnmatch.fnmatch(value, pattern)
