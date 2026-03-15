"""Tests for Skill ID hasher."""

import pytest

from trusthub.skillid.hasher import SkillHasher
from trusthub.skillid.models import SkillDefinition, SkillFingerprint, SkillParameter


class TestSkillHasher:
    """Tests for content-addressable Skill ID generation."""

    def _make_definition(self, **overrides):
        defaults = dict(
            name="web_search",
            version="1.0.0",
            parameters=[
                SkillParameter(name="query", type="string"),
                SkillParameter(name="limit", type="int", required=False),
            ],
            return_type="list[dict]",
        )
        defaults.update(overrides)
        return SkillDefinition(**defaults)

    def test_compute_skill_id_returns_hex_string(self):
        defn = self._make_definition()
        skill_id = SkillHasher.compute_skill_id(defn)
        assert isinstance(skill_id, str)
        assert len(skill_id) == 64  # SHA3-256 hex digest

    def test_deterministic_same_input(self):
        defn = self._make_definition()
        id1 = SkillHasher.compute_skill_id(defn)
        id2 = SkillHasher.compute_skill_id(defn)
        assert id1 == id2

    def test_different_name_different_id(self):
        id1 = SkillHasher.compute_skill_id(self._make_definition(name="web_search"))
        id2 = SkillHasher.compute_skill_id(self._make_definition(name="db_query"))
        assert id1 != id2

    def test_different_version_different_id(self):
        id1 = SkillHasher.compute_skill_id(self._make_definition(version="1.0.0"))
        id2 = SkillHasher.compute_skill_id(self._make_definition(version="2.0.0"))
        assert id1 != id2

    def test_different_params_different_id(self):
        id1 = SkillHasher.compute_skill_id(self._make_definition())
        id2 = SkillHasher.compute_skill_id(self._make_definition(
            parameters=[SkillParameter(name="query", type="string")]
        ))
        assert id1 != id2

    def test_different_return_type_different_id(self):
        id1 = SkillHasher.compute_skill_id(self._make_definition(return_type="list[dict]"))
        id2 = SkillHasher.compute_skill_id(self._make_definition(return_type="dict"))
        assert id1 != id2

    def test_param_order_does_not_matter(self):
        """Parameters are sorted by name before hashing."""
        params_ab = [
            SkillParameter(name="a", type="str"),
            SkillParameter(name="b", type="int"),
        ]
        params_ba = [
            SkillParameter(name="b", type="int"),
            SkillParameter(name="a", type="str"),
        ]
        id1 = SkillHasher.compute_skill_id(self._make_definition(parameters=params_ab))
        id2 = SkillHasher.compute_skill_id(self._make_definition(parameters=params_ba))
        assert id1 == id2

    def test_source_hash_changes_id(self):
        id1 = SkillHasher.compute_skill_id(self._make_definition())
        id2 = SkillHasher.compute_skill_id(self._make_definition(source_hash="abc123"))
        assert id1 != id2

    def test_empty_params(self):
        defn = self._make_definition(parameters=[])
        skill_id = SkillHasher.compute_skill_id(defn)
        assert len(skill_id) == 64

    def test_fingerprint_returns_skill_fingerprint(self):
        defn = self._make_definition()
        fp = SkillHasher.fingerprint(defn)
        assert isinstance(fp, SkillFingerprint)
        assert fp.skill_id == SkillHasher.compute_skill_id(defn)
        assert fp.name == "web_search"
        assert fp.version == "1.0.0"

    def test_verify_matching(self):
        defn = self._make_definition()
        expected = SkillHasher.compute_skill_id(defn)
        assert SkillHasher.verify(defn, expected) is True

    def test_verify_non_matching(self):
        defn = self._make_definition()
        assert SkillHasher.verify(defn, "0" * 64) is False
