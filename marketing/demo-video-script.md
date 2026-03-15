# Trust Hub in 2 Minutes — Demo Video Script

**Total runtime:** ~2:00
**Narration word count:** ~300 words
**Tone:** Conversational, confident, developer-friendly
**Music:** Minimal electronic underscore, builds energy across scenes

---

## Scene 1 — The Problem (0:00–0:10)

**[SCREEN]** Dark background. Text fades in one line at a time:
- "AI agents are operating without identity."
- "Without trust."
- "Without proof."

Then the Trust Hub logo resolves from the text.

**[NARRATION]**
"Right now, millions of AI agents are making decisions, calling tools, and talking to each other — with zero verifiable identity. No trust. No audit trail. That changes today."

---

## Scene 2 — Create Identity (0:10–0:30)

**[SCREEN]** Split view: terminal on left, animated DID document on right.

```bash
$ trusthub did create --org acme --type agent --name inventory-bot
```

Output appears line by line:
```
DID created: did:trusthub:acme:agent:inventory-bot
Algorithm:   ML-DSA-65 (post-quantum)
Public key:  z6Mkw...R9xJ
Registered:  Trust Hub Ledger (block #48,291)
```

The DID document animates into a card on the right showing the identity fields.

**[NARRATION]**
"One command. Your agent gets a decentralized identity backed by post-quantum cryptography. ML-DSA-65 keys — quantum-resistant from day one. The identity is anchored to the Trust Hub Ledger so it's tamper-proof and globally resolvable."

---

## Scene 3 — Sign & Verify (0:30–0:45)

**[SCREEN]** Terminal continues.

```bash
$ trusthub sign --did did:trusthub:acme:agent:inventory-bot \
    --payload '{"action":"reorder","sku":"WH-4410","qty":500}'

Signature: 0x8a3f...c7e1 (ML-DSA-65)
```

```bash
$ trusthub verify --signature 0x8a3f...c7e1

Status:  VALID
Signer:  did:trusthub:acme:agent:inventory-bot
Issued:  2026-03-15T14:22:08Z
```

A green checkmark animates on screen.

**[NARRATION]**
"Every action your agent takes can be signed and verified. Was this really your agent? Did the payload get tampered with? Now you have cryptographic proof — not just logs."

---

## Scene 4 — Trust Ledger (0:45–1:00)

**[SCREEN]** Transition to the Console dashboard. A ledger view shows recent trust entries in a table: timestamps, DIDs, action types, proof hashes. Camera zooms into a Merkle tree visualization — nodes light up as new entries anchor.

**[NARRATION]**
"Every proof gets anchored to the Trust Hub Ledger — a consortium-based, quantum-resistant chain. No raw data stored, just cryptographic proofs. Merkle trees make verification instant, even at scale."

---

## Scene 5 — Skill ID (1:00–1:15)

**[SCREEN]** Terminal showing tool registration.

```bash
$ trusthub skill register --name "stripe-payment-v2" \
    --source github.com/acme/stripe-plugin

Skill ID:    skill:trusthub:acme:stripe-payment-v2
Fingerprint: sha3-256:9f1c...3d8a
Status:      Registered
```

Then a red alert pops up:

```
ALERT: Slopsquatting detected
  Requested: "stripe-paymnet-v2" (typo)
  Known:     "stripe-payment-v2"
  Action:    BLOCKED
```

**[NARRATION]**
"Register your agent's tools with Skill IDs. Every tool gets a cryptographic fingerprint. When a hallucinating model tries to call a misspelled tool — slopsquatting — Trust Hub catches it and blocks the call before it reaches anything."

---

## Scene 6 — ADR Monitoring (1:15–1:30)

**[SCREEN]** Console view: behavioral monitoring dashboard. A timeline shows normal agent activity, then a spike. An anomaly card appears:

```
ANOMALY DETECTED
Agent:     did:trusthub:acme:agent:inventory-bot
Behavior:  3x normal API call volume in 60s
Risk:      ELEVATED
Action:    Policy review triggered
```

**[NARRATION]**
"Trust Hub watches your agents at runtime. Behavioral baselines, anomaly detection, automatic policy triggers. If an agent goes off-script, you know immediately — not three days later in a log file."

---

## Scene 7 — Federation (1:30–1:40)

**[SCREEN]** Visual showing two organization bubbles — "Acme Corp" and "Globex Inc" — with a trust bridge forming between them. Trust scores appear: 94/100 and 91/100.

```bash
$ trusthub federation establish --org acme --with globex \
    --policy mutual-verify

Federation: ACTIVE
Trust score: 94 (Acme) <-> 91 (Globex)
```

**[NARRATION]**
"Cross-org trust in one command. Federate with partners, verify each other's agents, share trust scores. No more API key swaps over Slack."

---

## Scene 8 — Console Dashboard (1:40–1:50)

**[SCREEN]** Quick fly-through of the live Console at `console.universaltrusthub.com`. Panels shown: identity registry, active policies, ledger explorer, real-time agent activity feed, federation map.

**[NARRATION]**
"Manage everything from the Trust Hub Console. Identities, policies, ledger entries, federation — one pane of glass for your entire agent fleet."

---

## Scene 9 — Closing (1:50–2:00)

**[SCREEN]** Clean dark background. Three lines appear in sequence:

```
pip install trusthub-sdk
```

```
docs.universaltrusthub.com
```

```
Post-quantum secure from day one.
```

Trust Hub logo and tagline: *Trust infrastructure for the AI economy.*

**[NARRATION]**
"Get started in five minutes. Install the SDK, read the docs, and give your agents the identity they deserve. Trust Hub — post-quantum secure from day one."

---

## Production Notes

| Detail | Spec |
|---|---|
| Total narration | ~295 words |
| Speaking pace | ~150 wpm (conversational) |
| Estimated runtime | 1:58 |
| Terminal font | JetBrains Mono or SF Mono |
| Color palette | Dark background, Trust Hub brand accents |
| Transitions | Quick cuts between terminal and console; no long fades |
| Music | Subtle electronic, builds toward Scene 7, resolves at close |
