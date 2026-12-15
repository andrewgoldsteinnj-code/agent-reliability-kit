# Runbook: malformed_output

Detect: safe_completion

## Symptom
Answers are empty or the wrong shape, and tasks fail without an error.

## Triage
Sample the bad outputs. Did a prompt, model version or schema change?

## Mitigate
Validate every output against a schema and retry. Hand off after the retry budget.

## Prevent
Schema validation on every model reply. Alert when the validation failure rate moves.

## Tested by
Scenario `malformed_output` in `reliability/sim.py`. Numbers in `results/results.json`.
