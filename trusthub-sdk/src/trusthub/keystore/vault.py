"""Platform-specific key protection utilities.

Provides optional platform-native key protection (e.g., Windows DPAPI).
Falls back to passphrase-based protection on unsupported platforms.
"""

from __future__ import annotations

import sys


def is_platform_vault_available() -> bool:
    """Check if platform-native key protection is available."""
    if sys.platform == "win32":
        try:
            import ctypes

            return hasattr(ctypes, "windll")
        except ImportError:
            return False
    return False


def get_platform_name() -> str:
    """Return the current platform name."""
    return sys.platform
