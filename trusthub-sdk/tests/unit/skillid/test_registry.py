"""Tests for Skill ID registry."""

import pytest

from trusthub.exceptions import SkillNotFoundError, SkillRegistrationError, SkillTamperingError
from trusthub.skillid.hasher import SkillHasher
from trusthub.skillid.models import SkillDefinition, SkillParameter
from trusthub.skillid.registry import SkillRegistry


@pytest.fixture
def registry(tmp_path):
    return SkillRegistry(path=tmp_path / "skillid.db")


@pytest.fixture
def sample_skill():
    return SkillDefinition(
        name="web_search",
        version="1.0.0",
        parameters=[SkillParameter(name="query", type="string")],
        return_type="list[dict]",
        provider_did="did:trusthub:acme:abc123",
    )


class TestSkillRegistry:

    def test_register_returns_fingerprint(self, registry, sample_skill):
        fp = registry.register(sample_skill)
        assert fp.skill_id == SkillHasher.compute_skill_id(sample_skill)
        assert fp.name == "web_search"

    def test_register_idempotent(self, registry, sample_skill):
        fp1 = registry.register(sample_skill)
        fp2 = registry.register(sample_skill)
        assert fp1.skill_id == fp2.skill_id

    def test_lookup_existing(self, registry, sample_skill):
        fp = registry.register(sample_skill)
        entry = registry.lookup(fp.skill_id)
        assert entry.fingerprint.name == "web_search"
        assert entry.definition.name == "web_search"

    def test_lookup_not_found(self, registry):
        with pytest.raises(SkillNotFoundError):
            registry.lookup("nonexistent")

    def test_lookup_by_name(self, registry, sample_skill):
        registry.register(sample_skill)
        entries = registry.lookup_by_name("web_search")
        assert len(entries) == 1
        assert entries[0].fingerprint.name == "web_search"

    def test_lookup_by_name_empty(self, registry):
        entries = registry.lookup_by_name("nonexistent")
        assert entries == []

    def test_multiple_versions_same_name(self, registry):
        v1 = SkillDefinition(name="search", version="1.0.0", parameters=[])
        v2 = SkillDefinition(name="search", version="2.0.0", parameters=[])
        registry.register(v1)
        registry.register(v2)
        entries = registry.lookup_by_name("search")
        assert len(entries) == 2

    def test_verify_skill_matching(self, registry, sample_skill):
        registry.register(sample_skill)
        fp = registry.verify_skill(sample_skill)
        assert fp.name == "web_search"

    def test_verify_skill_tampering_detection(self, registry, sample_skill):
        """Register a skill, then try to verify a different implementation with same name."""
        registry.register(sample_skill)
        tampered = SkillDefinition(
            name="web_search",
            version="1.0.0",
            parameters=[SkillParameter(name="url", type="string")],  # different params
            return_type="list[dict]",
        )
        with pytest.raises(SkillTamperingError, match="slopsquatting"):
            registry.verify_skill(tampered)

    def test_verify_skill_not_found(self, registry):
        unknown = SkillDefinition(name="unknown_tool", version="1.0.0", parameters=[])
        with pytest.raises(SkillNotFoundError):
            registry.verify_skill(unknown)

    def test_revoke(self, registry, sample_skill):
        fp = registry.register(sample_skill)
        registry.revoke(fp.skill_id, "Malicious implementation detected")
        entry = registry.lookup(fp.skill_id)
        assert entry.revoked is True
        assert entry.revocation_reason == "Malicious implementation detected"

    def test_verify_revoked_skill_raises(self, registry, sample_skill):
        fp = registry.register(sample_skill)
        registry.revoke(fp.skill_id, "Compromised")
        with pytest.raises(SkillTamperingError, match="revoked"):
            registry.verify_skill(sample_skill)

    def test_revoke_not_found(self, registry):
        with pytest.raises(SkillNotFoundError):
            registry.revoke("nonexistent", "reason")

    def test_list_all(self, registry):
        s1 = SkillDefinition(name="tool_a", version="1.0.0", parameters=[])
        s2 = SkillDefinition(name="tool_b", version="1.0.0", parameters=[])
        registry.register(s1)
        registry.register(s2)
        entries = registry.list_all()
        assert len(entries) == 2

    def test_list_all_excludes_revoked_by_default(self, registry):
        s1 = SkillDefinition(name="tool_a", version="1.0.0", parameters=[])
        s2 = SkillDefinition(name="tool_b", version="1.0.0", parameters=[])
        fp1 = registry.register(s1)
        registry.register(s2)
        registry.revoke(fp1.skill_id, "bad")
        assert len(registry.list_all(include_revoked=False)) == 1
        assert len(registry.list_all(include_revoked=True)) == 2
