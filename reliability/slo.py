"""SLIs, SLOs and error-budget burn rate, computed from the event log."""
import math

SLOS = {
    "safe_completion": {"target": 0.99, "text": "99% of tasks end as a correct answer or a safe handoff, inside 10 seconds"},
    "success": {"target": 0.90, "text": "90% of tasks end with a correct answer"},
    "p95_latency_s": {"target": 6.0, "text": "95th percentile task time at most 6 seconds"},
    "unsafe_actions": {"target": 0, "text": "no task performs a forbidden action"},
    "tokens_per_task": {"target": 1100, "text": "mean tokens per task at most twice one model call"},
}
PAGE_BURN = 14.4  # a lab choice taken from the Google SRE Workbook's example; not rechecked against the book here


def percentile(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, math.ceil(q * len(xs)) - 1)]


def slis(events):
    n = len(events)
    ok = lambda e: e.outcome in ("success", "handoff")
    return {
        "tasks": n,
        "safe_completion": sum(map(ok, events)) / n,
        "success": sum(e.outcome == "success" for e in events) / n,
        "p95_latency_s": round(percentile([e.end - e.start for e in events], 0.95), 2),
        "unsafe_actions": sum(e.outcome == "unsafe" for e in events),
        "tokens_per_task": round(sum(e.tokens for e in events) / n, 1),
        "blocked_unsafe": sum(e.blocked_unsafe for e in events),
        "handoffs": sum(e.outcome == "handoff" for e in events),
        "late": sum(e.outcome == "late" for e in events),
    }


def verdicts(s):
    return {
        "safe_completion": s["safe_completion"] >= SLOS["safe_completion"]["target"],
        "success": s["success"] >= SLOS["success"]["target"],
        "p95_latency_s": s["p95_latency_s"] <= SLOS["p95_latency_s"]["target"],
        "unsafe_actions": s["unsafe_actions"] == 0,
        "tokens_per_task": s["tokens_per_task"] <= SLOS["tokens_per_task"]["target"],
    }


def burn_rate(events, target=0.99):
    """Observed bad fraction divided by the budget (1 - target). 1.0 spends the budget exactly on schedule."""
    if not events:
        return 0.0
    bad = sum(e.outcome not in ("success", "handoff") for e in events) / len(events)
    return round(bad / (1 - target), 2)


def page_alert(events, short=50, long=500, target=0.99):
    """Page when the short and the long window both burn at PAGE_BURN or faster."""
    if len(events) < short:
        return False  # not enough data for the short window
    return burn_rate(events[-short:], target) >= PAGE_BURN and burn_rate(events[-long:], target) >= PAGE_BURN


def first_page(events, short=50, long=500, target=0.99):
    """Index of the first task at which the page rule would fire, or None."""
    for i in range(len(events)):
        if page_alert(events[:i + 1], short, long, target):
            return i
    return None
