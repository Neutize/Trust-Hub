"""Wildcard matching for policies: the same on every system, and bounded in time."""

from __future__ import annotations

import posixpath
import re
import unicodedata
from collections.abc import Iterable
from fnmatch import translate
from functools import lru_cache
from urllib.parse import unquote

MAX_VALUE = 1024
MAX_PATTERN = 1024

_UNPRINTABLE = re.compile(r"[\x00-\x1f\x7f]")


def matches(value: str, pattern: str) -> bool:
    """Whether ``value`` fits a pattern with ``*``, ``?`` and ``[...]``, case included.

    Raises ValueError for very long input.
    """
    if pattern == "*" or value == pattern:
        return True
    if len(value) > MAX_VALUE or len(pattern) > MAX_PATTERN:
        raise ValueError(f"Too long to check against a policy: at most {MAX_VALUE} characters")
    if "?" in pattern or "[" in pattern:
        return _matches_any_wildcard(value, pattern)
    first, *middle, last = pattern.split("*") if "*" in pattern else (pattern, None)
    if last is None or len(value) < len(first) + len(last):
        return False
    if not (value.startswith(first) and value.endswith(last)):
        return False
    at, end = len(first), len(value) - len(last)
    for part in middle:
        found = value.find(part, at, end)
        if found < 0:
            return False
        at = found + len(part)
    return True


def _matches_any_wildcard(value: str, pattern: str) -> bool:
    """One step per character. A regular expression can take minutes on a crafted pattern."""
    # Bit n of ``state`` is set while the first n parts of the pattern fit the text so far
    fits, any_character, classes, stars, end = _compile(pattern)
    distinct = "".join(set(value))
    accepts = {c: fits.get(c, 0) | any_character for c in distinct}
    for regex, bit in classes:
        for c in regex.findall(distinct):
            accepts[c] |= bit
    state = 1 | (stars & 1) << 1
    for c in value:
        state = (state & accepts[c]) << 1 | state & stars
        state |= (state & stars) << 1
        if not state:
            return False
    return bool(state & end)


@lru_cache(maxsize=2048)
def _compile(pattern: str) -> tuple[dict[str, int], int, list[tuple[re.Pattern[str], int]], int, int]:
    pattern = re.sub(r"\*+", "*", pattern)
    fits: dict[str, int] = {}
    classes = []
    any_character = stars = at = 0
    bit = 1
    while at < len(pattern):
        c = pattern[at]
        close = -1
        if c == "[":
            start = at + 1 + (pattern[at + 1:at + 2] == "!")
            close = pattern.find("]", start + 1)
        if close > 0:
            regex = translate(pattern[at:close + 1])
            classes.append((re.compile(regex[:regex.rindex(")") + 1]), bit))
            at = close
        elif c == "*":
            stars |= bit
        elif c == "?":
            any_character |= bit
        else:
            fits[c] = fits.get(c, 0) | bit
        bit <<= 1
        at += 1
    return fits, any_character, classes, stars, bit


def check_text(text: str, what: str = "resource") -> None:
    """Raise ValueError for a resource or action that cannot be compared safely."""
    if len(text) > MAX_VALUE:
        raise ValueError(f"The {what} is too long: at most {MAX_VALUE} characters")
    if _UNPRINTABLE.search(text) or _UNPRINTABLE.search(_decoded(text)):
        raise ValueError(
            f"The {what} has a line break or control character. Name what is used, such as"
            " 'db:customers', not the whole command"
        )


def _decoded(text: str) -> str:
    for _ in range(10):  # %252F is %2F is /
        text, before = unquote(text), text
        if text == before:
            break
    return text


_WEB = re.compile(r"\s*(https?|wss?|ftp):", re.IGNORECASE)
_FULL_STOPS = str.maketrans(dict.fromkeys("\u3002\uff0e\uff61", "."))  # browsers read them as "."


def _host(host: str) -> str:
    """The host name a program would really look up."""
    host = re.sub(r":0*(80|443)$", "", host.rpartition("@")[2].translate(_FULL_STOPS)).rstrip(".")
    labels = []
    for label in host.split("."):
        try:
            labels.append(label if label.isascii() else label.encode("idna").decode("ascii"))
        except UnicodeError:
            labels.append(label)
    return ".".join(labels)


