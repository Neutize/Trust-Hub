# Agents that act

The model sees codes, so its tool calls contain codes too: `{"pay_to": "[ACCOUNT_91B2C4]"}`.
Something has to swap the real value in. That must be your code after a person agreed, never
the agent.

## Contents
1. Sort the tools
2. Read tools
3. Actions that need approval
4. Policies
5. Threat detection and quarantine

## 1. Sort the tools

| Kind | Example | What to do |
|---|---|---|
| Reads | look up an order | allow by policy, hide values in the result |
| Changes that can be undone | draft an e-mail | allow by policy, record it |
| Cannot be undone, or leaves the building | pay, delete, send, deploy | a person approves each one |

Also check the credentials behind each tool. An agent whose database login can drop tables can
drop tables, whatever the prompt says. Give it read-only or test-only access where possible.

## 2. Read tools

Hide the result before the model sees it, in the same session as the conversation:

```python
result = session.tokenize(lookup_order(order_id))
```

The agent often has to search by something it cannot see: `{"name": "[ORG_4D20AA]"}`. Let your
service run the tool for it. The real value goes in, and the result comes back hidden:

```python
result = session.look_up(service, "lookup_order", lookup_order, {"order_id": "[CUSTOMERID_5E1F08]"})
```

No person approves each lookup, so the vault's policy must allow it for that one tool:

```python
from trusthub.policy.models import PolicyRule
from trusthub.vault import default_vault_policy

vault_policy = default_vault_policy()
vault_policy.rules.append(PolicyRule(name="orders", subject="entity:agent",
                                     action="vault:lookup", resource="tool:lookup_order"))
vault = TrustVault(service, registry, ledger, policy=vault_policy, resolvers=resolvers)
```

Allow this only for tools that change nothing and send nothing outside. If a tool raises an error,
hide the error text too before the model sees it.

## 3. Actions that need approval

Choose the simplest design that fits:

- **Best: the agent cannot act at all.** It only saves a proposal, such as "pay Halden Marine
  1,200". A separate program, run by a person, shows the proposal with the real details, asks,
  and does it. The agent's process has no pay or delete function and no credentials for them.
  Take the account number from your own records, not from the proposal.
- **Otherwise: a signed approval**, when the agent's service must carry out the action itself:

```python
call = {"tool": "pay", "arguments": {"to": "[ACCOUNT_91B2C4]", "amount": "1200"}}  # from the model

shown = session.restore(call, alice)        # alice, a person, sees the real values and decides
approval = session.approve(call, alice)     # only after she clicked "approve"
real = session.restore(call, service, [approval])
pay(**real["arguments"])
```

- This works only while the session is open, in the same program. To approve tomorrow, or from
  another program, use the proposal design above.
- The approval covers exactly this content, in this session, once, for 15 minutes. If the call
  changes after approval, the restore is refused. That is the point, so do not work around it
  by approving automatically.
- If the app already asks a Trust Hub gateway for a check before each action, a rule with the effect
  `ask` is the third choice: the check answers `needs_approval`, a person decides in the console,
  and the same check with that `approval_id` then says yes once.
- `TrustVault(..., approvals_required=2)` asks for two different people. Use it for payments and
  production changes.
- `approve` needs the person's own identity. Create a `human` identity for each signed-in user
  on the server, and never let the agent's process hold one.
- An agent that calls `restore` gets `VaultAccessDeniedError`.

## 4. Policies

Look tools up in a fixed list, never by a name the model wrote (`getattr(tools, name)` lets it
call anything in the module). Deny by default, then list what each kind of identity may do:

```yaml
version: "1.0"
default_effect: deny
rules:
  - {name: agents-read-orders, subject: "entity:agent", action: "tool_call", resource: "tool:lookup_order"}
  - {name: people-pay, subject: "entity:human", action: "tool_call", resource: "tool:pay"}
```

```python
from trusthub import PolicyEngine, load_policy_file
policy = PolicyEngine(load_policy_file("policy.yaml"), resolver=registry)
policy.evaluate_or_raise(agent.did, "tool_call", f"tool:{name}")   # before every tool runs
```

Check in the code that runs the tool, not in the prompt. A prompt is a request, not a control.

To keep some values from people too, pass a policy to the vault with a rule that denies
`vault:detokenize` on `vault:SSN`. See `trusthub-sdk/examples/vault_policy.yaml`.

For two or three tools, a fixed list in code does the same job. Policies pay off when there are
several agents, roles or people who edit the rules.

## 5. Threat detection and quarantine

Useful for agents that run for days under one identity, usually through the hosted or
self-hosted gateway. Skip it for a command-line tool: its identity is new at every start, so there
is no history to learn from and nothing to keep quarantined.

```python
from trusthub.adr import BehaviorMonitor, IncidentResponder
from trusthub.adr.models import BehaviorEvent
from trusthub.constants import BehaviorEventType

responder = IncidentResponder(BehaviorMonitor("adr.db"))
vault = TrustVault(service, registry, ledger, responder=responder)

def report(name, refused=False):
    """Call this after every tool call and every refusal."""
    responder.observe(BehaviorEvent(
        identity_did=agent.did, entity_type="agent", resource=f"tool:{name}",
        event_type=BehaviorEventType.TOOL_INVOCATION,
        details={"refused_by": "policy"} if refused else {},
    ))
```

`observe` raises `AgentQuarantinedError` once an agent is quarantined, and the vault refuses
it too. Stop the run when that happens.

What to expect, so you can tell the user honestly: five refusals within the time window raise
an alert for a person, not a quarantine. Attempts to restore hidden values count as attempted
data theft and do lead to quarantine. Unusual behavior is only noticed after some days of
normal use have been recorded.

`responder.monitor.quarantine(did, reason)` is the stop button. Give the operations team a way to press
it, and a way for a person to lift it with `unquarantine`.
