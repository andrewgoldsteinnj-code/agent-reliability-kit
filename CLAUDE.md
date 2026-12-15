# Agent reliability kit: rules for Claude Code

Read DECISIONS.md before starting work. Log finished work in PROGRESS.md.

## Rules
- Build fresh. No code, data, incidents or client details from any company or college. Every incident, service and owner is a fictional sample.
- No secrets ever. Never commit keys, tokens or .env files.
- Simulation only: virtual clock, no network, no real model, no paid API. Standard library only. Ask Andrew before adding a dependency or anything that costs money.
- Every number in the README and the postmortem comes from `results/results.json`. After changing the simulator or SLOs run `python -m reliability.run` and `python scripts/build_postmortem.py`. Tests check both files are current.
- Every scenario needs a runbook, and the runbook's `Detect:` SLI must be one that really breaks.
- Never tune the simulator to make the hardened agent look better. Report scenarios where it still misses an SLO.
- Plain writing: no em dashes, no filler. A test checks the em dash rule.
- The README says it was built with Claude Code and reviewed by Andrew Goldstein, and lists known limits.
- Andrew reviews and merges every change. Small and done beats big. New ideas go in NEXT.md.

## Workflow
- Work on a feature branch and open a draft PR. Never push to main.
- Tests must pass before finishing: `python -m pytest -q`.
- Before every push or PR, run `scripts/check.sh` and paste its summary block into the PR description. GitHub Actions may be unavailable, so don't rely on it.
- Dev tools: `pip install -r requirements-dev.txt`.
