"""Tests for AARTS SecurityEngine."""

import pytest

from trusthub.aarts.engine import SecurityEngine
from trusthub.aarts.models import AARTSPolicy, AARTSRequest, RuntimeContext
from trusthub.adr.detector import BehaviorMonitor
from trusthub.adr.models import BehaviorEvent
from trusthub.constants import (
    AARTSDecision,
    BehaviorEventType,
    EntityType,
)
from trusthub.skillid.models import SkillDefinition
from trusthub.skillid.registry import SkillRegistry


@pytest.fixture
def monitor(tmp_path):
    return BehaviorMonitor(path=tmp_path / "adr.db")


@pytest.fixture
def skill_registry(tmp_path):
    return SkillRegistry(path=tmp_path / "skillid.db")


@pytest.fixture
def engine(monitor, skill_registry):
    return SecurityEngine(
        behavior_monitor=monitor,
        skill_registry=skill_registry,
    )


def _request(did="did:trusthub:acme:agent1", entity_type=EntityType.AGENT,
             resource="/api/data", action="read", skill_ids=None):
    return AARTSRequest(
        context=RuntimeContext(
            identity_did=did,
            entity_type=entity_type,
            resource=resource,
            action=action,
            skill_ids=skill_ids or [],
        ),
    )


class TestSecurityEngine:

    def test_allow_when_no_policies(self, engine):
        response = engine.evaluate(_request())
        assert response.decision == AARTSDecision.ALLOW

    def test_allow_when_policy_passes(self, engine):
        engine.add_policy(AARTSPolicy(
            name="allow-all",
            allowed_resources=["*"],
        ))
        response = engine.evaluate(_request())
        assert response.decision == AARTSDecision.ALLOW

    def test_deny_blocked_resource(self, engine):
        engine.add_policy(AARTSPolicy(
            name="block-admin",
            blocked_resources=["/admin/*"],
        ))
        response = engine.evaluate(_request(resource="/admin/users"))
        assert response.decision == AARTSDecision.DENY
        assert "blocked" in response.reason

    def test_deny_resource_not_in_allowed_list(self, engine):
        engine.add_policy(AARTSPolicy(
            name="restrict-resources",
            allowed_resources=["/api/public/*"],
        ))
        response = engine.evaluate(_request(resource="/api/private/data"))
        assert response.decision == AARTSDecision.DENY

    def test_deny_blocked_skill_id(self, engine):
        engine.add_policy(AARTSPolicy(
            name="block-bad-skill",
            blocked_skill_ids=["bad_skill_123"],
        ))
        response = engine.evaluate(_request(skill_ids=["bad_skill_123"]))
        assert response.decision == AARTSDecision.DENY

    def test_deny_missing_required_skill(self, engine):
        engine.add_policy(AARTSPolicy(
            name="require-skill",
            required_skill_ids=["required_abc"],
        ))
        response = engine.evaluate(_request(skill_ids=[]))
        assert response.decision == AARTSDecision.DENY

    def test_allow_with_required_skill_present(self, engine):
        engine.add_policy(AARTSPolicy(
            name="require-skill",
            required_skill_ids=["required_abc"],
        ))
        response = engine.evaluate(_request(skill_ids=["required_abc"]))
        assert response.decision == AARTSDecision.ALLOW

    def test_quarantine_check(self, engine, monitor):
        """Quarantined identity should be denied."""
        monitor.quarantine("did:trusthub:acme:agent1", "compromised")
        response = engine.evaluate(_request())
        assert response.decision == AARTSDecision.QUARANTINE

    def test_deny_by_default_on_engine_failure(self):
        """Engine failure should result in DENY."""
        engine = SecurityEngine(
            behavior_monitor=None,
            skill_registry=None,
        )
        # Add a policy that will cause an error during evaluation
        engine.add_policy(AARTSPolicy(
            name="bad-policy",
            require_verified_skills=True,
        ))
        # This triggers skill verification with no registry -> exception -> deny
        response = engine.evaluate(_request(skill_ids=["some_skill"]))
        assert response.decision == AARTSDecision.DENY
        assert "no registry available" in response.reason.lower() or "deny" in response.reason.lower()

    def test_policy_applies_to_entity_type(self, engine):
        """Policy should only apply to matching entity types."""
        engine.add_policy(AARTSPolicy(
            name="agent-only",
            entity_types=[EntityType.AGENT],
            blocked_resources=["/restricted"],
        ))
        # Agent should be blocked
        response = engine.evaluate(_request(
            entity_type=EntityType.AGENT, resource="/restricted"
        ))
        assert response.decision == AARTSDecision.DENY

        # Human should pass (policy doesn't apply)
        response = engine.evaluate(_request(
            entity_type=EntityType.HUMAN, resource="/restricted"
        ))
        assert response.decision == AARTSDecision.ALLOW

    def test_add_and_remove_policy(self, engine):
        policy = AARTSPolicy(name="test-policy")
        engine.add_policy(policy)
        assert len(engine.get_policies()) == 1
        engine.remove_policy(policy.policy_id)
        assert len(engine.get_policies()) == 0

    def test_remove_nonexistent_policy(self, engine):
        assert engine.remove_policy("nonexistent") is False

    def test_disabled_policy_ignored(self, engine):
        engine.add_policy(AARTSPolicy(
            name="disabled",
            blocked_resources=["*"],
            enabled=False,
        ))
        response = engine.evaluate(_request())
        assert response.decision == AARTSDecision.ALLOW

    def test_human_identity_evaluated(self, engine):
        """AARTS applies to humans too."""
        engine.add_policy(AARTSPolicy(
            name="block-humans-admin",
            entity_types=[EntityType.HUMAN],
            blocked_resources=["/admin/*"],
        ))
        response = engine.evaluate(_request(
            did="did:trusthub:acme:human1",
            entity_type=EntityType.HUMAN,
            resource="/admin/settings",
        ))
        assert response.decision == AARTSDecision.DENY
