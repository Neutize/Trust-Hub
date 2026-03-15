"""Tests for AARTS Adapter."""

import pytest

from trusthub.aarts.adapter import AARTSAdapter
from trusthub.aarts.engine import SecurityEngine
from trusthub.aarts.models import AARTSPolicy
from trusthub.constants import AARTSDecision, EntityType
from trusthub.exceptions import AARTSPolicyViolationError


@pytest.fixture
def engine():
    return SecurityEngine()


@pytest.fixture
def adapter(engine):
    return AARTSAdapter(engine)


class TestAARTSAdapter:

    def test_check_request_allow(self, adapter):
        response = adapter.check_request(
            identity_did="did:test",
            entity_type=EntityType.AGENT,
            resource="/api/data",
            action="read",
        )
        assert response.decision == AARTSDecision.ALLOW

    def test_check_request_deny(self, adapter, engine):
        engine.add_policy(AARTSPolicy(
            name="block-all",
            blocked_resources=["*"],
        ))
        response = adapter.check_request(
            identity_did="did:test",
            entity_type=EntityType.AGENT,
            resource="/anything",
            action="read",
        )
        assert response.decision == AARTSDecision.DENY

    def test_enforce_allow(self, adapter):
        response = adapter.enforce(
            identity_did="did:test",
            entity_type=EntityType.AGENT,
            resource="/api/data",
            action="read",
        )
        assert response.decision == AARTSDecision.ALLOW

    def test_enforce_deny_raises(self, adapter, engine):
        engine.add_policy(AARTSPolicy(
            name="block-all",
            blocked_resources=["*"],
        ))
        with pytest.raises(AARTSPolicyViolationError):
            adapter.enforce(
                identity_did="did:test",
                entity_type=EntityType.AGENT,
                resource="/anything",
                action="read",
            )

    def test_check_with_skill_ids(self, adapter):
        response = adapter.check_request(
            identity_did="did:test",
            entity_type=EntityType.AGENT,
            resource="/api/data",
            action="read",
            skill_ids=["skill_abc"],
            session_id="session_123",
        )
        assert response.decision == AARTSDecision.ALLOW

    def test_enforce_with_metadata(self, adapter):
        response = adapter.enforce(
            identity_did="did:test",
            entity_type=EntityType.HUMAN,
            resource="/api/data",
            action="read",
            metadata={"source": "console"},
        )
        assert response.decision == AARTSDecision.ALLOW
