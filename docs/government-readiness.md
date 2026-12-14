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
| A verifiable identity for each agent | Own ID and ML-DSA signing key per agent | Identities do not yet survive a restart in the SDK without extra work |
| Only the access each task needs | Rules for which agent may do which action on which resource. If the check fails, the answer is no | Only covers actions sent through Trust Hub |
| Human approval for high-impact actions | Signed approval of one exact text, once, by one or two people | You decide which actions need it. In the Python SDK only: the console has no approval step yet |
| Careful handling of sensitive data | Values are hidden before the model call | Detection is not complete: see the [results](https://www.universaltrusthub.com/tests) |
| Monitoring that does not rely on the agent | Threat detection and quarantine | The hosted service misses slow, quiet misuse: 0 of 18 in our test. The experimental defense loop in the SDK noticed all 18, and 179 to 217 of 240 in harder simulated tests |
| Audit records | Vault events are signed, so editing, moving or removing one shows. Other records are hash-chained | Cutting off the newest entries shows only if you keep the Merkle root elsewhere. The hosted service keeps its answers to agents as activity, not yet in this log. Hash-chained records without a signature can be rebuilt by someone who controls the server |
| Defenses against prompt injection | Limits the harm. It does not detect every injection | The model can still be fooled |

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

Trust Hub signs with ML-DSA and exchanges keys with ML-KEM, the NIST standards. The module it uses
is not FIPS 140-3 validated, so it does not meet a requirement for validated cryptography. `trusthub
scan` helps to start the list of where old methods are in use.

NIST's cybersecurity center is also [planning a practice guide on agent identity and
authorization](https://pages.nist.gov/nccoe-ai-identity/index.html). It is not finished.

## Needed before regulated production

| Need | Status |
|---|---|
| Independent security test | Not done |
| FIPS 140-3 validated cryptography | Not validated |
| FedRAMP or GovRAMP for the hosted service | Not started. Running the SDK inside your own authorized environment avoids the hosted service, but your own approval process still applies |
| Software bill of materials and signed releases | Not published |
| Section 508 accessibility report for the console | Not done |
| Support agreement with response times | By contract |

## Other fields

Our guides for [financial services](https://www.universaltrusthub.com/guides/ai-agents-in-financial-services)
and [healthcare](https://www.universaltrusthub.com/guides/ai-agents-in-healthcare) list what their rules
ask for, what Trust Hub does and what is missing.

## A pilot worth running

1. Pick one app that sends text to a model. Use invented records.
2. Run the [leak test](../skills/trust-hub/scripts/leak_test.py) on it as it is, and keep the output.
3. Add Trust Vault and a policy. Run the same test again.
4. Have your own team try the [challenge](../CHALLENGE.md), and keep what they find.
