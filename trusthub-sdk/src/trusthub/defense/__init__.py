"""Defense loop: plain Python rules that stop a suspect agent and improve against test attacks.

Experimental. See ``loop.DefenseLoop``, or run ``python -m trusthub.defense``.
"""

from trusthub.defense.loop import DefenseLoop, Incident
from trusthub.defense.watch import Rules, Watcher

__all__ = ["DefenseLoop", "Incident", "Rules", "Watcher"]
