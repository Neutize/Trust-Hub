"""Tokens split across streamed chunks."""

import pytest

from trusthub.vault import StreamingDetokenizer
from trusthub.vault.tokens import MAX_TOKEN_LENGTH

VALUES = {"[ORG_7F3A9C]": "Acme Defense Corp", "[SSN_00BEEF]": "219-09-9999"}
TEXT = "Dear [ORG_7F3A9C], re [SSN_00BEEF]: list[0] = [A_b], [NOPE_123456] [ORG_7F3A9C][SSN_00BEEF] ["
EXPECTED = (
    "Dear Acme Defense Corp, re 219-09-9999: list[0] = [A_b], [NOPE_123456] "
    "Acme Defense Corp219-09-9999 ["
)


def run(chunks):
    return "".join(StreamingDetokenizer(VALUES.get).stream(chunks))


def test_split_in_two_at_every_position():
    for i in range(len(TEXT) + 1):
        assert run([TEXT[:i], TEXT[i:]]) == EXPECTED


def test_split_in_three_at_every_pair_of_positions():
    for i in range(len(TEXT) + 1):
        for j in range(i, len(TEXT) + 1):
            assert run([TEXT[:i], TEXT[i:j], TEXT[j:]]) == EXPECTED


@pytest.mark.parametrize("size", [1, 2, 3, 7])
def test_small_chunks(size):
    assert run([TEXT[i:i + size] for i in range(0, len(TEXT), size)]) == EXPECTED


def test_never_holds_back_more_than_one_token():
    stream = StreamingDetokenizer(VALUES.get)
    fed = passed = 0
    for character in "[ABCDEFGHIJKLMNOPQRSTUVWXYZ_123 plain text [ORG_7F3A9 then more [" * 3:
        fed += 1
        passed += len(stream.feed(character))
        assert fed - passed <= MAX_TOKEN_LENGTH


def test_plain_text_is_not_delayed():
    stream = StreamingDetokenizer(VALUES.get)
    assert stream.feed("Hello there") == "Hello there"
    assert stream.flush() == ""


def test_restored_value_is_not_restored_again():
    values = {"[A_111111]": "[B_222222]", "[B_222222]": "secret"}
    assert "".join(StreamingDetokenizer(values.get).stream(["[A_11", "1111]"])) == "[B_222222]"
