"""Restores tokens in a streamed answer, even when a token arrives in pieces."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator

from trusthub.vault.tokens import MAX_TOKEN_LENGTH, TOKEN

# The end of the text, if it could be the beginning of a token
_PARTIAL = re.compile(r"\[(?:[A-Z][A-Z0-9]{0,15}(?:_[0-9A-F]{0,6})?)?\Z")


class StreamingDetokenizer:
    """Feed it text as it arrives; it returns the text that is safe to pass on.

    Only a possible unfinished token is held back, never more than one token's length
    (25 characters), so ordinary text passes through without delay.
    """

    def __init__(self, restore: Callable[[str], str | None]) -> None:
        """``restore`` returns the value for a token, or None to leave the token as it is."""
        self._restore = restore
        self._held = ""

    def feed(self, chunk: str) -> str:
        """Add a piece of the stream and return what can be passed on now."""
        text = self._held + chunk
        partial = _PARTIAL.search(text, max(0, len(text) - MAX_TOKEN_LENGTH))
        cut = partial.start() if partial else len(text)
        self._held = text[cut:]
        return self._replace(text[:cut])

    def flush(self) -> str:
        """Return whatever is left when the stream ends."""
        text, self._held = self._held, ""
        return text

    def stream(self, chunks: Iterable[str]) -> Iterator[str]:
        """Restore a whole stream."""
        for chunk in chunks:
            if out := self.feed(chunk):
                yield out
        if rest := self.flush():
            yield rest

    def _replace(self, text: str) -> str:
        def value(match: re.Match[str]) -> str:
            restored = self._restore(match.group())
            return match.group() if restored is None else restored

        return TOKEN.sub(value, text)