@lru_cache(maxsize=4096)
def _plain(text: str, *, is_pattern: bool = False) -> str:
    """One way to write what many addresses mean: no ``..``, ``//``, ``%2F`` or ``\\``."""
    # In a web address, what follows "?" belongs to the question, not the path. In a file
    # name it is part of the path, and in a pattern it is a wildcard
    is_web = not is_pattern and _WEB.match(text)
    question = re.search(r"[?#]", text) if is_web else None
    rest = text[question.start():] if question else ""
    path = _decoded(text[:question.start()] if question else text).replace("\\", "/")
    path = re.sub(r"^(https?|wss?|ftp):/+", r"\1://", path, flags=re.IGNORECASE)
    path = re.sub(r"^file:(/(?!/)|//localhost/)", "file:///", path, flags=re.IGNORECASE)
    scheme, mark, after = path.partition("://")
    start = ""
    if mark:
        host, slash, path = after.partition("/")
        start, path = scheme + mark + _host(host), slash + path
    if "/" in path:
        path = re.sub(r"/+", "/", re.sub(r";[^/]*", "", path))
        tail = "/" if path.endswith("/") else ""
        path = posixpath.normpath(path)
        path += tail if not path.endswith("/") else ""
    return start + path + rest


# Letters of other alphabets that look like a plain one, the ones most used to disguise names
_LOOK_ALIKES = str.maketrans(
    "\u0430\u0251\u03b1\u0432\u0441\u03f2\u0501\u0435\u04bb\u0570\u0456\u0131\u03b9\u0458\u03ba\u043a\u04cf"
    "\u0578\u043e\u03bf\u0585\u0440\u03c1\u0433\u0455\u0442\u03c4\u057d\u03c5\u03bd\u0475\u0461\u0445\u03c7\u0443\u04af"
    "\u02d0\u2236\u2215\u2044\u2010\u2011\u2012\u2013\u2212",
    "aaabccdehhiiijkklnooopprsttuuvvwxxyy" "::" "//" "-----",
)


def _undisguised(text: str) -> str:
    """Without accents, gaps and invisible marks, and with look-alike letters replaced."""
    text = unicodedata.normalize("NFKD", text).casefold().translate(_LOOK_ALIKES)
    return "".join(c for c in text if unicodedata.category(c)[0] not in "MZC")


@lru_cache(maxsize=512)
def _refusal_spellings(resource: str) -> tuple[str, ...]:
    # Letters nobody can see, and look-alikes such as full-width letters
    seen = "".join(c for c in resource if unicodedata.category(c) != "Cf")
    seen = unicodedata.normalize("NFKC", seen).strip()
    plain, path = _plain(seen), _plain(re.split(r"[?#]", seen)[0])
    spellings = {resource, plain, path}
    for text in (plain, path):
        if text.startswith("file:///"):
            spellings.add(text[len("file://"):])
        elif "://" not in text and "/" in text:
            spellings.add(posixpath.normpath("/" + text.lstrip("/")))
    spellings |= {_plain(_undisguised(_decoded(text))) for text in (plain, path)}
    spellings |= {s.rstrip("/") for s in spellings if len(s) > 1}
    return tuple({s.casefold() for s in spellings})


@lru_cache(maxsize=4096)
def _refusal_patterns(pattern: str) -> tuple[str, ...]:
    return tuple({pattern.casefold(), _plain(pattern, is_pattern=True).casefold()})


def blocked(resource: str, pattern: str) -> bool:
    """For refusals: any common spelling, upper or lower case.

    This is a safety net. No list of spellings is complete, so prefer naming what is allowed.
    """
    return any(
        matches(s, p) for p in _refusal_patterns(pattern) for s in _refusal_spellings(resource)
    )


def allowed(resource: str, patterns: Iterable[str]) -> bool:
    """For permission: it has to fit both as written and in its plain form."""
    patterns = list(patterns)
    plain = _plain(resource)
    return any(matches(resource, p) for p in patterns) and any(
        _fits(plain, _plain(p, is_pattern=True)) for p in patterns
    )


def _fits(resource: str, pattern: str) -> bool:
    """As ``matches``, but a ``*`` in a host name stays inside the host name."""
    scheme, mark, rest = resource.partition("://")
    pattern_scheme, pattern_mark, pattern_rest = pattern.partition("://")
    if not (mark and pattern_mark):
        return matches(resource, pattern)
    host = re.split(r"[/?#]", rest, maxsplit=1)[0]
    pattern_host, slash, pattern_path = pattern_rest.partition("/")
    if not slash and pattern_host.endswith("*"):
        pattern_path = "*"
    return (
        matches(scheme, pattern_scheme)
        and matches(host, pattern_host)
        and matches(rest[len(host):], slash + pattern_path)
    )
