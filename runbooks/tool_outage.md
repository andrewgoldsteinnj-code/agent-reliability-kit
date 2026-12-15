# Runbook: tool_outage

Detect: safe_completion

## Symptom
The search tool fails. Tasks cannot get documents.

## Triage
Check the tool service and its dependencies. Count tasks hit and for how long.

## Mitigate
Retry briefly, then hand off cleanly. Do not let the model answer without documents. Success will dip until the tool is back, and that is expected.

## Prevent
Retry budget sized to normal blips, a status page for the tool, and a cached fallback if answers may be stale.

## Tested by
Scenario `tool_outage` in `reliability/sim.py`. Numbers in `results/results.json`.
