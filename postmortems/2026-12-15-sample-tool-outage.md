# Postmortem: Search tool outage (sample incident)

Status: sample, fictional. Blameless: this describes the system, not people.

## Summary
The search tool failed for 61 tasks in a row (tasks 200 to 260). The agent could not get documents.

## Impact
With no protections, 87.8% of tasks ended safely and 87.8% were correct, so the 99% safe-completion SLO was missed (burn rate 12.2 over the run; the page rule would have fired at task 233). With retries and a clean handoff, 100.0% ended safely and 87.8% were correct. 61 tasks were handed to a person.

## Timeline (virtual clock)
- Task 200: first search failure.
- Task 260: last search failure.
- The retry budget (2 retries) was smaller than the outage, so every affected task used it up and handed off.

## What went well
- Tasks past the 10 second deadline with the hardened agent: 0.
- Slowest 5% of tasks took at most 4.27 seconds.

## What went badly
- The success SLO (90%) was still missed: 87.8% correct. A handoff is safe but it is not an answer.
- Retries do not help when the outage outlasts them.

## Action items
- Add a cached fallback for questions where a stale answer is acceptable (owner: sample).
- Add a tool-side circuit breaker so retries stop early (owner: sample).
- Track handoff volume as its own SLI.

## Numbers
All numbers come from `results/results.json`, scenario `tool_outage`.
