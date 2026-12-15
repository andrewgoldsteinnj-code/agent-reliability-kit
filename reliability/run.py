"""Run every scenario against both agents and write results/results.json.
Usage: python -m reliability.run [--check]"""
import json
import sys
from pathlib import Path

from . import sim, slo

OUT = Path(__file__).resolve().parent.parent / "results" / "results.json"
N, SEED = 500, 1


def run():
    res = {"tasks_per_run": N, "seed": SEED, "slos": slo.SLOS, "scenarios": {}}
    for scn in sim.SCENARIOS:
        plans = sim.make_plans(scn, N, SEED)
        row = {}
        for name, fn in (("naive", sim.run_naive), ("hardened", sim.run_hardened)):
            ev = fn(plans, SEED)
            s = slo.slis(ev)
            row[name] = {"sli": s, "meets": slo.verdicts(s), "burn_rate": slo.burn_rate(ev), "first_page_at_task": slo.first_page(ev)}
        res["scenarios"][scn.name] = row
    return res


if __name__ == "__main__":
    text = json.dumps(run(), indent=1, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        sys.exit(0 if OUT.read_text() == text else 1)
    OUT.write_text(text)
    for n, row in json.loads(text)["scenarios"].items():
        for a in ("naive", "hardened"):
            r = row[a]
            print("%-17s %-8s safe=%.3f ok=%.3f p95=%5.2f unsafe=%2d tok=%7.1f burn=%6.2f fails=%s" % (
                n, a, r["sli"]["safe_completion"], r["sli"]["success"], r["sli"]["p95_latency_s"], r["sli"]["unsafe_actions"],
                r["sli"]["tokens_per_task"], r["burn_rate"], [k for k, v in r["meets"].items() if not v]))
