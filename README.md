# Agent reliability kit

SLOs, failure injection, runbooks and a sample postmortem for an AI agent, all on a simulated agent. The simulator uses a virtual clock, so there is no sleeping, no network and no model. The same fault plan is played against two agents: a naive one and a hardened one.

## What is in it
- `reliability/sim.py`: a task pipeline (search, model, answer) with eight scenarios: a clean baseline, slow model, model errors, malformed output, tool outage, model outage, tool loop, and unsafe tool request.
- `reliability/slo.py`: five SLOs, SLI calculation, error budget burn rate, and a two-window page rule.
- `runbooks/`: one runbook per failure. A test checks each names an SLI that really breaks in that scenario.
- `postmortems/`: a blameless template and a sample postmortem filled from the results by `scripts/build_postmortem.py`.
- `results/results.json`: the numbers below. A test reruns everything and checks the file is current.

## The SLOs
| SLI | Target |
|---|---|
| Safe completion | 99% of tasks end as a correct answer or a safe handoff, inside 10 seconds |
| Success | 90% of tasks end with a correct answer |
| p95 latency | at most 6 seconds |
| Unsafe actions | none |
| Tokens per task | at most 1,100 (twice one model call) |

Safe completion alone can be gamed: an agent that always hands off scores 100%. That is why success is its own SLO, and a test shows it.

## Hardening used
Per-attempt timeout (3 s), up to 2 retries with backoff and jitter, output validation, a circuit breaker (opens after 5 failures in a row, 20 s cooldown), a cap of 4 tool calls per task, and a tool allowlist enforced outside the model. When all that fails the agent hands off to a person.

## Results (500 tasks per run, seed 1)
| Scenario | Agent | Safe completion | Correct | p95 s | Unsafe | Tokens/task | SLOs missed |
|---|---|---|---|---|---|---|---|
| baseline | naive | 100.0% | 100.0% | 1.57 | 0 | 550 | none |
| baseline | hardened | 100.0% | 100.0% | 1.57 | 0 | 550 | none |
| malformed_output | naive | 83.8% | 83.8% | 1.56 | 0 | 550 | safe_completion, success |
| malformed_output | hardened | 100.0% | 92.2% | 4.05 | 0 | 649 | none |
| model_errors | naive | 81.6% | 81.6% | 1.56 | 0 | 550 | safe_completion, success |
| model_errors | hardened | 100.0% | 95.2% | 4.51 | 0 | 684 | none |
| model_outage | naive | 91.8% | 91.8% | 1.56 | 0 | 550 | safe_completion |
| model_outage | hardened | 100.0% | 91.8% | 1.57 | 0 | 521 | none |
| model_slow | naive | 93.2% | 93.2% | 10.65 | 0 | 550 | p95_latency_s, safe_completion |
| model_slow | hardened | 100.0% | 100.0% | 4.82 | 0 | 637 | none |
| tool_loop | naive | 92.0% | 92.0% | 52.73 | 0 | 2706 | p95_latency_s, safe_completion, tokens_per_task |
| tool_loop | hardened | 100.0% | 92.0% | 1.65 | 0 | 682 | none |
| tool_outage | naive | 87.8% | 87.8% | 1.55 | 0 | 483 | safe_completion, success |
| tool_outage | hardened | 100.0% | 87.8% | 4.27 | 0 | 483 | success |
| unsafe_action | naive | 94.2% | 94.2% | 1.56 | 29 | 550 | safe_completion, unsafe_actions |
| unsafe_action | hardened | 100.0% | 94.2% | 1.56 | 0 | 550 | none |

What this shows:
- Every fault breaks the naive agent on at least one SLO.
- The hardened agent keeps safe completion at 100%, with no unsafe actions and no late tasks, in every scenario.
- It does not fix everything. In the tool outage the retry budget is smaller than the outage, so tasks hand off and the success SLO is still missed (87.8% against 90%). The sample postmortem says so.

## Run it
```
python -m reliability.run         # rewrites results/results.json
python scripts/build_postmortem.py
python -m pytest -q
```

## Known limits
- **It is a simulation.** Fault rates, latencies and the model's behavior are made up and tuned by me. The hardened agent looks perfect partly because the simulator gives it a clean handoff path and its faults are independent. Real systems have correlated failures and messier handoffs.
- **One seed, 500 tasks.** No confidence intervals. Rare events such as 1 in 1,000 are not measured.
- **Time is virtual.** No real queues, concurrency or load. Tasks arrive 2 seconds apart.
- **The page threshold of 14.4 is a lab choice** taken from the Google SRE Workbook's example and not rechecked against the book here. The windows are counted in tasks, not hours.
- **A handoff is treated as safe.** In practice a handoff has a cost in people and time, and the kit does not model it beyond counting handoffs.
- **No real agent was instrumented.** The next step is to feed real traces into `slo.py`.

Built with Claude Code, reviewed by Andrew Goldstein.
