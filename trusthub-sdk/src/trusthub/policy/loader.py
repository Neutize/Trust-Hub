"""Policy loader — load PolicySet from YAML or JSON files."""

from __future__ import annotations

import json
from pathlib import Path

from trusthub.exceptions import PolicyLoadError
from trusthub.policy.models import PolicySet


def load_policy_file(path: Path | str) -> PolicySet:
    """Load a PolicySet from a YAML or JSON file.

    Args:
        path: Path to the policy file (.yaml, .yml, or .json).

    Returns:
        A validated PolicySet.

    Raises:
        PolicyLoadError: If the file cannot be read or parsed.
    """
    path = Path(path)

    if not path.exists():
        raise PolicyLoadError(f"Policy file not found: {path}")

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as e:
        raise PolicyLoadError(f"Cannot read policy file: {e}") from e

    suffix = path.suffix.lower()

    try:
        if suffix in (".yaml", ".yml"):
            try:
                import yaml
            except ImportError:
                raise PolicyLoadError(
                    "PyYAML is required to load YAML policy files. "
                    "Install with: pip install trusthub-sdk[gateway]"
                )
            data = yaml.safe_load(raw)
        elif suffix == ".json":
            data = json.loads(raw)
        else:
            raise PolicyLoadError(
                f"Unsupported policy file format: {suffix}. Use .yaml, .yml, or .json"
            )
    except (json.JSONDecodeError, Exception) as e:
        if isinstance(e, PolicyLoadError):
            raise
        raise PolicyLoadError(f"Failed to parse policy file: {e}") from e

    if not isinstance(data, dict):
        raise PolicyLoadError("Policy file must contain a YAML/JSON object at root")

    try:
        return PolicySet(**data)
    except Exception as e:
        raise PolicyLoadError(f"Invalid policy structure: {e}") from e


def load_policy_json(raw: str) -> PolicySet:
    """Load a PolicySet from a raw JSON string."""
    try:
        data = json.loads(raw)
        return PolicySet(**data)
    except Exception as e:
        raise PolicyLoadError(f"Invalid policy JSON: {e}") from e
