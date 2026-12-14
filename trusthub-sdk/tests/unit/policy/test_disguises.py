"""Thousands of disguised names, made at random, against one rule that refuses."""

from __future__ import annotations

import random

import pytest

from trusthub.policy.matching import allowed, blocked

LOOKS_LIKE = {
    "a": "аɑａ", "o": "оοｏ", "d": "ԁｄ", "p": "рｐ",
    "c": "сｃ", "i": "іｉı", "n": "ոｎ", "e": "еｅ",
    "u": "ս", "t": "ｔт", "r": "ｒг", ":": "：﹕ː",
    "/": "／⁄∕",
}
INVISIBLE = "​‍­﻿⁠́‮͏᠎️\U000e0041  \t"


def disguise(rng: random.Random, name: str) -> str:
    parts = []
    for c in name:
        chance = rng.random()
        if chance < 0.08 and c in LOOKS_LIKE:
            c = rng.choice(LOOKS_LIKE[c])
        elif chance < 0.13:
            c = c.upper()
        elif chance < 0.18:
            c = f"%{ord(c):02x}" if rng.random() < 0.7 else f"%25{ord(c):02x}"
        elif chance < 0.23:
            c += rng.choice(INVISIBLE)
        elif c == "/" and chance < 0.5:
            c = rng.choice(["//", "/./", "/x/../", "\\", "/;a/"])
        parts.append(c)
    return "".join(parts)


@pytest.mark.parametrize(("name", "rule"), [
    ("db:production", "db:production*"), ("db:production/customers", "db:production*"),
    ("/finance/report", "/finance/*"),
])
def test_a_refusal_holds_for_disguised_names(name, rule):
    rng = random.Random(20261214)
    missed = [d for d in (disguise(rng, name) for _ in range(4_000)) if not blocked(d, rule)]
    assert not missed, [ascii(m) for m in missed[:5]]


def test_a_permission_does_not_cover_disguised_names():
    rng = random.Random(7)
    for _ in range(4_000):
        name = disguise(rng, "db:production")
        assert name == "db:production" or not allowed(name, ["db:production"]), ascii(name)


@pytest.mark.parametrize("name", [
    "db:staging", "db:products", "/financial/report", "/crm/Müller", "/crm/Иван",
])
def test_other_names_are_not_refused(name):
    assert not blocked(name, "db:production*") and not blocked(name, "/finance/*")
