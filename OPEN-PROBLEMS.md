# Open problems

These are unsolved here, and we think hard. Each has a test you can run, today's score, and what
better looks like. Beat a score and your name goes in the table.
Problems 2 and 3 also carry [cash prizes](PRIZES.md).

| # | Problem | Today | Better means | Start here |
|---|---|---|---|---|
| 1 | **Notice quiet misuse of everyday things.** A hijacked agent slowly takes more of what it is allowed to use, such as customer records. | The method the hosted service now uses noticed 62 of 81, and 31 of 67 for kinds of agent it never practiced on | More, with no more than 0.02 false alarms per agent per week | `benchmarks/defense_loop.py`, `src/trusthub/defense/watch.py` |
| 2 | **A detector that text cannot fool.** The writer knows how our check works and adds one sentence. | 164 of 243 values stay hidden, against 229 without the attack | Close to 229 | `benchmarks/fool_the_detector.py`, `LocalModelResolver` |
| 3 | **Find names without a list, fast.** | 195 of 199, at about 6 seconds per document | The same in under 0.1 seconds, on a normal computer | `benchmarks/sensitive_values.py`, `SensitivityResolver` |
| 4 | **Hide less that is harmless.** | 156 ordinary values hidden with the 497 private ones | Fewer, with none of the 497 lost | `PatternResolver(strict=True)` |
| 5 | **Stop an agent that goes around the checks.** It has its own database password. | Not stopped | Keys the agent can use but never hold | `src/trusthub/gateway/routes/proxy.py` |
| 6 | **Replay.** A gateway signature does not cover the path, service and time. | A captured request could be sent again | A signature over all of it, and each one accepted once | `src/trusthub/gateway/routes/proxy.py` |
| 7 | **All of FIPS 140-3.** [An image](trusthub-gateway/Dockerfile.fips) now runs signatures, key exchange and hashes in a validated module. Encryption is not an approved service there, because we make the AES-GCM nonce. | 3 of 4 | Nonces and keys made inside the module, with a test proving it | `src/trusthub/crypto/symmetric.py` |
| 8 | **Guessing.** Equal values get equal codes, so a model whose own guesses pass through the session can find a birth date. | 365 guesses in one message | A limit that stops this and still lets a 5,000-row table through | `src/trusthub/vault/tokenizer.py` |
| 9 | **Other languages.** Finding private values is tested in English only. | No score | A labelled test set and rules for your language | `benchmarks/corpus/` |
| 10 | **Values inside encoded text**, such as base64 in an e-mail attachment. | Not found | Found, with no more ordinary text hidden | `src/trusthub/vault/tokenizer.py` |

Paths are inside `trusthub-sdk/`. Found something worse than all of these? See
[SECURITY.md](SECURITY.md) if it could hurt a user, or [CHALLENGE.md](CHALLENGE.md) if not.

## Smaller first tasks

- Fix one kind of warning from `ruff check src`.
- Add your country's ID or tax number, with its check digit and five examples that must stay visible.
- Teach the leak test a new provider format.
- Repair one of the 18 outdated tests in `tests/e2e`. They need a running gateway: see "Run the
  gateway" in [the SDK's README](trusthub-sdk/README.md).
