"""Write the SDK's built-in patterns in a form browsers can run, for the demo page.

    python trusthub-site/scripts/export-patterns.py

Also writes what the SDK hides in the test documents, so `node scripts/check-vault.mts` can
confirm the browser version hides exactly the same.
"""

import json
import re
import sys
from pathlib import Path

from trusthub.vault import SemanticTokenizer, TokenVault
from trusthub.vault.resolvers import (
    _CARD_DETAILS,
    _CARD_MENTIONED,
    DEFAULT_PATTERNS,
    STRICT_PATTERNS,
)
from trusthub.vault.tokens import TOKEN

ROOT = Path(__file__).resolve().parents[2]


def convert(pattern: str) -> tuple[str, str]:
    """Python regex to JavaScript: spell out (?i:...) groups, named groups and escapes."""
    flags = "gu"
    lead = re.match(r"\(\?([im]+)\)", pattern)
    if lead:
        flags += lead[1]
        pattern = pattern[lead.end():]
    out, stack, ignore, in_class, i = [], [], False, False, 0
    while i < len(pattern):
        c = pattern[i]
        if c == "\\":
            pair = pattern[i:i + 2]
            i += 2
            if pair == r"\Z":
                out.append(r"(?![\s\S])")
            elif pair == r"\w":
                out.append(r"\p{L}\p{N}_" if in_class else r"[\p{L}\p{N}_]")
            elif pair == r"\b":
                # JavaScript's own \b knows only unaccented letters
                w = r"[\p{L}\p{N}_]"
                out.append(rf"(?:(?<={w})(?!{w})|(?<!{w})(?={w}))")
            elif pair[1] in "\"' @:;,=#%&~`!<>_":
                out.append(pair[1])
            else:
                out.append(pair)
            continue
        if in_class:
            if c == "]":
                in_class = False
            elif ignore and c.isascii() and c.isalpha():
                nxt = pattern[i + 1:i + 3]
                if len(nxt) == 2 and nxt[0] == "-" and nxt[1].isalpha():
                    out.append(f"{c.lower()}-{nxt[1].lower()}{c.upper()}-{nxt[1].upper()}")
                    i += 3
                    continue
                c = c.lower() + c.upper()
            elif c == "[":
                c = r"\["
            elif c == "-" and pattern[i - 1] != "[" and pattern[i + 1] != "]" and pattern[i - 2] == "\\":
                c = r"\-"
            out.append(c)
            i += 1
            continue
        if c == "[":
            in_class = True
            out.append(c)
            i += 1
            if pattern[i] == "^":
                out.append("^")
                i += 1
            continue
        if c == "(":
            stack.append(ignore)
            for start, text, now in (("(?i:", "(?:", True), ("(?P<value>", "(?<value>", ignore)):
                if pattern.startswith(start, i):
                    out.append(text)
                    ignore = now
                    i += len(start)
                    break
            else:
                head = re.match(r"\((?:\?(?::|=|!|<=|<!))?", pattern[i:])[0]
                out.append(head)
                i += len(head)
            continue
        if c == ")":
            ignore = stack.pop()
        elif ignore and c.isascii() and c.isalpha():
            c = f"[{c.lower()}{c.upper()}]"
        elif c == "]":
            c = r"\]"
        out.append(c)
        i += 1
    return "".join(out), flags


def main() -> None:
    rules = []
    for p in DEFAULT_PATTERNS + STRICT_PATTERNS + _CARD_DETAILS:
        source, flags = convert(p.regex.pattern)
        check = p.check and (p.check.__name__ if p.check.__name__ != "<lambda>" else "ipv6_ok")
        rules.append({"kind": p.kind, "source": source, "flags": flags, "check": check or None,
                      "nearCard": p in _CARD_DETAILS})
    card_source, card_flags = convert(_CARD_MENTIONED.pattern)
    target = ROOT / "trusthub-site" / "src" / "lib" / "vault-patterns.json"
    target.write_text(json.dumps(
        {"cardMentioned": {"source": card_source, "flags": card_flags.replace("g", "")}, "rules": rules},
        ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    expected = []
    for name in ("set_a", "set_b", "set_c", "set_d", "set_e"):
        raw = (ROOT / f"trusthub-sdk/benchmarks/corpus/{name}.json").read_text(encoding="utf-8")
        for doc in json.loads(raw.replace("<join>", "")):
            clean = SemanticTokenizer(TokenVault()).tokenize(doc["text"])
            expected.append({"id": doc["id"], "text": doc["text"],
                             "clean": TOKEN.sub(lambda m: m.group()[:-8] + "]", clean)})
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(expected, ensure_ascii=False), encoding="utf-8")
    print(f"{len(rules)} patterns")


if __name__ == "__main__":
    main()
