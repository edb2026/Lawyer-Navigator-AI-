"""Transparent, separated scores (ТЗ 7).

Four independent indicators — never blended into one opaque number:
  1. client_rating      — what reviewers say (shrunk toward a prior when there are few reviews)
  2. verified_status    — license + official discipline, from the official registry
  3. relevance          — how well the attorney fits THIS request (0–100, with a breakdown)
  4. completeness       — how much of the profile we could verify (0–100, with gaps listed)

Paid placement (Attorney.sponsored) is deliberately not an input anywhere in this module.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from ..models import Attorney, DisciplineKind
from .specializations import SPECIALIZATIONS, related

PRIOR_MEAN = 4.0      # typical average for attorney reviews; used only for shrinkage
PRIOR_WEIGHT = 10     # "worth" of the prior in reviews

METHODOLOGY = {
    "client_rating": (
        "Count-weighted average of the star ratings on every review platform we can access, shown as-is. "
        f"We also show an 'adjusted' figure that blends in a neutral {PRIOR_MEAN}★ prior worth {PRIOR_WEIGHT} "
        "reviews, so 2 five-star reviews do not outrank 200 reviews at 4.8★."),
    "verified_status": (
        "Taken only from the official state bar registry, with the date we last checked. Discipline is split "
        "into confirmed sanctions (final decisions), pending public proceedings, and complaints. A complaint "
        "is an allegation, not a finding, and is never counted as a violation."),
    "relevance": (
        "Fit for your specific request: practice area (45 pts exact / 30 pts related), location "
        "(20 same city / 12 same county / 5 same state), requested language (15), and years licensed "
        "(up to 10, capped at 15 years). Normalised to 100 over the criteria that apply to your search."),
    "completeness": (
        "Share of key profile facts we could verify from a cited source. Low completeness does not mean "
        "a bad attorney — it means you should verify more yourself."),
    "ordering": (
        "Results are ordered by relevance. A confirmed sanction in the last 10 years lowers the position "
        "by 10 points per sanction and is always shown on the card. Sponsored status never affects order "
        "or scores and is labelled."),
}


@dataclass
class Breakdown:
    total: int
    max_points: int
    items: list[dict] = field(default_factory=list)   # {criterion, points, max, note}


def client_rating(a: Attorney) -> Optional[dict]:
    rated = [r for r in a.reviews if r.average is not None and r.count > 0]
    if not rated:
        return None
    n = sum(r.count for r in rated)
    raw = sum(r.average * r.count for r in rated) / n
    adjusted = (raw * n + PRIOR_MEAN * PRIOR_WEIGHT) / (n + PRIOR_WEIGHT)
    return {
        "average": round(raw, 2),
        "adjusted": round(adjusted, 2),
        "total_reviews": n,
        "platforms": [{"platform": r.platform, "average": r.average, "count": r.count, "url": r.url}
                      for r in rated],
        "low_volume": n < 10,
    }


def discipline_counts(a: Attorney, years: Optional[int] = None) -> dict:
    cutoff = date.today().year - years if years else None
    def keep(rec):
        return cutoff is None or int(rec.date[:4]) >= cutoff
    recs = [r for r in a.discipline if keep(r)]
    return {
        "checked": a.discipline_checked_source_id is not None,
        "confirmed": sum(r.kind == DisciplineKind.CONFIRMED_SANCTION for r in recs),
        "pending": sum(r.kind == DisciplineKind.PENDING_PROCEEDING for r in recs),
        "complaints": sum(r.kind == DisciplineKind.COMPLAINT for r in recs),
    }


def verified_status(a: Attorney) -> dict:
    src = a.source(a.license_source_id)
    d = discipline_counts(a)
    if not d["checked"]:
        discipline_label = "Not yet checked"
    elif d["confirmed"] == 0 and d["pending"] == 0:
        discipline_label = "No public discipline found in the official registry"
    else:
        bits = []
        if d["confirmed"]:
            bits.append(f"{d['confirmed']} confirmed sanction(s)")
        if d["pending"]:
            bits.append(f"{d['pending']} pending public proceeding(s)")
        discipline_label = ", ".join(bits)
    return {
        "license_status": a.license_status.value,
        "eligible_to_practice": a.license_status.eligible_to_practice,
        "bar_number": a.bar_number,
        "admitted_on": a.admitted_on,
        "source": src.name if src else None,
        "source_url": src.url if src else None,
        "last_verified_at": src.last_verified_at if src else None,
        "discipline": d,
        "discipline_label": discipline_label,
    }


def relevance(a: Attorney, specialization: Optional[str], city: Optional[str],
              county: Optional[str], language: Optional[str]) -> Breakdown:
    items: list[dict] = []

    if specialization:
        if specialization in a.practice_areas:
            items.append({"criterion": "practice_area", "points": 45, "max": 45,
                          "note": f"Lists {SPECIALIZATIONS[specialization].label}"})
        elif related(specialization) & set(a.practice_areas):
            parent = next(iter(related(specialization) & set(a.practice_areas)))
            items.append({"criterion": "practice_area", "points": 30, "max": 45,
                          "note": f"Lists related area: {SPECIALIZATIONS[parent].label}"})
        else:
            items.append({"criterion": "practice_area", "points": 0, "max": 45, "note": "Different practice area"})

    if city:
        if a.city.lower() == city.lower():
            items.append({"criterion": "location", "points": 20, "max": 20, "note": f"Office in {a.city}"})
        elif county and a.county and a.county.lower() == county.lower():
            items.append({"criterion": "location", "points": 12, "max": 20, "note": f"Same county ({a.county})"})
        else:
            items.append({"criterion": "location", "points": 5, "max": 20, "note": f"Elsewhere in {a.state}"})

    if language and language != "English":
        has = language in a.languages
        items.append({"criterion": "language", "points": 15 if has else 0, "max": 15,
                      "note": f"Speaks {language}" if has else f"{language} not listed"})

    yrs = a.years_licensed
    pts = round(min(yrs, 15) / 15 * 10) if yrs is not None else 0
    items.append({"criterion": "experience", "points": pts, "max": 10,
                  "note": f"Licensed {yrs} years" if yrs is not None else "Admission date unknown"})

    got = sum(i["points"] for i in items)
    mx = sum(i["max"] for i in items)
    return Breakdown(total=round(100 * got / mx) if mx else 0, max_points=mx, items=items)


_COMPLETENESS_FIELDS = [
    ("bar_number", "Bar number", lambda a: bool(a.bar_number)),
    ("admitted_on", "Admission date", lambda a: bool(a.admitted_on)),
    ("license_source", "License verified with official registry", lambda a: a.license_source_id is not None),
    ("discipline_checked", "Discipline record checked", lambda a: a.discipline_checked_source_id is not None),
    ("practice_areas", "Practice areas", lambda a: bool(a.practice_areas)),
    ("contact", "Phone or email", lambda a: bool(a.phone or a.email)),
    ("website", "Website", lambda a: bool(a.website)),
    ("education", "Education", lambda a: bool(a.education)),
    ("reviews", "Client reviews from at least one platform", lambda a: any(r.count for r in a.reviews)),
    ("languages", "Languages", lambda a: bool(a.languages)),
]


def completeness(a: Attorney) -> dict:
    have = [(k, label) for k, label, f in _COMPLETENESS_FIELDS if f(a)]
    missing = [label for k, label, f in _COMPLETENESS_FIELDS if not f(a)]
    return {"percent": round(100 * len(have) / len(_COMPLETENESS_FIELDS)), "missing": missing}
