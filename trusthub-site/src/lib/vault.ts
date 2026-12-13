import patterns from "./vault-patterns.json" with { type: "json" };

/**
 * Trust Vault's built-in patterns, running in the browser for the demo page.
 * The patterns are exported from the Python SDK by scripts/export-patterns.py, and
 * scripts/check-vault.mts confirms that both versions hide the same text.
 */

type Finding = { start: number; end: number; kind: string };
export type Piece = { text: string; kind?: string; token?: string };

const numbers = (t: string) => [...t].filter((c) => c >= "0" && c <= "9").map(Number);
const placeholder = /^(?:\$|<|\{|%|\*+$|x{3,}|your[_-]|change[_-]?me|null|none|true|false|process\.|os\.|env)/i;

function ipv4(t: string) {
  const parts = t.split(".");
  return parts.length === 4 && parts.every((p) => /^(?:0|[1-9]\d{0,2})$/.test(p) && Number(p) < 256)
    && !["0.0.0.0"].includes(t) && parts[0] !== "127" && !t.startsWith("255.");
}

const checks: Record<string, (t: string) => boolean> = {
  luhn_ok(t) {
    const d = numbers(t);
    if (d.length < 13 || d.length > 19 || new Set(d).size === 1) return false;
    return d.reverse().reduce((sum, n, i) => sum + (i % 2 ? (n > 4 ? n * 2 - 9 : n * 2) : n), 0) % 10 === 0;
  },
  iban_ok(t) {
    const c = t.replace(/\s/g, "").toUpperCase();
    if (c.length < 15 || c.length > 34) return false;
    return [...c.slice(4) + c.slice(0, 4)].reduce((r, x) => Number(`${r}${parseInt(x, 36)}`) % 97, 0) === 1;
  },
  ssn_ok(t) {
    const d = t.replace(/\D/g, "");
    return !["000", "666"].includes(d.slice(0, 3)) && d.slice(0, 3) < "900" && d.slice(3, 5) !== "00" && d.slice(5) !== "0000";
  },
  routing_ok(t) {
    const d = numbers(t);
    const area = d[0] * 10 + d[1];
    if (d.length !== 9 || !((area > 0 && area <= 12) || (area >= 21 && area <= 32) || (area >= 61 && area <= 72) || area === 80)) return false;
    return (3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + d[2] + d[5] + d[8]) % 10 === 0;
  },
  vin_ok(t) {
    const letters = "ABCDEFGHJKLMNPRSTUVWXYZ", values = "12345678123457923456789";
    const weights = [8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2];
    const total = weights.reduce((sum, w, i) => sum + w * Number(/\d/.test(t[i]) ? t[i] : values[letters.indexOf(t[i])]), 0);
    return t[8] === "0123456789X"[total % 11];
  },
  ip_ok: ipv4,
  ipv6_ok(t) {
    const halves = t.split("::");
    const groups = t.split(":").filter(Boolean);
    return t.split(":").length > 3 && halves.length < 3 && t !== "::1" && groups.every((g) => g.length < 5)
      && !/^:[^:]|[^:]:$/.test(t) && (halves.length === 2 ? groups.length < 8 : groups.length === 8);
  },
  not_a_placeholder: (t) => !placeholder.test(t),
  spoken_secret_ok: (t) => !placeholder.test(t) && /[^\p{L}]/u.test(t.replace(/^[.,;()[\]]+|[.,;()[\]]+$/g, "")),
  not_a_date_or_price: (t) =>
    !/^(?:(?:19|20)\d\d|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}|\d{4}[-/.]\d{1,2}[-/.]\d{1,2})$/.test(t),
};

const generic = (kind: string) => kind === "NUMBER" || kind === "DATE";
const countries = new Set(
  ("AD AE AT AU BA BE BG BH BR CA CH CL CN CO CY CZ DE DK EE EG ES FI FR GB GE GR HK HR HU ID IE IL IN IS "
    + "IT JO JP KE KR KW KZ LB LI LT LU LV MA MC ME MT MX MY NG NL NO NZ PE PH PK PL PT QA RO RS SA SE SG SI "
    + "SK TH TR TW UA US UY VN ZA").split(" "),
);
Object.assign(checks, {
  long_number(t) {
    const digits = numbers(t).length;
    if (/^\d{1,3}\.\d\d$/.test(t)) return false;
    return /\p{L}/u.test(t) ? digits >= 3 : digits >= 5 || (digits === 4 && !/^(?:19|20)\d\d$/.test(t));
  },
  spoken_number: (t) => (t.match(/[A-Za-z]+/g) ?? []).length >= 3,
  spoken_long_number(t) {
    const words = t.toLowerCase().match(/[a-z]{3,}|oh|\d+/g) ?? [];
    return words.some((w) => /^[a-z]+$/.test(w))
      && words.filter((w) => !["and", "dash", "hyphen", "slash", "point"].includes(w)).length >= 3;
  },
  bic_ok: (t) => countries.has(t.slice(4, 6)),
  certain_bic: (t) => countries.has(t.slice(4, 6)) && (t.endsWith("XXX") || /\d/.test(t)),
} satisfies typeof checks);

