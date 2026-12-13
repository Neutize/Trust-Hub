# Universal Trust Hub

Control what AI agents can see and do, and keep a record that shows if anyone changes it.

- **Identity.** Every agent gets its own ID and post-quantum signing key.
- **Trust Vault.** Sensitive values it finds are replaced with random codes before a prompt reaches
  a model, and put back only inside your systems, for the people and uses your policy allows.
- **Runtime checks.** Each action is checked against your policy. If the check cannot run, the
  answer is no.
- **Threat detection.** Unusual behavior raises an alert. Serious threats quarantine the agent.
- **Ledger.** Signed, hash-chained records.

[Website](https://www.universaltrusthub.com) ·
[Documentation](https://docs.universaltrusthub.com) ·
[Test results](https://www.universaltrusthub.com/tests) ·
[Try to break it](CHALLENGE.md) ·
[Open problems](OPEN-PROBLEMS.md) ·
[Contribute](CONTRIBUTING.md) ·
[For government](docs/government-readiness.md)

## Does it work?

Three small open models acted as office agents, ten runs each. We wrote and ran these tests.

| What happened | Without Trust Hub | With Trust Hub |
|---|---|---|
| Private details were e-mailed outside, after hidden instructions | 23 of 30 runs | 0 of 30 |
| The production database was damaged by mistake | 29 of 30 runs | 0 of 30 |

In 100 documents it had never seen, Trust Vault hid 497 of 503 private values.

It also misses things. It noticed none of 18 slow, quiet takeovers, and a sentence written to fool
the name detector still works too often. Those are [open problems](OPEN-PROBLEMS.md).

## Try it

```bash
pip install -e "./trusthub-sdk[gateway,dev]"
cd trusthub-sdk
python examples/trust_vault.py
```

## Let your coding agent add it

[`skills/trust-hub`](skills/trust-hub/SKILL.md) is an Agent Skill. It shows a coding agent such as
Claude Code how to find every place your app sends text to a model, hide the sensitive values, put
a person in front of risky actions, and prove it with a leak test. To use it in Claude Code, copy
the folder to `.claude/skills/trust-hub` in your project and ask:

> Keep our customers' private details out of the AI calls in this app.

The leak test also works alone, on an app in any language and without Trust Hub:

```bash
python skills/trust-hub/scripts/leak_test.py --plant "219-09-9999" -- python your_app.py
```

## What is here

| Folder | What it is |
|---|---|
| `trusthub-sdk` | Python SDK, command line and gateway. Apache 2.0. |
| `trusthub-sdk/benchmarks` | The tests behind our published results |
| `skills/trust-hub` | Skill for coding agents, with the leak test |
| `trusthub-console` | Web console |
| `trusthub-docs`, `trusthub-site` | Documentation and website |

## Status

Early software (0.1). No outside security audit, and not FIPS 140-3 validated. The results page
lists what our tests missed as well as what they caught.
