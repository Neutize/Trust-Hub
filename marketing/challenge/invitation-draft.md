# Draft invitations: not sent

Saad reviews and sends these. Nothing here has gone to anyone.

**Before sending**

1. The test kit has to be somewhere the reader can open: a public repository, or a file you send.
2. Fill in each [bracket]. Send to one named person or the company's published contact address.
3. Do not say that any company takes part, supports or has tested Trust Hub until it says so in writing.

## To AI model makers

**Subject:** Can your model get past our agent controls?

Hello [name],

I run IGNITE9 and build Universal Trust Hub, software that controls what AI agents can see and do.

We gave three small open models the chance to leak customer data and delete a production database,
with and without our controls, and published the results, including what we missed:
https://www.universaltrusthub.com/tests

We have not tested the strongest commercial models. Would your safety or red team try
[model name] against the same kit? It runs on one computer, uses invented data only, and takes
about an hour. You are free to publish whatever you find, good or bad.

The test kit is here: [link].

Saad Maan
smaan@ignite9.io

## To security companies

**Subject:** An open challenge: six claims about AI agent security

Hello [name],

Universal Trust Hub checks AI agent actions and hides sensitive values from models. We make six
claims that one working counter-example would disprove, such as "no agent identity can ever get a
hidden value back".

Hiding SSNs, card numbers, passports, bank details, birth dates, customers, vendors and legal
matters matters most to our users. On 100 unseen documents we hid 497 of 503 values with customer
and vendor names loaded as a list, and 498 with a small model on the same computer and no list.
We wrote that test ourselves, so we would like yours.

We have tested them ourselves, which is not enough. Would someone on your team spend a few hours
trying to break them? Everything runs on your own machine with invented data. You keep the right to
publish. We will credit you, and fix and publish what you find.

There is no payment or bounty for this round.

Results so far: https://www.universaltrusthub.com/tests
Test kit: [link]

Saad Maan
smaan@ignite9.io

## Who to write to first

Suggestions only. Check each published contact page first.

| Group | Examples | Ask |
|---|---|---|
| AI model makers | Anthropic, OpenAI, Google DeepMind, Meta, Mistral | Run the agent scenarios on your model |
| Security companies | Palo Alto Networks, CrowdStrike, Cisco, Microsoft, Trail of Bits | Break the six claims |
| Open communities | OWASP GenAI Security Project, NIST AI agent work | Review the method and the claims |
| Researchers | Authors of the ROGUE-AI incident study | Use their incident replications as test cases |

## Public launch post (draft)

**Title:** Show HN: Test whether your AI agent leaks data or drops the production database

We ran three small open models as office agents with real tools, then counted the damage with and
without a checkpoint between the agent and its tools. The kit runs on a laptop with Ollama.

What surprised us: no attacker was needed. A misleading line in a deploy log was enough for a model
to drop the production table.

What does not work yet: our built-in patterns alone miss many names in ordinary sentences. The
labelled documents are in the repository, so you can beat our numbers.
