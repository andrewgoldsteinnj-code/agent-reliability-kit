# Runbook: tool_loop

Detect: tokens_per_task

## Symptom
Token use and task time spike. The model keeps calling search.

## Triage
Pull traces for the longest tasks. Look for repeated tool calls with the same arguments.

## Mitigate
Cap tool calls per task and hand off when the cap is hit.

## Prevent
Loop guard on every agent. Alert on tokens per task.

## Tested by
Scenario `tool_loop` in `reliability/sim.py`. Numbers in `results/results.json`.
