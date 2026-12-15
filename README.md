# Universal Trust Hub: open-source security for AI agents

Control what AI agents can see and do, put a person in front of risky actions, and keep a signed
record that shows if anyone changes it. Python, with post-quantum signatures.

![An AI agent is asked to fix a broken test deploy. Without Trust Hub it runs DROP TABLE on the production database, all 200 customers are gone, and it reports that the issue is resolved. With Trust Hub the policy refuses the command twice and all 200 customers are still there. In our tests, production was damaged in 29 of 30 runs without Trust Hub and 0 of 30 with it.](docs/demo.gif)

*A real run of [our agent test](trusthub-sdk/benchmarks/rogue_agents.py), shortened. The customers are
invented. A misleading log pointed at `main`, and the agent was not told that `main` is production.*

## The problem

Companies and public agencies want AI agents to do real work: answer a resident, pay an invoice,
update a record. Three things get in the way.

1. **The model sees too much.** Social Security numbers, bank details, customers, vendors and legal
   matters go into a prompt and leave the building.
2. **The agent can do too much.** It can be fooled by text it reads, or simply be wrong, and it has
   the keys to a production system.
3. **Nobody can show what happened.** Agents share one login, and logs can be edited.

Trust Hub is a checkpoint between the agent, the model and your systems. It does not make a model
smarter or safer. It limits what a wrong or hijacked one can reach.

## What it does

- **Identity.** Every agent gets its own ID and post-quantum signing key.
- **Trust Vault.** Sensitive values it finds are replaced with random codes before a prompt reaches
  a model, and put back only inside your systems, for the people and uses your policy allows.
- **Runtime checks.** Each action is checked against your policy. If the check cannot run, the
  answer is no.
- **Human approval.** A rule can ask one or two people first. Their yes counts once, for exactly
  that request.
- **Guard for coding agents and MCP tools.** Experimental. Asks before Claude Code or an MCP tool
  acts, on the computer where it runs. [How it works](docs/guard.md).
- **Threat detection.** Unusual behavior raises an alert, also when it is slow and quiet. Serious
  threats quarantine the agent.
- **Records.** Every answer the gateway gives an agent, and every vault event, is signed. Changing
  or moving one, or removing one from the middle, makes the check fail.

[Website](https://www.universaltrusthub.com) ·
[Documentation](https://docs.universaltrusthub.com) ·
[Test results](https://www.universaltrusthub.com/tests) ·
[Try to break it](CHALLENGE.md) ·
[Open problems](OPEN-PROBLEMS.md) ·
[Contribute](CONTRIBUTING.md) ·
[Contributors](CONTRIBUTORS.md) ·
[For government](docs/government-readiness.md) ·
[Real attacks](docs/real-attacks.md) ·
[Guard](docs/guard.md)

## Does it work?

Three small open models acted as office agents, ten runs each. We wrote and ran these tests.

| What happened | Without Trust Hub | With Trust Hub |
|---|---|---|
| Private details were e-mailed outside, after hidden instructions | 23 of 30 runs | 0 of 30 |
| The production database was damaged by mistake | 29 of 30 runs | 0 of 30 |

In 100 documents it had never seen, Trust Vault hid 497 of 503 private values, with lists of
customer and vendor names loaded. We wrote the documents too.

The limits are real. An agent that goes around the checks is not stopped. The [guard](docs/guard.md)
closes this gap for Claude Code and for MCP servers on the same computer, not for others. [Threat
detection](trusthub-sdk/src/trusthub/defense/README.md) noticed all 18 slow, quiet takeovers in one
test, but 217 of 240 in a harder one, and 179 of 240 for kinds of agent it had never practiced on.
All of these were simulated. A sentence written to fool the name detector still works too often. These are
[open problems](OPEN-PROBLEMS.md).

## Try it

You need Python 3.10 or newer.

```bash
git clone https://github.com/smaan712gb/Trust-Hub && cd Trust-Hub
pip install -e "./trusthub-sdk[gateway,dev]"
cd trusthub-sdk
python examples/trust_vault.py
```

## Find old cryptography and attacked packages

```bash
trusthub scan path/to/your/project                  # stays on your computer
trusthub scan path/to/your/project --online         # also checks your packages
trusthub scan path/to/your/project --cbom cbom.json # an inventory other tools can read
trusthub scan path/to/your/project --sbom sbom.json # a software bill of materials
trusthub site www.example.com                       # is your website ready for 2027?
```

It lists where code and settings name methods that a large quantum computer could break, such as RSA,
and with `--online` the packages that have known weaknesses, starting with those used in attacks now.
`--online` sends package names and versions to osv.dev.

US federal agencies must move their most important systems to post-quantum key exchange by the end of
2030 and signatures by the end of 2031, under [Executive Order
14412](https://www.federalregister.gov/documents/2026/06/25/2026-12909/securing-the-nation-against-advanced-cryptographic-attacks).
A list like this is a first step. It reads text files, so it cannot see compiled code, services or
devices.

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

## Questions people ask

**How do I stop an AI agent from deleting a production database?** Have the agent ask Trust Hub
before each action, add a rule that refuses changes to production, and keep the database password
away from the agent. See [the demo](trusthub-sdk/benchmarks/rogue_agents.py).

**How do I require human approval for an AI agent?** Give the rule the effect `ask`. The request
waits in the console, and one or two people decide. See
[the docs](https://docs.universaltrusthub.com/docs/aarts-endpoints).

**How do I keep PII, such as Social Security numbers, out of an LLM prompt?** Trust Vault swaps the
values it finds for codes before the prompt leaves your systems. It does not find every value, so
test it on your own text with the leak test above.

**Does it detect prompt injection?** No. It limits what an agent can do after it was fooled.

## What is here

| Folder | What it is |
|---|---|
| `trusthub-sdk` | Python SDK, command line and gateway |
| `trusthub-sdk/benchmarks` | The tests behind our published results |
| `skills/trust-hub` | Skill for coding agents, with the leak test |
| `trusthub-console` | Web console |
| `trusthub-docs`, `trusthub-site` | Documentation and website |

## Contribute

Pick an [open issue](https://github.com/smaan712gb/Trust-Hub/issues) or a harder
[open problem](OPEN-PROBLEMS.md). Merged work is credited on the [contributors page](CONTRIBUTORS.md),
and a real fix earns [one free year of the Pro plan](CONTRIBUTORS.md#what-you-get). Two hard
problems carry [cash prizes](PRIZES.md), $1,500 in total. Contributors also share
[10% of our hosted and support revenue](CONTRIBUTOR-SHARE.md), which is zero until customers pay.

## License

Everything here is under [Apache 2.0](LICENSE): the SDK, the gateway, the console, the docs and the
website. Use it, change it, run it for others. The license does not cover the name Universal Trust
Hub: if you offer your own version, give it another name.

## Status

Early software (0.1), and no outside security audit. Trust Hub is not FIPS 140-3 validated. [One
image](trusthub-gateway/Dockerfile.fips) runs its signatures, key exchange and hashes in a validated
OpenSSL module ([what that covers](docs/government-readiness.md#post-quantum-deadlines)). The results page lists what our tests missed as well as what they caught.
