# Cash prizes

Two open problems carry a prize, $1,500 in total. The first solution to reach a target wins that
prize. Open until 30 June 2027.

| Prize | Problem | Today | Target |
|---|---|---|---|
| **$750** | [A name detector that text cannot fool](https://github.com/smaan712gb/Trust-Hub/issues/10) | 164 values stay hidden under attack, 229 without | Under every attack, at least 95% of the values hidden without one |
| **$750** | [Find names without a list, fast](https://github.com/smaan712gb/Trust-Hub/issues/9) | 195 of 199 names, about 6 seconds per document | At least 95% of people and company names, in under 0.1 seconds per document on average, on an ordinary computer without a graphics card |

A solution must also:

- hide no more ordinary text than `qwen2.5:7b` does today on the same documents, and
- run on the user's own computer, sending nothing out.

For the first prize, it must also find at least as much without an attack as `qwen2.5:7b` does.

## How we judge

1. Open a pull request with your solution, the output of our test script, and what it does not solve.
2. We run it on tests you have not seen: new invented documents and new attacks of the same
   kind. This stops a solution from being tuned to the public tests.
3. We post the scores on your pull request, whatever they are. After a prize is won, we publish the
   tests we used.

If a solution reaches the target, we turn it down only if it breaks other tests, is unsafe, or uses
code or a model whose license does not allow commercial use. We say which, and you can fix it.

If two solutions reach the target, the one posted first in its working form wins.

## Rules

- The prize is offered and paid by IGNITE9 LLC, in US dollars, within 30 days after we merge the
  work and have the payment and tax details the law requires. Never post those details on GitHub.
- You must be 18 or older. We cannot pay where the law or sanctions forbid it. Taxes are yours.
- It must be your own work, or work you may share under Apache 2.0. AI tools are fine if you have
  checked the result and can explain it.
- A team shares one prize. One solution can win one prize.
- People employed or paid by IGNITE9 cannot win. Money from the [contributor share](CONTRIBUTOR-SHARE.md)
  does not count.
- We can change or end this offer for work not yet submitted. A pull request already open keeps the
  rules it was opened under.

There is no cash for bug or security reports. Those earn credit and
[a free year of the Pro plan](CONTRIBUTORS.md#what-you-get), and so does any merged step forward on
these problems.
