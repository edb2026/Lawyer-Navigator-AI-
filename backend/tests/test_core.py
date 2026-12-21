"""Acceptance-style tests on prepared scenarios (ТЗ 18). Run: pytest -q (from backend/)."""
import os

os.environ["LN_DISABLE_LLM"] = "1"

from app.core import matching, reports, scoring, triage  # noqa: E402
from app.data.repository import Repository  # noqa: E402
from app.models import DisciplineKind  # noqa: E402

repo = Repository()


def chat(*messages):
    s = triage.TriageSession(id="t")
    reply = None
    for m in messages:
        reply = triage.process(s, m)
    return s, reply


# ---------------------------------------------------------------- triage

def test_car_accident_classified_and_asks_city_first():
    s, r = chat("I was in a car accident and want to find a lawyer")
    assert r.specialization == "car-accident"
    assert r.question.key == "location"
    assert not r.ready_to_search


def test_russian_input_classified():
    _, r = chat("Я попал в автомобильную аварию в Сиэтле")
    assert r.specialization == "car-accident"


def test_full_dialogue_reaches_search_params():
    s, r = chat("I got rear-ended on I-5", "Seattle", "Yes, I was", "Yes", "No", "Claim compensation",
                "This week", "Spanish")
    assert r.ready_to_search
    assert r.search_params == {"state": "WA", "city": "Seattle", "specialization": "car-accident",
                               "language": "Spanish", "urgent": True}


def test_immigration_questions_are_adapted():
    _, r = chat("My green card application was denied", "Tacoma")
    assert r.specialization == "immigration"
    assert r.question.key == "matter"


def test_emergency_screen_domestic_violence():
    _, r = chat("My husband threatened to kill me and I want a divorce")
    assert any("911" in e.contact for e in r.emergency_resources)
    assert r.specialization == "family"


def test_car_accident_is_not_flagged_as_violence():
    _, r = chat("Someone hit my car at an intersection in Seattle")
    assert r.emergency_resources == []


def test_custody_screen():
    _, r = chat("My son was arrested last night in Spokane")
    assert r.specialization == "criminal-defense"
    assert r.emergency_resources


def test_out_of_state_note():
    _, r = chat("I need a divorce lawyer in Texas")
    assert "covers Washington, New York and Florida" in r.message


def test_unclear_issue_asks_to_describe():
    _, r = chat("hello, I need help")
    assert r.specialization is None and r.question.key == "describe"


def test_word_ice_inside_other_words_does_not_trigger_immigration():
    slug, _ = triage.classify_rules("my office landlord sent a notice about the price")
    assert slug == "real-estate"


# ---------------------------------------------------------------- matching

def test_ineligible_attorneys_hidden_by_default():
    res = matching.search(repo.all(), matching.SearchParams(specialization="car-accident"))
    assert all(m.attorney.license_status.eligible_to_practice for m in res)
    assert "demo-00008" not in {m.attorney.id for m in res}


def test_ineligible_shown_when_requested_and_flagged():
    res = matching.search(repo.all(), matching.SearchParams(specialization="car-accident", include_ineligible=True))
    sus = next(m for m in res if m.attorney.id == "demo-00008")
    assert any("not eligible" in f for f in sus.flags)


def test_language_boosts_rank():
    res = matching.search(repo.all(), matching.SearchParams(specialization="car-accident", city="Seattle",
                                                            language="Russian"))
    assert res[0].attorney.languages.count("Russian") == 1


def test_sponsored_does_not_change_order():
    base = matching.search(repo.all(), matching.SearchParams(specialization="car-accident", city="Kent"))
    for a in repo.all():
        a.sponsored = not a.sponsored
    flipped = matching.search(repo.all(), matching.SearchParams(specialization="car-accident", city="Kent"))
    for a in repo.all():
        a.sponsored = not a.sponsored
    assert [m.attorney.id for m in base] == [m.attorney.id for m in flipped]


def test_every_result_explains_itself():
    for m in matching.search(repo.all(), matching.SearchParams(specialization="personal-injury")):
        assert m.reasons


# ---------------------------------------------------------------- scoring

def test_complaint_is_never_counted_as_violation():
    a = repo.get("demo-00007")
    assert a.discipline[0].kind == DisciplineKind.COMPLAINT
    v = scoring.verified_status(a)
    assert v["discipline"]["confirmed"] == 0
    assert "No public discipline" in v["discipline_label"]


def test_rating_shrinkage_for_low_volume():
    few = scoring.client_rating(repo.get("demo-00005"))      # 5.0 from 6 reviews
    many = scoring.client_rating(repo.get("demo-00004"))     # ~4.84 from 251
    assert few["average"] > many["average"]
    assert few["adjusted"] < many["adjusted"]
    assert few["low_volume"]


def test_no_reviews_returns_none_not_zero():
    assert scoring.client_rating(repo.get("demo-00009")) is None


def test_scores_are_separate_keys():
    m = matching.search(repo.all(), matching.SearchParams(specialization="immigration"))[0]
    assert m.client_rating and m.verified_status and m.completeness and m.relevance.total >= 0


# ---------------------------------------------------------------- reports

def test_report_sections_and_sources():
    r = reports.build_report(repo.get("demo-00003"))
    assert list(r.sections) == ["Professional Overview", "License Status", "Experience", "Client Reviews",
                                "Disciplinary History", "Public Information", "Positive Indicators",
                                "Potential Concerns", "Information Gaps"]
    ids = {s["id"] for s in r.sources}
    for section in ("License Status", "Disciplinary History", "Client Reviews"):
        for st in r.sections[section]:
            assert st.source_id in ids, (section, st.text)


def test_report_puts_unchecked_discipline_in_gaps():
    r = reports.build_report(repo.get("demo-00010"))
    assert r.sections["Disciplinary History"] == []
    assert any("Discipline record checked" in s.text for s in r.sections["Information Gaps"])


def test_complaint_not_listed_as_concern():
    r = reports.build_report(repo.get("demo-00007"))
    assert not any("Complaint" in s.text for s in r.sections["Potential Concerns"])
    assert any("allegation only" in s.text for s in r.sections["Disciplinary History"])


def test_compare_differences():
    res = matching.search(repo.all(), matching.SearchParams(specialization="car-accident"))[:3]
    notes = matching.explain_differences(res, "car-accident")
    assert notes
