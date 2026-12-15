# Runbook: model_outage

Detect: safe_completion

## Symptom
Every model call fails for a stretch.

## Triage
Confirm with the provider status page. Check whether the breaker is open.

## Mitigate
Let the circuit breaker open so tasks hand off fast and stop burning time and tokens. Close the breaker after the provider recovers.

## Prevent
Circuit breaker with a cooldown, and a second provider if the cost is worth it.

## Tested by
Scenario `model_outage` in `reliability/sim.py`. Numbers in `results/results.json`.
