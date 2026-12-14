---
name: trust-hub
license: Apache-2.0
description: Keep sensitive data out of AI model calls and keep AI agents under control, using the Trust Hub Python SDK (Trust Vault, policies, threat detection, signed audit log). Use this whenever someone builds or changes an app, chatbot, RAG pipeline or agent that sends text to an LLM (OpenAI, Anthropic, Bedrock, Ollama, LangChain, any provider) and that text can contain SSNs, card or bank numbers, passports, birth dates, patient records, customer or vendor names, legal matters or passwords, even if nobody says "Trust Hub". Also use it for requests about redacting, masking, anonymizing or tokenizing PII, PHI or PCI data before an API call, human approval before an agent acts, stopping or quarantining a rogue agent, or proving what an agent did.
---

# Trust Hub

Two jobs, and most apps need both:

1. **Blind the model.** Sensitive values are replaced with codes like `[SSN_7F3A9C]` before a
   request leaves, and put back only for a person reading the answer.
2. **Contain the agent.** A blind agent can still do harm: it can delete, send or pay using
   codes. Limit what it may do and have a person approve what cannot be undone.

Say both halves to the user. Hiding data does not stop a bad action.

## Before you start

- It is a Python 3.10+ library. Check with `python -c "import trusthub.vault"`. If it is
  missing, install it from a copy of the Trust Hub repository (`pip install ./trusthub-sdk`).
  It is not on PyPI yet, so do not install a package of that name from there.
- If the app is not in Python, put its model calls behind a small Python service that uses the
  vault. Do not rewrite the detection rules in another language.

## Steps

### 1. Find every way out

Search the whole project, not just the file you were shown. Text reaches a provider through
chat calls, and also through tool results, retrieved documents, embeddings, conversation
history, system prompts with customer data in them, fine-tuning files, retries and fallback
providers. Prompts also leak sideways into logs, traces, caches and error trackers.

List what you found, and say which you covered. One forgotten call undoes the rest.

Then ask of each field whether the model needs it at all. What is never sent cannot leak, so
leaving out a bank account or birth date beats hiding it. Hide what is left.

### 2. Send them all through one function

```python
from pathlib import Path
from trusthub import DIDResolver, LedgerStore, TrustAgent
from trusthub.vault import MODEL_NOTE, KnownValuesResolver, PatternResolver, FieldNameResolver, TrustVault

registry = DIDResolver()
def identity(kind):  # "organization", "agent" or "human"
    return TrustAgent.create(org="acme", entity_type=kind, resolver=registry,
                             audit_path=Path("data/audit.db"))  # else it goes to the home folder

service, agent = identity("organization"), identity("agent")
vault = TrustVault(service, registry, LedgerStore(path="data/ledger.db"), resolvers=[
    PatternResolver(strict=True),      # numbers, codes, dates, cards, SSNs, e-mails, passwords
    FieldNameResolver(),               # JSON, XML and CSV fields such as ssn or vendor_name
    KnownValuesResolver({"PERSON": customer_names, "ORG": vendor_names}),
])

def ask(session, messages, reader):
    """The only place that talks to the provider."""
    hidden = session.tokenize(messages)                    # raises instead of sending if it fails
    answer = call_provider(system=MODEL_NOTE, messages=hidden)
    return session.restore(answer, reader)                 # reader: the person who sees the answer
```

`reader` is a `human` identity your server holds for the signed-in user, so that the answer on
their screen is readable. Viewing is not approving: see step 3 for actions.

Things that are easy to get wrong:

- **Names need a list.** Rules can spot an SSN, but not that "Halden" is a customer. Load
  `KnownValuesResolver` from the customer, employee and vendor tables: names, contact persons,
  and the short forms people use ("Halden" for "Halden Marine Supply"). First and last names of
  a listed `PERSON` are also hidden when used alone. If there is no list,
  `LocalModelResolver("qwen2.5:7b")` asks a model on the same computer through Ollama. In
  our test it found 140 of 140 people and 55 of 59 companies. It takes seconds per text, so use
  it for free text and not for every table cell.
  Without either, tell the user that names in free text will get through.
- **Keep strict mode on.** It also hides order numbers and dates that turn out to be harmless.
  That is fine, because they come back in the answer. Prices with a currency sign stay visible,
  a bare `12500` does not, so write amounts as `$12,500.00` if the model needs to see them. Turn
  strict mode off only if the model must calculate with other numbers, and say what that exposes.
- **One session per conversation.** The same value keeps the same code within a session, so
  the model can follow along. Keep the `vault.session(agent)` object for as long as the
  conversation lasts and store history in its hidden form. Codes live only in memory: after a
  restart, or from another session, they cannot be turned back.
- **Search changes when names are hidden.** Embeddings of `[PERSON_7F3A9C]` no longer match a
  customer by name. Find the customer's own records in your database first, then use embeddings
  for the topic.
- **Send `MODEL_NOTE`** as part of the system prompt, or models start inventing values.
- **Fail closed.** If hiding fails, do not fall back to sending the original text.
- **Tables:** `session.tokenize_csv(text)` hides whole columns by their header, and
  `tokenize_xml` does the same for XML. Pass dicts and lists to `tokenize` directly instead of
  turning them into text first, because the field names help.
- **Streaming:** `session.restore_stream(reader).stream(chunks)` puts back codes that are split
  across chunks.
- **Do not log** the original prompt or the restored answer.

### 3. Limit what the agent can do

Skip this only if the app just answers questions and has no tools. Otherwise read
[references/agents.md](references/agents.md). It covers tool calls with codes in them, human
approval, policies and quarantine.

### 4. Prove it with a leak test

Run the real app against the bundled fake model. It records everything the app sends and
fails if a planted value gets out:

```bash
python scripts/leak_test.py --plant "219-09-9999" --plant "4111 1111 1111 1111" \
    --plant "Halden Marine" -- python app.py
```

It sets `OPENAI_BASE_URL` and `ANTHROPIC_BASE_URL` for the command it starts. If the app fixes
its provider address in code, make that configurable first. Plant values in every place from
step 1, such as a database row, a document and a tool result, not only in the user's message.
Use invented values, never real ones. If the app cannot be run, say that this was not tested.

The fake model repeats the last message back. To make an agent call a tool, let the task text be
the tool call itself, such as `{"tool": "get_vendor", "arguments": {"name": "Halden Marine"}}`.

Then add a test to the project so the next change cannot reopen the hole.

### 5. Tell the user what is and is not covered

Give the list from step 1, the leak test result and what remains. If the old version sent real
data to a provider, say so plainly: someone may have to report it, and this change cannot undo it.
Keep claims to what is true:

- Identities made with `TrustAgent.create` are new at every start. Use `TrustAgent.open(path,
  passphrase, org)` to keep one, with the passphrase from a secret manager. With `create`, the
  signed record of an earlier run can be checked later only if you saved
  `service.export_did_document()` with the ledger.
- Detection is good, not perfect. The measured results and the misses are in
  `trusthub-sdk/benchmarks/results/` in the Trust Hub repository.
- It helps with HIPAA, PCI DSS or GDPR work, but does not make an app compliant.
- The cryptography uses OpenSSL's ML-DSA. It is not a FIPS 140-3 validated module.
