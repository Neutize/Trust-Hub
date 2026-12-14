# Defense loop (experimental)

Plain Python, no AI model needed. It runs beside your agents and does five things, again and again:

1. **Watch.** It learns what each agent usually does.
2. **Stop.** When an agent leaves its usual work, it calls the switches you gave it: block its
   checks, turn off its key, end its process.
3. **Check** that the agent really cannot act any more, and say so loudly if it still can.
4. **Ask a person.** Only a person can decide that it was a false alarm.
5. **Improve.** Its own attacker changes known attacks until some get through, then changes those
   again, three steps deep by default. New rules are kept only if they do better on an exam they
   were not made for, and no kind of attack gets through more often there.

```python
from trusthub.defense import DefenseLoop

loop = DefenseLoop(
    stop=[block_agent, turn_off_key],       # your functions, called with the agent's ID
    stopped=lambda agent: not can_act(agent),
    warn=page_someone,
)
incident = loop.see("did:trusthub:acme:a1", "/finance/report-7")   # for every action

loop.judge("did:trusthub:acme:a1", person="sam", was_attack=True)
loop.improve()                              # for example every night
```

Watch it practice with `python -m trusthub.defense`.

## Ready for newer AI models

`improve(ideas=...)` lets any model, from any maker, suggest attacks and rules. Code checks every
suggestion and tests it like the others. Swap the model when a better one appears. The model never
stops or releases an agent, and cannot switch a signal off. We tested this with fixed and hostile
answers, not yet with a real model.

## In the hosted service

Threat detection in the gateway and the console uses the watching part, through
[`SlowMisuse`](../adr/slow.py). It starts by warning a person once a day for each agent. In the
console you can let it stop agents, or turn it off. What it learned survives a restart there. The
gateway does not run the self-improving part.

## What it cannot do

- It notices misuse after it starts, so some actions get through first. Rules that refuse an action
  come first. This is the second line.
- It misses slow misuse of things the agent uses every day.
- It learns during an agent's first three days and raises no alarms then.
- `DefenseLoop` keeps what it learned in memory and loses it on restart.
- It sees only what you report to it, and acts only on your own agents. It never attacks back.
- All results come from [simulated agents](../../../benchmarks/defense_loop.py), not real ones.
- No one can promise that a future attacker or AI model will not get past it. What an agent cannot
  reach does not depend on how clever it is, so take away the access it does not need.
