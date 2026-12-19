# Contributing to FlowSmart

A useful issue begins with a counterexample. Include the method, seed, network, sensor state, source digest and the expected and observed result. A small failing test is especially helpful. Never upload identifying video, audio, permission letters or private contact details.

## Reproduce before changing a rule

1. Start with the original ZIP or a clean checkout. Run `python scripts/check_release.py` on that copy.
2. Save your Python version, OS and exact command. Run `python -m unittest discover -s tests -v`.
3. Run `python -m flowsmart smoke --workers 1`. For an independent challenge, run `python -m flowsmart standard --fresh` and `python -m flowsmart verify --fresh`.
4. With the pinned simulator installed, run `python scripts/legacy.py quick` and examine the three paired identity hashes. Review one complete Vijay trip ledger against the approach schedule.
5. Report discrepancies and negative results. State clearly which stages you ran. Attach your own signed review only with consent. No human reviewer has signed this release.

## Research changes

Use a separate branch. Keep the supplied archive and completed results immutable. For a changed simulator, add a versioned protocol and results directory, a genuinely new seed range, a test and a note explaining the trade-off. Existing test outcomes are now known. Reusing them for development cannot yield a new blind evaluation. Keep hardware integration outside this simulation repository.

See [review gates](docs/validation.md) and [how to reproduce](docs/reproduce.md).
