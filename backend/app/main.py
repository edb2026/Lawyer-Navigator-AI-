"""Lawyer Navigator AI API (FastAPI).

Run:  uvicorn app.main:app --reload   (from backend/)
Docs: http://localhost:8000/docs
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .core import matching, reports, scoring, triage
from .core.specializations import SPECIALIZATIONS
from .data.repository import Repository

app = FastAPI(title="Lawyer Navigator AI API", version="0.1.0",
              description="AI-assisted search, verification and comparison of attorneys. States: WA (demo data), NY (official open data), FL (Bar records request).")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
repo = Repository()


# ------------------------------------------------------------------ schemas

class ChatIn(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(min_length=1, max_length=4000)


class CompareIn(BaseModel):
    attorney_ids: list[str] = Field(min_length=2, max_length=5)
    specialization: Optional[str] = None
    city: Optional[str] = None
    language: Optional[str] = None


class ErrorReportIn(BaseModel):
    field: str = Field(max_length=100)
    description: str = Field(min_length=5, max_length=2000)
    reporter_role: str = Field(pattern="^(attorney|user|other)$")
    contact: Optional[str] = Field(default=None, max_length=200)


def _card(m: matching.MatchResult) -> dict:
    a = m.attorney
    return {
        "id": a.id, "name": a.full_name, "firm": a.firm, "city": a.city, "state": a.state,
        "practice_areas": [SPECIALIZATIONS[p].label for p in a.practice_areas if p in SPECIALIZATIONS],
        "languages": a.languages, "phone": a.phone, "website": a.website,
        "scores": {
            "relevance": asdict(m.relevance),
            "client_rating": m.client_rating,
            "verified_status": m.verified_status,
            "completeness": m.completeness,
        },
        "reasons": m.reasons, "flags": m.flags,
        "sponsored": a.sponsored, "is_demo": a.is_demo,
    }


def _attorney_or_404(aid: str):
    a = repo.get(aid)
    if not a:
        raise HTTPException(404, "Attorney not found")
    return a


# ------------------------------------------------------------------ routes

@app.get("/api/health")
def health():
    return {"ok": True, "attorneys": len(repo.attorneys), "states": sorted({a.state for a in repo.all()})}


@app.get("/api/specializations")
def specializations():
    return [{"slug": s.slug, "label": s.label, "parent": s.parent} for s in SPECIALIZATIONS.values()]


@app.get("/api/methodology")
def methodology():
    return scoring.METHODOLOGY


@app.post("/api/chat")
def chat(body: ChatIn):
    s = repo.session(body.session_id) if body.session_id else None
    s = s or repo.new_session()
    reply = triage.process(s, body.message)
    out = {"session_id": s.id, **reply.to_dict()}
    if reply.ready_to_search:
        p = reply.search_params
        results = matching.search(repo.all(), matching.SearchParams(
            state=p["state"], city=p["city"], specialization=p["specialization"], language=p["language"], limit=5))
        out["results"] = [_card(m) for m in results]
    return out


@app.get("/api/attorneys")
def search(
    state: str = "WA",
    city: Optional[str] = None,
    zip_code: Optional[str] = None,
    specialization: Optional[str] = Query(None, description="slug from /api/specializations"),
    language: Optional[str] = None,
    min_years: Optional[int] = Query(None, ge=0, le=60),
    require_contact: bool = False,
    strict_city: bool = False,
    strict_language: bool = False,
    include_ineligible: bool = False,
    limit: int = Query(10, ge=1, le=50),
):
    if specialization and specialization not in SPECIALIZATIONS:
        raise HTTPException(400, "Unknown specialization")
    p = matching.SearchParams(state=state.upper(), city=city, zip_code=zip_code, specialization=specialization,
                              language=language, min_years=min_years, require_contact=require_contact,
                              strict_city=strict_city, strict_language=strict_language,
                              include_ineligible=include_ineligible, limit=limit)
    results = matching.search(repo.all(), p)
    return {"count": len(results), "results": [_card(m) for m in results],
            "note": None if state.upper() in triage.SUPPORTED_STATES else "Covered states: WA, NY, FL."}


@app.get("/api/attorneys/{aid}")
def profile(aid: str):
    a = _attorney_or_404(aid)
    return {
        **asdict(a),
        "full_name": a.full_name,
        "years_licensed": a.years_licensed,
        "scores": {
            "client_rating": scoring.client_rating(a),
            "verified_status": scoring.verified_status(a),
            "completeness": scoring.completeness(a),
        },
    }


@app.get("/api/attorneys/{aid}/report")
def report(aid: str):
    return reports.build_report(_attorney_or_404(aid)).to_dict()


@app.post("/api/compare")
def compare(body: CompareIn):
    atts = [_attorney_or_404(i) for i in body.attorney_ids]
    county = matching._county_for(body.city, atts[0].state)
    results = [matching.MatchResult(
        attorney=a, relevance=scoring.relevance(a, body.specialization, body.city, county, body.language),
        reasons=[], flags=[], client_rating=scoring.client_rating(a),
        verified_status=scoring.verified_status(a), completeness=scoring.completeness(a)) for a in atts]
    rows = []
    for m in results:
        a, r, v = m.attorney, m.client_rating, m.verified_status
        rows.append({
            "id": a.id,
            "Attorney": a.full_name,
            "Rating": f"{r['average']}★ ({r['total_reviews']} reviews)" if r else "No reviews found",
            "License": a.license_status.value,
            "Experience": f"{a.years_licensed} years licensed" if a.years_licensed is not None else "Unknown",
            "Specialization": ", ".join(SPECIALIZATIONS[p].label for p in a.practice_areas if p in SPECIALIZATIONS),
            "Reviews": "; ".join(f"{x.platform}: {x.count}" for x in a.reviews if x.count) or "—",
            "Disciplinary history": v["discipline_label"],
            "Location": f"{a.city}, {a.state}",
            "Languages": ", ".join(a.languages),
            "Fit for request": m.relevance.total if body.specialization or body.city or body.language else None,
            "Data completeness": f"{m.completeness['percent']}%",
        })
    return {"rows": rows, "differences": matching.explain_differences(results, body.specialization)}


@app.post("/api/attorneys/{aid}/error-reports", status_code=201)
def report_error(aid: str, body: ErrorReportIn):
    _attorney_or_404(aid)
    return repo.report_error(aid, body.field, body.description, body.reporter_role, body.contact)


# --- admin (protect with auth before any deployment) -------------------------

@app.get("/api/admin/error-reports")
def admin_error_reports():
    return repo.error_reports


@app.get("/api/admin/data-freshness")
def admin_freshness(max_age_days: int = 14):
    from datetime import date
    stale = []
    for a in repo.all():
        src = a.source(a.license_source_id)
        if not src or (date.today() - date.fromisoformat(src.last_verified_at)).days > max_age_days:
            stale.append({"id": a.id, "name": a.full_name, "last_verified_at": src.last_verified_at if src else None})
    return {"stale_count": len(stale), "stale": stale}
