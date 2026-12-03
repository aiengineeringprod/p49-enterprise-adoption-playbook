from app.domains import DOMAINS
from app.gaps import build_gaps
from app.plan import PHASES, build_plan, escape_markdown, render_markdown
from app.scoring import SCORING_VERSION  # noqa: F401  (import guards the module contract)


def uniform(level: int) -> dict[str, int]:
    return {q.id: level for d in DOMAINS for q in d.questions}


def test_plan_has_one_sustain_item_per_domain_when_no_gaps():
    plan = build_plan(DOMAINS, build_gaps(DOMAINS, uniform(4)))
    assert len(plan) == 5
    assert {item.priority for item in plan} == {"SUSTAIN"}
    assert all(item.phase == "Sustain" and item.window == "Ongoing" for item in plan)


def test_plan_mirrors_gaps_one_item_each_with_phase_window():
    gaps = build_gaps(DOMAINS, uniform(0))
    plan = build_plan(DOMAINS, gaps)
    assert len(plan) == len(gaps) == 17
    assert all((item.phase, item.window) == PHASES["P1"] for item in plan)
    assert plan[0].owner == gaps[0].owner and plan[0].action == gaps[0].action


def test_phase_windows_cover_ninety_days():
    assert PHASES["P1"][1] == "Days 0-30"
    assert PHASES["P2"][1] == "Days 31-60"
    assert PHASES["P3"][1] == "Days 61-90"


def test_escape_markdown_neutralises_html_links_and_table_breakers():
    text = "<script>alert(1)</script> [x](javascript:void) | pipe\nnew line"
    escaped = escape_markdown(text)
    assert "<script>" not in escaped
    assert "\\<script\\>" in escaped
    assert "\\|" in escaped
    assert "\n" not in escaped
    assert "\\[x\\]" in escaped


def test_render_markdown_has_disclaimer_phases_and_escaped_name():
    plan = [item.as_dict() for item in build_plan(DOMAINS, build_gaps(DOMAINS, uniform(0)))]
    body = render_markdown("Pilot | <b>", "Purpose", "id-1", "0.0", "Initial", "blocked", ["gov-1"], plan)
    assert body.startswith("# Adoption plan: Pilot \\| \\<b\\>")
    assert "not a certification" in body
    assert "## Phase 1 (Days 0-30)" in body
    assert "Gate failures: gov-1" in body
