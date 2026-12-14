# Contributing

Want something hard? Pick one of the [open problems](OPEN-PROBLEMS.md). Each has a test and a score to beat.

Good first contributions, most useful first:

1. **A document Trust Vault gets wrong**, with invented values: something it misses, or ordinary
   text it hides. Add it to the tests, then improve a pattern if you can.
2. **An attack** that breaks one of the claims in [CHALLENGE.md](CHALLENGE.md).
3. **Patterns for your country or field**: national IDs, tax numbers, health identifiers.
4. **A provider format for the leak test** in `skills/trust-hub/scripts/leak_test.py`.
5. **A resolver**, such as a local language model that finds names. `SensitivityResolver` in
   `trusthub-sdk/src/trusthub/vault/resolvers.py` is the interface.

## What you get

Your name on our [contributors page](CONTRIBUTORS.md), next to what you improved. A fix for an open
issue, a bug fix with a test, or a better score also earns one free year of the hosted Pro plan.
[See the rules](CONTRIBUTORS.md#what-you-get).
Two hard problems also carry [cash prizes](PRIZES.md).
Issues that show points also earn a [share of our hosted and support revenue](CONTRIBUTOR-SHARE.md).
Wait until we confirm an issue for you before you start.

## Set up

```bash
python -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e "./trusthub-sdk[gateway,dev]"
cd trusthub-sdk && pytest tests --ignore=tests/e2e
```

## Before you open a pull request

- Add a test that fails without your change.
- Use invented data only, never a real person's.
- Say what your change does not cover. We would rather publish a limit than hide one.

By contributing you agree that your work, in any folder, is licensed under Apache 2.0.
