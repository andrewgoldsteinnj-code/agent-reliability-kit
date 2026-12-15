"""Fill postmortems/template.md from results/results.json. Run: python scripts/build_postmortem.py [--check]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from reliability.sim import SCENARIOS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "postmortems" / "2026-12-15-sample-tool-outage.md"


def build():
    r = json.loads((ROOT / "results" / "results.json").read_text())["scenarios"]["tool_outage"]
    n, h = r["naive"]["sli"], r["hardened"]["sli"]
    start, end = next(x for x in SCENARIOS if x.name == "tool_outage").tool_outage
    affected = end - start + 1
    fields = dict(
        title="Search tool outage (sample incident)",
        scenario="tool_outage",
        summary="The search tool failed for %d tasks in a row (tasks %d to %d). The agent could not get documents." % (affected, start, end),
        impact=("With no protections, %.1f%% of tasks ended safely and %.1f%% were correct, so the 99%% safe-completion SLO was missed "
                "(burn rate %.1f over the run; %s). With retries and a clean handoff, %.1f%% ended safely and %.1f%% were correct. "
                "%d tasks were handed to a person.") % (
            n["safe_completion"] * 100, n["success"] * 100, r["naive"]["burn_rate"],
            ("the page rule would not have fired" if r["naive"]["first_page_at_task"] is None
             else "the page rule would have fired at task %d" % r["naive"]["first_page_at_task"]),
            h["safe_completion"] * 100, h["success"] * 100, h["handoffs"]),
        timeline="- Task %d: first search failure.\n- Task %d: last search failure.\n- The retry budget (2 retries) was smaller than the outage, so every affected task used it up and handed off." % (start, end),
        well="- Tasks past the 10 second deadline with the hardened agent: %d.\n- Slowest 5%% of tasks took at most %.2f seconds." % (h["late"], h["p95_latency_s"]),
        bad="- The success SLO (90%%) was still missed: %.1f%% correct. A handoff is safe but it is not an answer.\n- Retries do not help when the outage outlasts them." % (h["success"] * 100),
        actions="- Add a cached fallback for questions where a stale answer is acceptable (owner: sample).\n- Add a tool-side circuit breaker so retries stop early (owner: sample).\n- Track handoff volume as its own SLI.",
    )
    return (ROOT / "postmortems" / "template.md").read_text().format(**fields)


if __name__ == "__main__":
    text = build()
    if "--check" in sys.argv:
        sys.exit(0 if OUT.read_text() == text else 1)
    OUT.write_text(text)
