# How Trust Hub lines up with government guidance on AI agents

Written December 2026 for a security officer deciding whether to pilot it. Short version: **good
for a pilot with invented or low-risk data today. Not ready for regulated production data.**

CISA, NSA and partner agencies publish [*Careful Adoption of Agentic AI
Services*](https://www.cisa.gov/resources-tools/resources/careful-adoption-agentic-ai-services),
last updated in December 2026. We worked from a [law firm's
summary](https://www.mayerbrown.com/en/insights/publications/2026/06/multi-agency-guidance-on-securing-agentic-ai-systems)
of the May 2026 edition, so check the current one before relying on this table.

| The guidance asks for | Trust Hub today | Gap |
|---|---|---|
| A verifiable identity for each agent | Own ID and ML-DSA signing key per agent. `TrustAgent.open` keeps the same identity after a restart, in a file encrypted with your passphrase | The key is in your program's memory while it runs. Hardware key storage is not supported |
| Only the access each task needs | Rules for which agent may do which action on which resource. If the check fails, the answer is no | Only covers actions sent through Trust Hub. The [guard](guard.md) sends those of Claude Code and of MCP servers on the same computer, and an administrator can make it mandatory. It is new, and not a sandbox |
| Human approval for high-impact actions | A rule can say "ask a person". The request waits in the console, and a yes counts once, for 15 minutes, for exactly that request. A rule can need two people | You decide which actions need it. The console has no accounts for single people: two approvals need two keys and two names, so someone who can create keys could act as both. Give approvers their own keys |
| Careful handling of sensitive data | Values are hidden before the model call | Detection is not complete: see the [results](https://www.universaltrusthub.com/tests) |
| Monitoring that does not rely on the agent | Threat detection and quarantine. New: the hosted service also warns about slow, quiet misuse. It noticed 18 of 18 in our test, typically after 17 actions | All simulated. In harder tests the same method noticed 179 to 217 of 240. It learns for at least three days first, and it warns by default: you choose whether it may stop an agent |
| Audit records | Every answer the gateway gives an agent, every approval and every rule change goes into one signed record. If an answer cannot be recorded, it is no. Export it and check it offline with `trusthub decisions`, or copy it to your security system in OCSF format with `trusthub forward` | Save a receipt outside the service from time to time. Without one, whoever runs the server could cut off the end or write a new record. Up to 100 of the newest entries may not be signed yet. The general audit log and ledger are hash-chained, not signed, apart from vault events |
| Defenses against prompt injection | Limits the harm: a fooled agent still needs a rule, or a person, that allows the action | It does not detect every injection |

## Networks without internet

The gateway, the [guard](guard.md) and the check of the record need no service of ours, so they can
run on your own network. We have not yet tested the whole set-up, with the console, on a network
that is cut off. The agent's model is a separate question: it has to run there too.

## Post-quantum deadlines

[Executive Order
14412](https://www.federalregister.gov/documents/2026/06/25/2026-12909/securing-the-nation-against-advanced-cryptographic-attacks)
of 22 June 2026 covers high value assets and high impact systems of federal agencies, apart from
National Security Systems:

| By | What |
|---|---|
| 31 December 2030 | Post-quantum key exchange |
| 31 December 2031 | Post-quantum signatures |
| 31 December 2030 | Covered contractors meet NIST's FIPS, including the post-quantum ones. This needs a purchasing rule first, which the order asks to be proposed within 180 days |

Trust Hub signs with ML-DSA and exchanges keys with ML-KEM, the NIST standards. `trusthub scan`
helps to start the list of where old methods are in use.

**Validated cryptography.** The normal installation and the hosted service do not use a validated
module. For your own servers there is now [a gateway
image](../trusthub-gateway/Dockerfile.fips) whose signatures, key exchange and hashes run in the
OpenSSL FIPS provider 3.5.9, [certificate
5586](https://csrc.nist.gov/projects/cryptographic-module-validation-program/certificate/5586),
FIPS 140-3 level 1. It refuses to start without that module, and `trusthub fips` shows the check.
Trust Hub itself is not validated, and [some parts are not
covered](../trusthub-sdk/src/trusthub/crypto/fips.py), such as how AES-GCM gets its nonces. Show
that list to your assessor.

NIST's cybersecurity center is also [planning a practice guide on agent identity and
authorization](https://pages.nist.gov/nccoe-ai-identity/index.html). It is not finished.

## Needed before regulated production

| Need | Status |
|---|---|
| Independent security test | Not done. It has to be someone other than us |
| FIPS 140-3 validated cryptography | An image for your own servers uses a validated module, see above. The hosted service does not |
| FedRAMP or GovRAMP for the hosted service | Not started. Running the SDK inside your own authorized environment avoids the hosted service, but your own approval process still applies |
| Software bill of materials and signed releases | Built: each release will come with its parts list in CycloneDX and a signature that shows which code and workflow made it. The first one is not published yet. Until then, `trusthub scan . --sbom parts.json` makes the list from the source |
| Section 508 accessibility report for the console | Not done |
| Support agreement with response times | By contract |

## What no product can promise

These are not on our to-do list, because nobody can finish them. Plan for them with any vendor.

- **That an AI model cannot be fooled.** Text written to mislead a model sometimes will.
- **That every private value is found.** Our misses are in the [results](https://www.universaltrusthub.com/tests).
- **That every attack is noticed.** An attacker who does only what the agent always does looks like
  the agent.
- **Control over what goes around it.** An agent with its own database password does not need to ask.
  Take the password away.

So give each agent only what it needs. What it cannot reach does not depend on how clever it is.

## Other fields

Our guides for [financial services](https://www.universaltrusthub.com/guides/ai-agents-in-financial-services)
and [healthcare](https://www.universaltrusthub.com/guides/ai-agents-in-healthcare) list what their rules
ask for, what Trust Hub does and what is missing.

## A pilot worth running

1. Pick one app that sends text to a model. Use invented records.
2. Run the [leak test](../skills/trust-hub/scripts/leak_test.py) on it as it is, and keep the output.
3. Add Trust Vault and a policy. Run the same test again.
4. Have your own team try the [challenge](../CHALLENGE.md), and keep what they find.
