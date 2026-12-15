# Runbook: model_errors

Detect: safe_completion

## Symptom
Tasks end in errors. The model returns 429 or 503.

## Triage
Check the provider status and your rate limit usage. Are errors steady or in bursts?

## Mitigate
Retry with backoff and jitter. If errors continue, hand off to a person. Lower request rate if you are rate limited.

## Prevent
Retries with jitter, a circuit breaker, and a fallback path. Keep headroom under rate limits.

## Tested by
Scenario `model_errors` in `reliability/sim.py`. Numbers in `results/results.json`.
