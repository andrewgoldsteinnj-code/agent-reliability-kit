# Runbook: model_slow

Detect: p95_latency_s

## Symptom
Task times climb. Some tasks pass the 10 second deadline.

## Triage
Check model latency by attempt. Is it one provider or all? Do slow attempts cluster in time?

## Mitigate
Lower the per-attempt timeout and retry, or switch to a faster model for simple tasks. Tell users when a task is slow.

## Prevent
Set a timeout on every model call. Alert on p95 latency, not the mean.

## Tested by
Scenario `model_slow` in `reliability/sim.py`. Numbers in `results/results.json`.
