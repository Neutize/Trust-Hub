"""Tests for policy file loader."""

import json
import tempfile
from pathlib import Path

import pytest

from trusthub.constants import PolicyEffect
from trusthub.exceptions import PolicyLoadError
from trusthub.policy.loader import load_policy_file, load_policy_json


class TestLoadPolicyJSON:
    def test_load_json_file(self, tmp_path):
        policy_data = {
            "version": "1.0",
            "default_effect": "deny",
            "roles": {
                "admin": {"name": "admin", "capabilities": ["*"]},
            },
            "bindings": [
                {"role": "admin", "subjects": ["did:trusthub:acme:admin-*"]},
            ],
            "rules": [
                {
                    "name": "allow-admin",
                    "subject": "role:admin",
                    "effect": "allow",
                    "priority": 200,
                },
            ],
        }
        f = tmp_path / "policy.json"
        f.write_text(json.dumps(policy_data))

        ps = load_policy_file(f)
        assert ps.version == "1.0"
        assert ps.default_effect == PolicyEffect.DENY
        assert "admin" in ps.roles
        assert len(ps.bindings) == 1
        assert len(ps.rules) == 1
        assert ps.rules[0].name == "allow-admin"

    def test_load_json_string(self):
        raw = json.dumps({
            "version": "1.0",
            "default_effect": "allow",
            "rules": [{"name": "r1", "subject": "*"}],
        })
        ps = load_policy_json(raw)
        assert ps.default_effect == PolicyEffect.ALLOW
        assert len(ps.rules) == 1

    def test_load_minimal_json(self, tmp_path):
        f = tmp_path / "minimal.json"
        f.write_text("{}")
        ps = load_policy_file(f)
        assert ps.version == "1.0"
        assert ps.default_effect == PolicyEffect.DENY
        assert ps.rules == []


class TestLoadPolicyYAML:
    def test_load_yaml_file(self, tmp_path):
        yaml_content = """
version: "1.0"
default_effect: deny
roles:
  operator:
    name: operator
    capabilities:
      - "tool:*"
bindings:
  - role: operator
    subjects:
      - "entity:agent"
rules:
  - name: allow-operators
    subject: "role:operator"
    action: tool_call
    resource: "tool:*"
    effect: allow
    priority: 100
"""
        f = tmp_path / "policy.yaml"
        f.write_text(yaml_content)

        try:
            ps = load_policy_file(f)
            assert ps.default_effect == PolicyEffect.DENY
            assert "operator" in ps.roles
            assert len(ps.rules) == 1
            assert ps.rules[0].resource == "tool:*"
        except PolicyLoadError as e:
            if "PyYAML is required" in str(e):
                pytest.skip("PyYAML not installed")
            raise

    def test_load_yml_extension(self, tmp_path):
        f = tmp_path / "policy.yml"
        f.write_text("version: '1.0'\ndefault_effect: allow\nrules: []\n")
        try:
            ps = load_policy_file(f)
            assert ps.default_effect == PolicyEffect.ALLOW
        except PolicyLoadError as e:
            if "PyYAML is required" in str(e):
                pytest.skip("PyYAML not installed")
            raise


class TestLoaderErrors:
    def test_file_not_found(self):
        with pytest.raises(PolicyLoadError, match="not found"):
            load_policy_file(Path("/nonexistent/policy.json"))

    def test_invalid_json(self, tmp_path):
        f = tmp_path / "bad.json"
        f.write_text("{invalid json")
        with pytest.raises(PolicyLoadError, match="parse"):
            load_policy_file(f)

    def test_unsupported_extension(self, tmp_path):
        f = tmp_path / "policy.xml"
        f.write_text("<policy/>")
        with pytest.raises(PolicyLoadError, match="Unsupported"):
            load_policy_file(f)

    def test_non_object_root(self, tmp_path):
        f = tmp_path / "array.json"
        f.write_text("[]")
        with pytest.raises(PolicyLoadError, match="object"):
            load_policy_file(f)

    def test_invalid_policy_structure(self, tmp_path):
        f = tmp_path / "bad_structure.json"
        f.write_text(json.dumps({"default_effect": "not_a_valid_effect"}))
        with pytest.raises(PolicyLoadError, match="Invalid policy"):
            load_policy_file(f)

    def test_invalid_json_string(self):
        with pytest.raises(PolicyLoadError, match="Invalid policy JSON"):
            load_policy_json("{bad json")
