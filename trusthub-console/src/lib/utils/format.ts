export function formatDid(did: string, maxLen = 32): string {
  if (did.length <= maxLen) return did;
  const parts = did.split(":");
  if (parts.length >= 4) {
    const id = parts[3];
    return `${parts[0]}:${parts[1]}:${parts[2]}:${id.slice(0, 8)}...${id.slice(-4)}`;
  }
  return `${did.slice(0, maxLen - 3)}...`;
}

export function formatDate(iso: string): string {
  return new Date(iso).toLocaleString();
}

export function formatHash(hash: string, len = 12): string {
  if (hash.length <= len) return hash;
  return `${hash.slice(0, len)}...`;
}

export function formatScore(score: number): string {
  return (score * 100).toFixed(1) + "%";
}

export function trustColor(score: number): string {
  if (score >= 0.7) return "text-trust-high";
  if (score >= 0.4) return "text-trust-medium";
  return "text-trust-low";
}

export function trustBgColor(score: number): string {
  if (score >= 0.7) return "bg-trust-high";
  if (score >= 0.4) return "bg-trust-medium";
  return "bg-trust-low";
}

/** Show characters that are invisible or reverse the text, so nobody approves something else than they read. */
export function visible(text: string): string {
  return text.replace(/[\p{Cf}\p{Zl}\p{Zp}\p{Co}\p{Cn}ᅟᅠㅤﾠ]|(?![\n\t])\p{Cc}/gu, (c) =>
    `[U+${c.codePointAt(0)!.toString(16).toUpperCase().padStart(4, "0")}]`);
}