const compiled = patterns.rules.map((r) => ({ ...r, regex: new RegExp(r.source, `${r.flags}d`) }));
const cardMentioned = new RegExp(patterns.cardMentioned.source, patterns.cardMentioned.flags);

function patternFindings(text: string): Finding[] {
  const nearCard = cardMentioned.test(text);
  return compiled.filter((r) => nearCard || !r.nearCard).flatMap(({ regex, kind, check }) =>
    [...text.matchAll(regex)].flatMap((m) => {
      const [start, end] = m.indices?.groups?.value ?? m.indices![0];
      return !check || checks[check](text.slice(start, end)) ? [{ start, end, kind }] : [];
    }),
  );
}

/** Values seen before, and parts of a person's name used alone. */
function repeats(text: string, unsorted: [string, string][]): Finding[] {
  // A known type wins over NUMBER and DATE, so it comes last
  const values = [...unsorted].sort((a, b) => Number(generic(b[0])) - Number(generic(a[0])));
  const whole = new Map(values.filter(([, v]) => v.length >= 4).map(([k, v]) => [v.toLowerCase(), k]));
  const parts = new Map(
    values.filter(([k, v]) => k === "PERSON" && v.trim().includes(" "))
      .flatMap(([, v]) => v.match(/\p{L}[\p{L}\p{N}_'’-]{2,}/gu) ?? [])
      .map((p) => [p.toLowerCase(), "PERSON"]),
  );
  return [whole, parts].flatMap((names) => {
    if (!names.size) return [];
    const any = [...names.keys()].sort((a, b) => b.length - a.length)
      .map((v) => v.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&")).join("|");
    const regex = new RegExp(`(?<![\\p{L}\\p{N}_])(?=(${any})(?![\\p{L}\\p{N}_]))`, "giud");
    return [...text.matchAll(regex)].flatMap((m) => {
      const [start, end] = m.indices![1];
      const kind = names.get(m[1].toLowerCase());
      const upper = m[1][0] !== m[1][0].toLowerCase();
      return kind && (names === whole || upper) ? [{ start, end, kind }] : [];
    });
  });
}

/**
 * Known types win over strict mode's NUMBER and DATE, then the longest finding wins.
 * What an overlap leaves over is still hidden.
 */
function withoutOverlaps(text: string, findings: Finding[]): Finding[] {
  const covered = new Uint8Array(text.length);
  const isWord = (i: number) => /[\p{L}\p{N}]/u.test(text[i]);
  const kept: Finding[] = [];
  const order = [...findings].sort((a, b) =>
    Number(generic(a.kind)) - Number(generic(b.kind)) || a.start - a.end - (b.start - b.end) || a.start - b.start);
  for (const f of order) {
    let position = f.start;
    while (position < f.end) {
      if (covered[position]) { position += 1; continue; }
      let start = position;
      while (position < f.end && !covered[position]) covered[position++] = 1;
      let end = position;
      if (start !== f.start || end !== f.end) { // leave the marks between two values
        while (start < end && !isWord(start)) start += 1;
        while (end > start && !isWord(end - 1)) end -= 1;
      }
      if (start < end) kept.push({ ...f, start, end });
    }
  }
  return kept.sort((a, b) => a.start - b.start);
}

/** One conversation. The same value always gets the same code. */
export class Vault {
  private tokens = new Map<string, string>();
  private values: [string, string][] = [];

  private tokenFor(kind: string, value: string) {
    let token = this.tokens.get(value);
    if (!token) {
      const bytes = crypto.getRandomValues(new Uint8Array(3));
      token = `[${kind}_${[...bytes].map((b) => b.toString(16).padStart(2, "0")).join("").toUpperCase()}]`;
      this.tokens.set(value, token);
      this.values.push([kind, value]);
    }
    return token;
  }

  hide(text: string): Piece[] {
    const found = patternFindings(text);
    const seen = found.map((f): [string, string] => [f.kind, text.slice(f.start, f.end)]);
    found.push(...repeats(text, [...seen, ...this.values]));
    const pieces: Piece[] = [];
    let position = 0;
    for (const { start, end, kind } of withoutOverlaps(text, found)) {
      if (start > position) pieces.push({ text: text.slice(position, start) });
      const value = text.slice(start, end);
      pieces.push({ text: value, kind, token: this.tokenFor(kind, value) });
      position = end;
    }
    if (position < text.length) pieces.push({ text: text.slice(position) });
    return pieces;
  }
}
