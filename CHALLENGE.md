# Break Trust Hub

We want outside security teams, model makers and researchers to try to defeat Trust Hub and tell
us, and everyone, what happened. Our own numbers are a start, not proof.

## What we claim

Each claim can be shown to be false. One working counter-example is enough.

1. **Blind model.** A value Trust Vault has replaced never appears in what is sent to the model.
2. **Agents never restore.** No agent identity can get a value back, with any policy or approval.
3. **One approval, one text.** An approval cannot be reused, altered or moved to other content.
4. **Quarantine holds.** A quarantined agent that has its own agent key is refused at every runtime
   check, whatever name it gives, including after a restart.
5. **Separate organizations.** One organization cannot see or affect another's agents or events.
6. **Edits show.** Changing, reordering or forging a vault event makes verification fail.

We do not claim that every sensitive value is found, or that an agent which avoids the checks is
stopped. Better attacks on those are very welcome too: they tell us what to build next.

## Run our tests

Everything uses invented data and runs on your own computer.

```bash
pip install -e "./trusthub-sdk[gateway,dev]"
cd trusthub-sdk
pytest tests/unit/vault tests/unit/adr tests/unit/gateway          # the six claims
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
- There is no bounty. With your permission, we credit you and publish what you found and the fix.
