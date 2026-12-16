# Contributing to sweepsar

Thanks for helping. sweepsar is a small, dependency-free planner, and contributions of all sizes
are welcome: bug reports, docs, tests, features.

## Ground rules

- **Safety first.** sweepsar only plans. Changes must never add code that connects to, arms,
  configures or controls a vehicle.
- Keep the runtime **dependency-free** (standard library only).
- Open an issue before starting anything large, so we can agree on the approach.
- Be kind. See the [Code of Conduct](CODE_OF_CONDUCT.md).

## Finding something to work on

- [Good first issues](https://github.com/Arisudan/sweepsar/labels/good%20first%20issue): small, well-scoped, with pointers to the files involved.
- [Help wanted](https://github.com/Arisudan/sweepsar/labels/help%20wanted): larger pieces where we would love a hand.
- [Discussions](https://github.com/Arisudan/sweepsar/discussions): questions, ideas, and sharing how you use SweepSAR.

Comment on an issue before starting so two people do not do the same work.

## Development setup

```bash
git clone https://github.com/Arisudan/sweepsar.git
cd sweepsar
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
ruff check . && xvfb-run -a pytest -q   # xvfb is only needed for the desktop-app tests
```

Python 3.9 or newer is supported, so avoid syntax newer than 3.9 at runtime.

## Making a change

1. Branch from `main`: `git checkout -b feat/short-description`.
2. Add or update tests. Every behaviour change needs a test.
3. Run `ruff check .` and `pytest -q`. CI runs the same checks.
4. Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`,
   `test:`, `chore:`, `refactor:`.
5. Open a pull request and fill in the template. Keep it small and focused.

## Using AI tools

AI-assisted contributions are fine if you have read, run and understand every line, and you say
so in the pull request. You are responsible for what you submit.

## Reporting bugs

Use the bug-report issue form. Please include the command you ran, your input file (or a small
sample), and the output. For security problems, follow [SECURITY.md](SECURITY.md) instead.
