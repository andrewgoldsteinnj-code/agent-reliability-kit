# Decisions

## D1: simulate, do not instrument (Dec 15)
A real agent needs a model, money and traffic. A simulator on a virtual clock is free, repeatable and lets the same faults hit two agents. The cost is realism, listed in the README.

## D2: same fault plan for both agents (Dec 15)
Faults are drawn once per task from a seed. The naive and hardened agents see identical trouble, so differences come from the agent.

## D3: handoff is safe but not a success (Dec 15)
Safe completion counts handoffs. Success does not. Both SLOs exist because safe completion alone can be gamed by always handing off.

## D4: unsafe actions have zero tolerance (Dec 15)
Error budgets suit slow, noisy failures. A forbidden action is not budgeted. The control is an allowlist in code, outside the model.

## D5: page rule needs two windows and enough data (Dec 15)
Both a short and a long window must burn at 14.4 or more, and the short window must be full. An early version paged on task 1 because a one-task window with one failure looked like a 100x burn.

## D6: report the scenario the hardened agent still fails (Dec 15)
The tool outage outlasts the retry budget. The success SLO is missed. This stays in the results and in the sample postmortem.

## D7: breaker needed its own scenario (Dec 15)
No first scenario ever opened the circuit breaker, so it was untested. Added a model outage window and a test that the breaker opens and closes.
