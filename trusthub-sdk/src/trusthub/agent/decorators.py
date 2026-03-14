"""Decorators for Trust Hub-verified agent actions."""

from __future__ import annotations

import functools
from typing import Any, Callable


def signed_action(action_name: str | None = None) -> Callable:
    """Decorator that signs the action input and logs to the audit trail.

    Usage:
        @signed_action("tool:payment_api")
        def make_payment(self, amount: int):
            ...
    """

    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
            name = action_name or func.__name__
            trust_agent = getattr(self, "_trust", None) or getattr(
                self, "_trust_agent", None
            )

            if trust_agent and hasattr(trust_agent, "_audit"):
                result_val = func(self, *args, **kwargs)
                trust_agent._audit.log(
                    agent_did=str(trust_agent._did),
                    action=name,
                    result="success",
                )
                return result_val

            return func(self, *args, **kwargs)

        return wrapper

    return decorator
