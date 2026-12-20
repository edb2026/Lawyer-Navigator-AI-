"""AI analytical report per attorney (ТЗ 6).

Built from stored, sourced facts. Every statement carries a source_id; statements we
cannot source go to "Information Gaps" instead of being guessed. The optional LLM
step only rephrases the Professional Overview from the same facts.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

from ..models import Attorney, DisciplineKind
from . import llm, scoring
from .specializations import SPECIALIZATIONS


@dataclass
class Statement:
    text: str
    source_id: Optional[str] = None


@dataclass
class Report:
    attorney_id: str
    attorney_name: str
    generated_from_demo_data: bool
    sections: dict[str, list[Statement]] = field(default_factory=dict)
    sources: list[dict] = field(default_factory=list)
    disclaimer: str = ("This report summarises public information with links to its sources. It is not a "
                       "recommendation or legal advice. Verify important facts with the original source.")

    def to_dict(self) -> dict:
        return asdict(self)


_KIND_LABEL = {
    DisciplineKind.CONFIRMED_SANCTION: "Confirmed sanction",
    DisciplineKind.PENDING_PROCEEDING: "Pending public proceeding (not a finding)",
    DisciplineKind.COMPLAINT: "Complaint (allegation only — not a finding of misconduct)",
}


def build_report(a: Attorney) -> Report:
    S = Statement
    areas = [SPECIALIZATIONS[p].label for p in a.practice_areas if p in SPECIALIZATIONS]
    status = scoring.verified_status(a)
    rating = scoring.client_rating(a)
    comp = scoring.completeness(a)

    # Professional Overview
    overview_facts = [f"{a.full_name}" + (f" practices at {a.firm}" if a.firm else "") + f" in {a.city}, {a.state}."]
    if areas:
        overview_facts.append(f"Listed practice areas: {', '.join(areas)}.")
    if a.admitted_on:
        overview_facts.append(f"Admitted to the {a.state} bar in {a.admitted_on[:4]}.")
    overview = [S(t, a.license_source_id) for t in overview_facts]
    rewritten = llm.summarize_facts(overview_facts)
    if rewritten:
        overview = [S(rewritten, a.license_source_id)]

    # License Status
    lic = [S(f"License status: {a.license_status.value}.", a.license_source_id)]
    if a.bar_number:
        lic.append(S(f"Bar number {a.bar_number}.", a.license_source_id))
    if status["last_verified_at"]:
        lic.append(S(f"Last checked against {status['source']} on {status['last_verified_at']}.", a.license_source_id))

    # Experience
    exp: list[Statement] = []
    if a.years_licensed is not None:
        exp.append(S(f"Licensed for about {a.years_licensed} years.", a.license_source_id))
    for e in a.education:
        exp.append(S(f"Education: {e}.", a.license_source_id))
    for c in a.cases[:5]:
        exp.append(S(f"{c.caption} ({c.court}, {c.year}) — role: {c.role}.", c.source_id))
    if a.cases:
        exp.append(S("Appearing in a case is a normal part of practice and is not a negative indicator."))

    # Client Reviews
    rev: list[Statement] = []
    for r in a.reviews:
        if r.count:
            rev.append(S(f"{r.platform}: {r.average}★ from {r.count} reviews"
                         + (f", most recent {r.latest_review_date}" if r.latest_review_date else "") + ".", r.source_id))
            if r.positive_themes:
                rev.append(S(f"{r.platform} — common positive themes: {', '.join(r.positive_themes)}.", r.source_id))
            if r.negative_themes:
                rev.append(S(f"{r.platform} — common negative themes: {', '.join(r.negative_themes)}.", r.source_id))

    # Disciplinary History
    disc: list[Statement] = []
    if a.discipline_checked_source_id is None:
        pass  # goes to gaps
    elif not a.discipline:
        disc.append(S("No public discipline found in the official registry as of the last check. "
                      "Older or non-public matters may not appear.", a.discipline_checked_source_id))
    for d in sorted(a.discipline, key=lambda d: d.date, reverse=True):
        txt = f"{_KIND_LABEL[d.kind]} — {d.date}: {d.summary}"
        if d.sanction:
            txt += f" Sanction: {d.sanction}."
        disc.append(S(txt, d.source_id))

    # Public Information
    pub = [S(f"{p.kind.title()}: {p.title}" + (f" ({p.date})" if p.date else ""), p.source_id) for p in a.publications]

    # Positive indicators — only verifiable, factual signals
    pos: list[Statement] = []
    if a.license_status.value == "active":
        pos.append(S("Active license confirmed by the official registry.", a.license_source_id))
    if status["discipline"]["checked"] and status["discipline"]["confirmed"] == 0 and status["discipline"]["pending"] == 0:
        pos.append(S("No public discipline found.", a.discipline_checked_source_id))
    if rating and rating["total_reviews"] >= 20 and rating["average"] >= 4.5:
        pos.append(S(f"Consistently high client ratings ({rating['average']}★ across {rating['total_reviews']} reviews)."))
    if any(p.kind in ("award", "membership") for p in a.publications):
        pos.append(S("Professional recognition or memberships listed — see Public Information."))

    # Potential concerns — things to verify, never conclusions
    con: list[Statement] = []
    if not a.license_status.eligible_to_practice:
        con.append(S(f"License status is '{a.license_status.value}'. This person may not currently practice law in {a.state}.",
                     a.license_source_id))
    if a.license_status.value == "restricted":
        con.append(S("Practice is subject to conditions. Read the official record to see what they are.", a.license_source_id))
    for d in a.discipline:
        if d.kind != DisciplineKind.COMPLAINT:
            con.append(S(f"{_KIND_LABEL[d.kind]} on record ({d.date}). Ask the attorney about it.", d.source_id))
    if rating and rating["low_volume"]:
        con.append(S("Few reviews — a rating based on under 10 reviews can easily change."))
    for r in a.reviews:
        if r.negative_themes:
            con.append(S(f"Recurring complaints on {r.platform}: {', '.join(r.negative_themes)}.", r.source_id))

    # Information gaps
    gaps = [S(f"Not available or not verified: {m}.") for m in comp["missing"]]
    if not a.cases:
        gaps.append(S("No court records reviewed yet."))

    return Report(
        attorney_id=a.id,
        attorney_name=a.full_name,
        generated_from_demo_data=a.is_demo,
        sections={
            "Professional Overview": overview,
            "License Status": lic,
            "Experience": exp,
            "Client Reviews": rev,
            "Disciplinary History": disc,
            "Public Information": pub,
            "Positive Indicators": pos,
            "Potential Concerns": con,
            "Information Gaps": gaps,
        },
        sources=[asdict(s) for s in a.sources],
    )
