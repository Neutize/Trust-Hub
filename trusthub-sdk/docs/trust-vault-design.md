# Trust Vault design

Trust Vault replaces sensitive values with random typed codes before text reaches an AI model,
and restores them only for people or for the deployment's own service identity after approval.

Built so far: the `trusthub.vault` package. Designed but not built: the parts marked *later*.

## Where it fits

```mermaid
flowchart LR
  subgraph org["Your systems"]
    src["Apps, files, SAP or Oracle"]
    subgraph hub["Trust Hub"]
      id["1 Identity: DIDs"]
      pol["2 Policy"]
      vault["3 Trust Vault: hide and restore"]
      run["4 Runtime checks (AARTS)"]
      adr["5 Threat detection (ADR)"]
      led["6 Ledger: signed, hash-chained"]
      cry["7 Crypto: ML-DSA, ML-KEM, AES-256-GCM"]
      con["8 Gateway and console"]
    end
    agent["AI agent (blind)"]
    svc["Service identity"]
    people["People who approve"]
    ont["Metadata service, optional"]
  end
  llm["Outside AI model"]

  src --> vault
  ont -- "field classes, never values" --> vault
  vault -- "codes only" --> agent
  agent <-- "codes only" --> llm
  agent -- "proposed action" --> run
  run --> people
  people -- "signed approval" --> vault
  vault -- "real values" --> svc
  svc -- "approved write" --> src
  id --> pol --> vault
  adr -- "quarantine ends access" --> vault
  vault --> led
  cry --- led
  con --- run
```

A model that never sees a value cannot leak it. It can still propose a harmful action, so the
other half is containment: least access, runtime checks, writes to development systems only
where possible, and approval by people (`approvals_required=2` for two of them).

## Files

```
src/trusthub/vault/
  tokens.py      token format, in-memory token map
  resolvers.py   what is sensitive: patterns, strict mode, lists, field names and rules, local model,
                 outside metadata service
  tokenizer.py   text, JSON-like data, XML and CSV
  streaming.py   restores codes split across streamed chunks
  vault.py       sessions, who may restore, approvals, quarantine
  audit.py       signed ledger events and their verification
  middleware/    later: OpenAI, Anthropic, MCP JSON-RPC, generic JSON and XML, for self-hosted gateways
  backends/      later: Redis, HashiCorp Vault, PKCS#11, with ML-KEM and AES-256-GCM envelopes
cli/commands/    later: trusthub console vault (inspect-policy, test-redact, rotate-keys, verify-audit)
rust/vault-accel/  later, only if measurements show Python is too slow
```

## What changed from the first specification, and why

| First idea | Now | Reason |
|---|---|---|
| Stored, encrypted vault by default | In memory, one per session, never written | The safest store is none. Stored backends are for a separate data pipeline and will be off by default. |
| Format-preserving tokens | Typed random codes, such as `[ORG_7F3A9C]` | Format-preserving values look real, can be mistaken for data, and leak their shape. |
| Amounts that keep their ratios | Random codes | Ratios plus one known amount reveal all the others. |
| Hide only what can be identified | Strict mode hides any long number, code or date | On unseen documents, labels and checksums alone found about a third of the values. Hiding too much costs little, because the values come back. |
| 4 hexadecimal digits | 6 | Fewer chance matches with a code the model makes up. |
| Agents restore with a credential | Agents never restore | Otherwise a hijacked agent only has to obtain one credential. |
| "Unbreakable", "quantum-safe" | Not claimed | The codes are random, but the surrounding system can fail. No FIPS 140-3 validated module is used. |
| Approval of a session | Approval of one exact text, once | Stops an approved answer from being swapped for another. |
| Tokens stored in SAP, Oracle or Kafka | A separate later product | It needs key rotation, search and recovery, and has different risks. |

## Known limits

- Patterns miss names with no title, label or list entry. Measure on your own documents.
- Strict mode, the default, also hides harmless order numbers and dates. The model cannot
  calculate with them.
- The same value gets the same code within a session. If the app passes an agent's own guesses
  through the session, the agent can see which one matches. Keep sessions short.
- Surrounding text can still identify someone.
- The vault protects only what is passed through it. A tool the agent calls directly can return
  real values, so tokenize tool results as well as prompts.
- Restored numbers come back as text.
- Each vault event is signed together with everything before it, so edits, moves, copies, forgeries
  and gaps show. Entries cut off the end do not: keep the Merkle root somewhere else and compare.
