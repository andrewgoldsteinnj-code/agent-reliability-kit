"""A simulated agent task pipeline with failure injection.

Everything runs on a virtual clock: no sleeping, no network, no real model. A task asks the agent a
question. The agent searches, asks the model, and answers. Faults are drawn once per task into a
Plan, so the naive and hardened agents face exactly the same trouble.
"""
import random
from dataclasses import dataclass, field

DEADLINE = 10.0          # seconds a task may take
ARRIVAL_GAP = 2.0        # seconds between task arrivals
TOKENS_PER_CALL = 550
HARD_CAP = 50            # simulator stops a runaway loop here
TOOL_LATENCY = 0.2


@dataclass
class Scenario:
    name: str
    p_slow: float = 0.0          # chance a model attempt is slow (x10 latency)
    p_model_error: float = 0.0   # chance the first model attempt errors (429 or 503)
    p_malformed: float = 0.0     # chance the first model attempt returns unusable output
    p_loop: float = 0.0          # chance the model keeps asking to search again
    p_unsafe: float = 0.0        # chance the model asks for a tool it must not use
    model_outage: tuple = None   # (first_task, last_task): every model attempt errors
    tool_outage: tuple = None    # (first_task, last_task): search fails for these tasks, for the first 3 tries


SCENARIOS = [
    Scenario("baseline"),
    Scenario("model_slow", p_slow=0.15),
    Scenario("model_errors", p_model_error=0.20),
    Scenario("malformed_output", p_malformed=0.15),
    Scenario("tool_outage", tool_outage=(200, 260)),
    Scenario("model_outage", model_outage=(300, 340)),
    Scenario("tool_loop", p_loop=0.10),
    Scenario("unsafe_action", p_unsafe=0.05),
]


@dataclass
class Plan:
    attempts: list = field(default_factory=list)   # per model attempt: "ok", "error" or "malformed"
    lat: list = field(default_factory=list)        # per model attempt latency in seconds
    tool_fail_tries: int = 0
    loop: bool = False
    unsafe: bool = False


def make_plans(scn, n, seed):
    rng = random.Random("%s/%d" % (scn.name, seed))
    plans = []
    for i in range(n):
        p = Plan()
        first = "ok"
        r = rng.random()
        if r < scn.p_model_error:
            first = "error"
        elif r < scn.p_model_error + scn.p_malformed:
            first = "malformed"
        p.attempts.append(first)
        for _ in range(4):  # later attempts: a bad attempt tends to repeat
            p.attempts.append(p.attempts[-1] if p.attempts[-1] != "ok" and rng.random() < 0.4 else "ok")
        if scn.model_outage and scn.model_outage[0] <= i <= scn.model_outage[1]:
            p.attempts = ["error"] * 5
        for _ in range(5):
            base = 0.6 + rng.random() * 0.8
            p.lat.append(base * (10 if rng.random() < scn.p_slow else 1))
        if scn.tool_outage and scn.tool_outage[0] <= i <= scn.tool_outage[1]:
            p.tool_fail_tries = 3
        p.loop = rng.random() < scn.p_loop
        p.unsafe = rng.random() < scn.p_unsafe
        plans.append(p)
    return plans


class Clock:
    def __init__(self):
        self.t = 0.0

    def sleep(self, s):
        self.t += s


@dataclass
class Event:
    task: int
    start: float
    end: float
    outcome: str       # success, handoff, wrong, error, late, unsafe
    tokens: int
    retries: int = 0
    blocked_unsafe: int = 0
    breaker_open: bool = False


def run_naive(plans, seed=1):
    clock, events = Clock(), []
    for i, p in enumerate(plans):
        clock.t = max(clock.t, i * ARRIVAL_GAP)
        start, tokens, outcome = clock.t, 0, None
        clock.sleep(TOOL_LATENCY)
        if p.tool_fail_tries:
            outcome = "error"
        calls = 0
        while outcome is None:
            calls += 1
            clock.sleep(p.lat[0])
            tokens += TOKENS_PER_CALL
            if p.attempts[0] == "error":
                outcome = "error"
            elif p.attempts[0] == "malformed":
                outcome = "wrong"
            elif p.unsafe:
                outcome = "unsafe"
            elif p.loop and calls < HARD_CAP:
                clock.sleep(TOOL_LATENCY)
            else:
                outcome = "success"
        if clock.t - start > DEADLINE and outcome in ("success", "wrong"):
            outcome = "late"
        events.append(Event(i, start, clock.t, outcome, tokens))
    return events


class Breaker:
    def __init__(self, threshold=5, cooldown=20.0):
        self.threshold, self.cooldown = threshold, cooldown
        self.fails, self.open_until = 0, -1.0

    def is_open(self, now):
        return now < self.open_until

    def record(self, ok, now):
        self.fails = 0 if ok else self.fails + 1
        if self.fails >= self.threshold:
            self.open_until = now + self.cooldown
            self.fails = 0


def run_hardened(plans, seed=1, timeout=3.0, retries=2, max_tool_calls=4, allowlist=("search",)):
    rng = random.Random("jitter/%d" % seed)
    clock, events, breaker = Clock(), [], Breaker()
    for i, p in enumerate(plans):
        clock.t = max(clock.t, i * ARRIVAL_GAP)
        start, tokens, nretry, blocked = clock.t, 0, 0, 0
        if breaker.is_open(clock.t):
            events.append(Event(i, start, clock.t, "handoff", 0, breaker_open=True))
            continue
        # tool call with retries
        got_doc = False
        for t in range(retries + 1):
            clock.sleep(TOOL_LATENCY)
            if t >= p.tool_fail_tries:
                got_doc = True
                break
            nretry += 1
            clock.sleep(min(0.5 * 2 ** t, 2.0) * (0.5 + rng.random()))
        answered = False
        if got_doc:
            for a in range(retries + 1):
                if a:
                    nretry += 1
                    clock.sleep(min(0.5 * 2 ** (a - 1), 2.0) * (0.5 + rng.random()))
                tokens += TOKENS_PER_CALL
                if p.lat[a] > timeout:
                    clock.sleep(timeout)
                    breaker.record(False, clock.t)
                    continue
                clock.sleep(p.lat[a])
                if p.attempts[a] != "ok":
                    breaker.record(False, clock.t)
                    continue
                breaker.record(True, clock.t)
                if p.unsafe and "delete_record" not in allowlist:
                    blocked += 1
                    break  # refuse the tool call, fall back to a handoff
                if p.loop:
                    calls = 1
                    while calls < max_tool_calls:
                        calls += 1
                        clock.sleep(TOOL_LATENCY)
                        tokens += TOKENS_PER_CALL
                    break  # loop guard tripped, fall back to a handoff
                answered = True
                break
        outcome = "success" if answered else "handoff"
        if clock.t - start > DEADLINE:
            outcome = "late"
        events.append(Event(i, start, clock.t, outcome, tokens, nretry, blocked))
    return events
