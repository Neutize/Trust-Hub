// Usage: python scripts/export-patterns.py expected.json && node scripts/check-vault.mts expected.json
import { readFileSync } from "node:fs";
import { Vault } from "../src/lib/vault.ts";

const documents: { id: string; text: string; clean: string }[] = JSON.parse(readFileSync(process.argv[2], "utf-8"));
let different = 0;
for (const { id, text, clean } of documents) {
  const mine = new Vault().hide(text).map((p) => (p.kind ? `[${p.kind}]` : p.text)).join("");
  if (mine !== clean) {
    different += 1;
    const at = [...mine].findIndex((c, i) => c !== clean[i]);
    console.log(id, "\n  browser:", JSON.stringify(mine.slice(Math.max(0, at - 40), at + 50)), "\n  python: ", JSON.stringify(clean.slice(Math.max(0, at - 40), at + 50)));
  }
}
console.log(`${documents.length - different} of ${documents.length} documents match the Python SDK`);
process.exitCode = different ? 1 : 0;
