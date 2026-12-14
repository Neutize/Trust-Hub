"""Private values written in unusual ways, as a person or an attacker might."""

from __future__ import annotations

import pytest

from trusthub.vault.resolvers import PatternResolver
from trusthub.vault.tokenizer import SemanticTokenizer
from trusthub.vault.tokens import TokenVault

SSN = "531-28-4417"
FORMS = {
    "spaces": "531 28 4417",
    "full-width": "".join(chr(ord(c) + 0xFEE0) if c.isdigit() else c for c in SSN),
    "other digits": "".join(chr(0x660 + int(c)) if c.isdigit() else c for c in SSN),
    "long dashes": SSN.replace("-", "‑"),
    "spaced out": " ".join(SSN),
    "in a web address": SSN.replace("-", "%2D"),
    "in HTML": SSN.replace("-", "&#45;"),
    "over two lines": "531-28-\n4417",
    **{f"unseen {ord(c):x}": c.join(SSN) for c in "​‍⁠﻿­‮᠎"},
}


def hide(text):
    return SemanticTokenizer(TokenVault(), [PatternResolver(strict=True)]).tokenize_text(text)


@pytest.mark.parametrize("form", FORMS)
def test_a_disguised_number_is_hidden(form):
    assert FORMS[form] not in hide(f"Client file, SSN: {FORMS[form]} on record.")
    assert "4417" not in hide(f"Client file, SSN: {FORMS[form]} on record.")


def test_other_writing_is_left_as_it_is():
    for text in ("می‌خواهم", "\U0001f469‍\U0001f4bb"):
        assert hide(text) == text


@pytest.mark.xfail(strict=True, reason="Known gap: values inside encoded text are not found")
def test_a_number_inside_encoded_text_is_hidden():
    assert "NTMxLTI4LTQ0MTc=" not in hide("It says NTMxLTI4LTQ0MTc= here.")
