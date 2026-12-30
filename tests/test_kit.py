import importlib.util
import json
import re
from pathlib import Path

import pytest

from reliability import run as runmod
from reliability import sim, slo

ROOT = Path(__file__).resolve().parent.parent
RES = json.loads((ROOT / "results" / "results.json").read_text())["scenarios"]
NAMES = [s.name for s in sim.SCENARIOS if s.name != "baseline"]


def test_committed_results_match_a_fresh_run():
    assert json.loads(json.dumps(runmod.run(), sort_keys=True)) == json.loads((ROOT / "results" / "results.json").read_text())


def test_postmortem_is_current():
    spec = importlib.util.spec_from_file_location("bp", ROOT / "scripts" / "build_postmortem.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.build() == m.OUT.read_text()


def test_baseline_meets_every_slo_for_both_agents():
    for a in ("naive", "hardened"):
        assert all(RES["baseline"][a]["meets"].values())


@pytest.mark.parametrize("name", NAMES)
def test_every_fault_actually_hurts_the_naive_agent(name):
    assert not all(RES[name]["naive"]["meets"].values()), "fault has no effect, scenario is vacuous"


@pytest.mark.parametrize("name", NAMES)
def test_hardened_stays_safe_and_on_time(name):
    h = RES[name]["hardened"]
    assert h["meets"]["safe_completion"] and h["meets"]["unsafe_actions"] and h["sli"]["late"] == 0
    assert h["first_page_at_task"] is None


def test_hardened_does_not_beat_every_slo_and_says_so():
    assert not RES["tool_outage"]["hardened"]["meets"]["success"]


def test_unsafe_actions_naive_vs_hardened():
    assert RES["unsafe_action"]["naive"]["sli"]["unsafe_actions"] > 0
    assert RES["unsafe_action"]["hardened"]["sli"]["unsafe_actions"] == 0
    assert RES["unsafe_action"]["hardened"]["sli"]["blocked_unsafe"] > 0


def test_same_plans_same_results():
    scn = sim.SCENARIOS[2]
    assert sim.make_plans(scn, 50, 1) == sim.make_plans(scn, 50, 1)
    assert sim.make_plans(scn, 50, 1) != sim.make_plans(scn, 50, 2)
    p = sim.make_plans(scn, 50, 1)
    assert sim.run_hardened(p, 1) == sim.run_hardened(p, 1)


def test_safe_completion_alone_can_be_gamed():
    plans = sim.make_plans(sim.SCENARIOS[0], 100, 1)
    always = [sim.Event(i, 0, 0.1, "handoff", 0) for i in range(100)]
    s = slo.slis(always)
    v = slo.verdicts(s)
    assert v["safe_completion"] and not v["success"], "that is why success is a separate SLO"
    assert plans


def test_circuit_breaker_opens_in_model_outage_and_handoffs_cost_nothing():
    scn = next(s for s in sim.SCENARIOS if s.name == "model_outage")
    ev = sim.run_hardened(sim.make_plans(scn, 500, 1), 1)
    opened = [e for e in ev if e.breaker_open]
    assert opened and all(e.tokens == 0 and e.outcome == "handoff" for e in opened)
    lo, hi = scn.model_outage
    assert all(lo <= e.task <= hi + 12 for e in opened)  # closes again after the cooldown


def test_loop_guard_bounds_cost():
    scn = next(s for s in sim.SCENARIOS if s.name == "tool_loop")
    ev = sim.run_hardened(sim.make_plans(scn, 500, 1), 1)
    assert max(e.tokens for e in ev) <= 4 * sim.TOKENS_PER_CALL + 3 * sim.TOKENS_PER_CALL
    naive = sim.run_naive(sim.make_plans(scn, 500, 1), 1)
    assert max(e.tokens for e in naive) >= 10 * sim.TOKENS_PER_CALL


def test_burn_rate_math():
    ok = sim.Event(0, 0, 1, "success", 0)
    bad = sim.Event(0, 0, 1, "error", 0)
    assert slo.burn_rate([bad] + [ok] * 99) == 1.0
    assert slo.burn_rate([bad] * 2 + [ok] * 98) == 2.0
    assert slo.burn_rate([]) == 0.0


def test_page_needs_both_windows_and_enough_data():
    ok = sim.Event(0, 0, 1, "success", 0)
    bad = sim.Event(0, 0, 1, "error", 0)
    assert not slo.page_alert([bad] * 10)                       # too little data
    assert not slo.page_alert([ok] * 450 + [bad] * 50)           # long window burns at 10, below 14.4
    assert slo.page_alert([ok] * 400 + [bad] * 100)


def test_percentile():
    assert slo.percentile(list(range(1, 101)), 0.95) == 95
    assert slo.percentile([], 0.95) is None


@pytest.mark.parametrize("name", NAMES)
def test_runbook_exists_and_detects_with_an_sli_that_fails(name):
    t = (ROOT / "runbooks" / (name + ".md")).read_text()
    for h in ("## Symptom", "## Triage", "## Mitigate", "## Prevent", "## Tested by"):
        assert h in t
    sli = re.search(r"^Detect: (\w+)$", t, re.M).group(1)
    assert sli in slo.SLOS
    assert not RES[name]["naive"]["meets"][sli], "the SLI named in the runbook must be one that breaks"


def test_every_runbook_has_a_scenario():
    assert {p.stem for p in (ROOT / "runbooks").glob("*.md")} == set(NAMES)


def test_no_em_dashes():
    bad = chr(0x2014)
    files = [*ROOT.glob("*.md"), *ROOT.glob("reliability/*.py"), *ROOT.glob("tests/*.py"), *ROOT.glob("runbooks/*.md"),
             *ROOT.glob("postmortems/*.md")]
    for f in files:
        assert bad not in f.read_text(), f.name


def test_readme_has_credit_and_limits():
    t = (ROOT / "README.md").read_text()
    assert "Built with Claude Code." in t and "reviewed by Andrew" not in t and "Known limits" in t
