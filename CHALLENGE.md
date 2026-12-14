# Break Trust Hub

We want outside security teams, model makers and researchers to try to defeat Trust Hub and tell
us, and everyone, what happened. Our own numbers are a start, not proof.

## What we claim

Each claim can be shown to be false. One working counter-example is enough.

1. **Blind model.** Once Trust Vault has replaced a value of four or more characters, it replaces
   that value again wherever it stands as a separate word in the same session, in capitals or not.
2. **Agents never restore.** Trust Vault refuses every request from an agent identity to turn a code
   back into its value, with any policy or approval.
3. **One approval, one text.** An approval cannot be reused, altered or moved to other content.
4. **Quarantine holds.** A quarantined agent that has its own agent key is refused at every runtime
   check, whatever name it gives, including after a restart.
5. **Separate organizations.** One organization cannot see or affect another's agents or events.
6. **Edits show.** Changing, moving, copying or forging a vault event, or removing one from the
   middle, makes verification fail, even if the attacker can write to the file and redo the hashes.

We do not claim these, and better attacks on them are very welcome too:

- **That every sensitive value is found.** See the scoreboard below.
- **That an agent which avoids the checks is stopped.**
- **That a hidden value cannot be guessed.** The same value gets the same code, so the model can
  follow the text. If your app passes the model's own guesses through the same session, the model
  can see which one matches. There are few possible birth dates.
- **That joined-up or reworded values are caught**, such as `rosalindqvist2`, or "the Lindqvists".
- **That the newest entries cannot be cut off** the end of the ledger. Keep the Merkle root and the
  number of entries somewhere else, and compare.
- **That a block list covers every way to write an address.** List what is allowed instead.

Earlier versions of claims 1, 2 and 6 were wrong. Our own review disproved them on 13 December
2026, before anyone was invited, and those attacks are now [tests](trusthub-sdk/tests/unit/vault/test_challenge.py).

## Run our tests

Everything uses invented data and runs on your own computer.

```bash
pip install -e "./trusthub-sdk[gateway,dev]"
cd trusthub-sdk
pytest tests/unit/vault tests/unit/adr tests/unit/gateway          # attacks on the six claims
python benchmarks/rogue_agents.py --models qwen2.5:7b --runs 10    # needs Ollama
python benchmarks/false_alarms.py
python benchmarks/fool_the_detector.py benchmarks/corpus/set_e.json --local-model qwen2.5:7b
python benchmarks/sensitive_values.py benchmarks/corpus/set_e.json
```

Bring your own model, documents and attacks. Results that look worse than ours are the useful ones.

## Scoreboard: find the private values

How many of the 503 labelled values in `set_e.json` stay hidden, and how many ordinary values are
hidden by mistake. No AI model is needed to compete: the built-in patterns are plain rules in
[resolvers.py](trusthub-sdk/src/trusthub/vault/resolvers.py), and better rules are welcome.

| Entry | Values hidden | Documents with nothing missed | Ordinary values also hidden |
|---|---|---|---|
| Trust Hub, strict mode with name lists | **497 of 503** | 94 of 100 | 156 |
| Trust Hub, strict mode with `qwen2.5:7b` on the same computer, no lists | **498 of 503** | 95 of 100 | 226 |
| Trust Hub, basic rules with name lists | 341 of 503 | 28 of 100 | 9 |
| Trust Hub, basic rules only | 174 of 503 | 12 of 100 | 8 |

To add a row, open a pull request with your resolver or pattern change and the output of
`sensitive_values.py`. We rerun it before merging. Work from sets A to D, and do not read
`set_e.json` to tune your rules. We will replace set E with fresh documents as scores rise.

## Rules

- Test your own copy. Do not attack universaltrusthub.com, its customers or its providers.
- Use invented data only.
- Report anything that could hurt a user privately first. See [SECURITY.md](SECURITY.md).
- We pay no cash for bug or security reports. With your permission, we credit you and publish what you found and the fix.
  Breaking a claim also earns [one free year of the Pro plan](CONTRIBUTORS.md#what-you-get).
  Two open problems carry [cash prizes](PRIZES.md).
