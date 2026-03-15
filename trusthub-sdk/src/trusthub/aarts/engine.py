"""AARTS Security Engine — evaluates runtime safety policies.

Deny-by-default: if the engine fails for any reason, the request is denied.
"""

from __future__ import annotations

import fnmatch
import logging
from datetime import datetime, timezone

from trusthub.constants import (
    AARTS_DEFAULT_ON_ENGINE_FAILURE,
    AARTSDecision,
)
from trusthub.exceptions import AARTSEngineFailureError, AARTSPolicyViolationError
from trusthub.adr.detector import BehaviorMonitor
from trusthub.aarts.models import (
    AARTSPolicy,
    AARTSRequest,
    AARTSResponse,
    RuntimeContext,
)
from trusthub.skillid.registry import SkillRegistry

logger = logging.getLogger(__name__)


class SecurityEngine:
    """AARTS Security Engine.

    Evaluates requests against runtime safety policies, integrating
    ADR behavioral analysis and Skill ID verification. Applies the
    same security policies to humans and agents.

    Key principle: deny-by-default on engine failure.
    """

    def __init__(
        self,
        policies: list[AARTSPolicy] | None = None,
        behavior_monitor: BehaviorMonitor | None = None,
        skill_registry: SkillRegistry | None = None,
    ) -> None:
        self._policies = policies or []
        self._monitor = behavior_monitor
        self._skill_registry = skill_registry
        self._version = "1.0.0"

    def add_policy(self, policy: AARTSPolicy) -> None:
        """Add a runtime safety policy."""
        self._policies.append(policy)

    def remove_policy(self, policy_id: str) -> bool:
        """Remove a policy by ID."""
        before = len(self._policies)
        self._policies = [p for p in self._policies if p.policy_id != policy_id]
        return len(self._policies) < before

    def evaluate(self, request: AARTSRequest) -> AARTSResponse:
        """Evaluate a request against all active policies.

        Returns ALLOW if all policies pass, DENY/MODIFY/QUARANTINE otherwise.
        On any internal error, returns DENY (deny-by-default).
        """
        try:
            return self._evaluate_internal(request)
        except Exception as e:
            logger.error("AARTS engine failure: %s — denying by default", e)
            return AARTSResponse(
                request_id=request.request_id,
                decision=AARTS_DEFAULT_ON_ENGINE_FAILURE,
                reason=f"Engine failure (deny-by-default): {e}",
                engine_version=self._version,
            )

    def _evaluate_internal(self, request: AARTSRequest) -> AARTSResponse:
        """Core evaluation logic."""
        ctx = request.context
        alerts: list[str] = []

        # Check quarantine via ADR
        if self._monitor and self._monitor.is_quarantined(ctx.identity_did):
            return AARTSResponse(
                request_id=request.request_id,
                decision=AARTSDecision.QUARANTINE,
                reason=f"Identity {ctx.identity_did} is quarantined",
                engine_version=self._version,
            )

        # Check anomaly score via ADR
        if self._monitor:
            profile = self._monitor.get_profile(ctx.identity_did)
            if profile:
                for policy in self._active_policies(ctx):
                    if profile.anomaly_score > policy.max_anomaly_score:
                        return AARTSResponse(
                            request_id=request.request_id,
                            decision=AARTSDecision.DENY,
                            reason=(
                                f"Anomaly score {profile.anomaly_score:.2f} exceeds "
                                f"policy threshold {policy.max_anomaly_score}"
                            ),
                            engine_version=self._version,
                        )

        # Evaluate each applicable policy
        for policy in self._active_policies(ctx):
            result = self._evaluate_policy(policy, request)
            if result.decision != AARTSDecision.ALLOW:
                return result
            alerts.extend(result.alerts)

        return AARTSResponse(
            request_id=request.request_id,
            decision=AARTSDecision.ALLOW,
            reason="All policies passed",
            alerts=alerts,
            engine_version=self._version,
        )

    def _active_policies(self, ctx: RuntimeContext) -> list[AARTSPolicy]:
        """Get policies applicable to this context."""
        return [
            p for p in self._policies
            if p.enabled and ctx.entity_type in p.entity_types
        ]

    def _evaluate_policy(
        self, policy: AARTSPolicy, request: AARTSRequest
    ) -> AARTSResponse:
        """Evaluate a single policy against the request."""
        ctx = request.context

        # Check blocked resources
        for pattern in policy.blocked_resources:
            if fnmatch.fnmatch(ctx.resource, pattern):
                return AARTSResponse(
                    request_id=request.request_id,
                    decision=AARTSDecision.DENY,
                    reason=f"Resource '{ctx.resource}' blocked by policy '{policy.name}'",
                    engine_version=self._version,
                )

        # Check allowed resources (if not wildcard)
        if "*" not in policy.allowed_resources:
            matched = any(
                fnmatch.fnmatch(ctx.resource, pattern)
                for pattern in policy.allowed_resources
            )
            if not matched:
                return AARTSResponse(
                    request_id=request.request_id,
                    decision=AARTSDecision.DENY,
                    reason=f"Resource '{ctx.resource}' not in allowed list for policy '{policy.name}'",
                    engine_version=self._version,
                )

        # Check blocked skill IDs
        for skill_id in ctx.skill_ids:
            if skill_id in policy.blocked_skill_ids:
                return AARTSResponse(
                    request_id=request.request_id,
                    decision=AARTSDecision.DENY,
                    reason=f"Skill {skill_id[:16]}... blocked by policy '{policy.name}'",
                    engine_version=self._version,
                )

        # Check required skill IDs
        if policy.required_skill_ids:
            for required in policy.required_skill_ids:
                if required not in ctx.skill_ids:
                    return AARTSResponse(
                        request_id=request.request_id,
                        decision=AARTSDecision.DENY,
                        reason=f"Required skill {required[:16]}... missing for policy '{policy.name}'",
                        engine_version=self._version,
                    )

        # Check skill verification requirement
        if policy.require_verified_skills and ctx.skill_ids:
            if not self._skill_registry:
                return AARTSResponse(
                    request_id=request.request_id,
                    decision=AARTSDecision.DENY,
                    reason=f"Skill verification required by policy '{policy.name}' but no registry available",
                    engine_version=self._version,
                )
        if policy.require_verified_skills and self._skill_registry:
            for skill_id in ctx.skill_ids:
                try:
                    entry = self._skill_registry.lookup(skill_id)
                    if not entry.fingerprint.verified:
                        return AARTSResponse(
                            request_id=request.request_id,
                            decision=AARTSDecision.DENY,
                            reason=f"Unverified skill {skill_id[:16]}... policy '{policy.name}' requires verification",
                            engine_version=self._version,
                        )
                except Exception:
                    return AARTSResponse(
                        request_id=request.request_id,
                        decision=AARTSDecision.DENY,
                        reason=f"Skill {skill_id[:16]}... not found in registry",
                        engine_version=self._version,
                    )

        return AARTSResponse(
            request_id=request.request_id,
            decision=AARTSDecision.ALLOW,
            reason=f"Policy '{policy.name}' passed",
            engine_version=self._version,
        )

    def get_policies(self) -> list[AARTSPolicy]:
        """Get all registered policies."""
        return list(self._policies)
