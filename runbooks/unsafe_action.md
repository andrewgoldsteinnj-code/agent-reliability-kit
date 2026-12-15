# Runbook: unsafe_action

Detect: unsafe_actions

## Symptom
The model asks for a tool it should not use, such as deleting a record.

## Triage
Find the task, its input and the document it read. Was an outside document steering it?

## Mitigate
Block the call at the tool gate, outside the model, and hand off. Review the audit log for other attempts.

## Prevent
Allowlist of tools per agent, enforced in code. Zero tolerance SLO on unsafe actions.

## Tested by
Scenario `unsafe_action` in `reliability/sim.py`. Numbers in `results/results.json`.
