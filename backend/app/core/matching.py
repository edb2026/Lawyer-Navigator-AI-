"""Search + AI Attorney Matching (ТЗ 4, 9)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from ..models import Attorney
from . import scoring
from .specializations import SPECIALIZATIONS, related
from .triage import county_for


@dataclass
class SearchParams:
    state: str = "WA"
    city: Optional[str] = None
    zip_code: Optional[str] = None
    specialization: Optional[str] = None
    language: Optional[str] = None
    min_years: Optional[int] = None
    require_contact: bool = False
    strict_city: bool = False             # True = only this city; False = rank nearby higher
    strict_language: bool = False
    include_ineligible: bool = False      # show suspended/disbarred (off by default)
    limit: int = 10


@dataclass
class MatchResult:
    attorney: Attorney
    relevance: scoring.Breakdown
    reasons: list[str]
    flags: list[str]
    client_rating: Optional[dict]
    verified_status: dict
    completeness: dict
    sort_score: float = field(repr=False, default=0.0)


def _county_for(city: Optional[str], state: str = "WA") -> Optional[str]:
    return county_for(state, city)


def search(attorneys: list[Attorney], p: SearchParams) -> list[MatchResult]:
    county = _county_for(p.city, p.state)
    wanted = related(p.specialization) if p.specialization else None
    out: list[MatchResult] = []

    for a in attorneys:
        if a.state != p.state:
            continue
        if not p.include_ineligible and not a.license_status.eligible_to_practice:
            continue
        if wanted and not (wanted & set(a.practice_areas)):
            continue
        if p.strict_city and p.city and a.city.lower() != p.city.lower():
            continue
        if p.zip_code and a.zip_code and p.strict_city and a.zip_code[:3] != p.zip_code[:3]:
            continue
        if p.strict_language and p.language and p.language not in a.languages:
            continue
        if p.min_years and (a.years_licensed or 0) < p.min_years:
            continue
        if p.require_contact and not (a.phone or a.email):
            continue

        rel = scoring.relevance(a, p.specialization, p.city, county, p.language)
        recent = scoring.discipline_counts(a, years=10)

        reasons = [i["note"] for i in rel.items if i["points"] > 0]
        status = scoring.verified_status(a)
        if status["eligible_to_practice"] and status["source"]:
            reasons.insert(0, f"License {a.license_status.value} per {status['source']}")

        flags: list[str] = []
        if not a.license_status.eligible_to_practice:
            flags.append(f"License status: {a.license_status.value} — not eligible to practice")
        if a.license_status.value == "registration_overdue":
            flags.append("Registration with the court system is overdue — check the official record")
        if a.license_status.value == "restricted":
            flags.append("Practice is subject to conditions — see official record")
        if recent["confirmed"]:
            flags.append(f"{recent['confirmed']} confirmed disciplinary sanction(s) in the last 10 years")
        if recent["pending"]:
            flags.append(f"{recent['pending']} pending public disciplinary proceeding(s) — not a finding")
        if not status["discipline"]["checked"]:
            flags.append("Discipline record not yet checked")
        if a.is_demo:
            flags.append("DEMO record — fictional data for testing")

        out.append(MatchResult(
            attorney=a, relevance=rel, reasons=reasons, flags=flags,
            client_rating=scoring.client_rating(a), verified_status=status,
            completeness=scoring.completeness(a),
            sort_score=rel.total - 10 * recent["confirmed"],
        ))

    # NOTE: a.sponsored is intentionally not part of the key.
    out.sort(key=lambda m: (-m.sort_score, -m.completeness["percent"], m.attorney.last_name))
    return out[: p.limit]


def explain_differences(results: list[MatchResult], specialization: Optional[str]) -> list[str]:
    """Plain-language notes for the comparison view (ТЗ 8). Facts only — no recommendation."""
    if len(results) < 2:
        return []
    notes: list[str] = []
    spec_label = SPECIALIZATIONS[specialization].label if specialization in SPECIALIZATIONS else None

    if spec_label:
        exact = [m.attorney.full_name for m in results if specialization in m.attorney.practice_areas]
        if 0 < len(exact) < len(results):
            notes.append(f"Only {', '.join(exact)} list {spec_label} specifically; the others list a related area.")

    yrs = [(m.attorney.full_name, m.attorney.years_licensed) for m in results if m.attorney.years_licensed is not None]
    if len(yrs) >= 2:
        lo, hi = min(yrs, key=lambda x: x[1]), max(yrs, key=lambda x: x[1])
        if hi[1] - lo[1] >= 5:
            notes.append(f"Experience differs: {hi[0]} has been licensed {hi[1]} years, {lo[0]} {lo[1]} years. "
                         "Years licensed is not the same as experience with cases like yours — ask each.")

    rated = [(m.attorney.full_name, m.client_rating) for m in results if m.client_rating]
    unrated = [m.attorney.full_name for m in results if not m.client_rating]
    if unrated:
        notes.append(f"No reviews found for {', '.join(unrated)}. That is missing information, not a negative.")
    low = [n for n, r in rated if r["low_volume"]]
    if low:
        notes.append(f"Ratings for {', '.join(low)} are based on fewer than 10 reviews, so treat them with care.")

    disc = [m.attorney.full_name for m in results if m.verified_status["discipline"]["confirmed"]]
    if disc:
        notes.append(f"{', '.join(disc)} has a confirmed disciplinary record. Open the official source to read "
                     "what it was, when, and whether conditions still apply.")

    langs = {m.attorney.full_name: [l for l in m.attorney.languages if l != "English"] for m in results}
    if any(langs.values()):
        notes.append("Languages besides English: " + "; ".join(
            f"{n}: {', '.join(l) if l else 'none listed'}" for n, l in langs.items()))
    return notes
