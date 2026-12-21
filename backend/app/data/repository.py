"""Storage layer.

MVP: in-memory repository loaded from the demo seed (or a JSON file of records
produced by the ingestion pipeline). The interface mirrors the PostgreSQL schema in
db/schema.sql so it can be swapped for a SQL implementation without touching the API.
"""
from __future__ import annotations

import json
import os
import uuid
from dataclasses import asdict
from datetime import datetime, timezone
from typing import Optional

from ..core.triage import TriageSession
from ..models import (Attorney, CaseRecord, DisciplineKind, DisciplineRecord, LicenseStatus,
                      Publication, ReviewSummary, SourceRef)
from .demo_seed import DEMO_ATTORNEYS


_FIELDS = None


def attorney_from_dict(d: dict) -> Attorney:
    global _FIELDS
    if _FIELDS is None:
        from dataclasses import fields
        _FIELDS = {f.name for f in fields(Attorney)}
    d = dict(d)
    extra = {k: d.pop(k) for k in list(d) if k not in _FIELDS}
    d["extra"] = {**d.get("extra", {}), **extra}
    d["license_status"] = LicenseStatus(d["license_status"])
    d["discipline"] = [DisciplineRecord(**{**x, "kind": DisciplineKind(x["kind"])}) for x in d.get("discipline", [])]
    d["reviews"] = [ReviewSummary(**x) for x in d.get("reviews", [])]
    d["publications"] = [Publication(**x) for x in d.get("publications", [])]
    d["cases"] = [CaseRecord(**x) for x in d.get("cases", [])]
    d["sources"] = [SourceRef(**x) for x in d.get("sources", [])]
    return Attorney(**d)


class Repository:
    def __init__(self, records: Optional[list[dict]] = None):
        if records is None:
            # LN_DATA_FILE may list several files: "data/ny.json,data/fl.json"
            paths = [p for p in (os.getenv("LN_DATA_FILE") or "").split(",") if p.strip()]
            records = [r for p in paths for r in json.load(open(p.strip()))] if paths else DEMO_ATTORNEYS
        self.attorneys: dict[str, Attorney] = {r["id"]: attorney_from_dict(r) for r in records}
        self.sessions: dict[str, TriageSession] = {}
        self.error_reports: list[dict] = []
        self.audit_log: list[dict] = []
        self.saved: dict[str, set[str]] = {}   # user_id -> attorney ids

    # attorneys
    def all(self) -> list[Attorney]:
        return list(self.attorneys.values())

    def get(self, aid: str) -> Optional[Attorney]:
        return self.attorneys.get(aid)

    # sessions
    def new_session(self) -> TriageSession:
        s = TriageSession(id=uuid.uuid4().hex)
        self.sessions[s.id] = s
        return s

    def session(self, sid: str) -> Optional[TriageSession]:
        return self.sessions.get(sid)

    # corrections / disputes (ТЗ 7, 12, 18)
    def report_error(self, attorney_id: str, field: str, description: str,
                     reporter_role: str, contact: Optional[str]) -> dict:
        rec = {"id": uuid.uuid4().hex[:12], "attorney_id": attorney_id, "field": field,
               "description": description, "reporter_role": reporter_role, "contact": contact,
               "status": "open", "created_at": datetime.now(timezone.utc).isoformat()}
        self.error_reports.append(rec)
        self.audit_log.append({"event": "error_report_created", "ref": rec["id"], "at": rec["created_at"]})
        return rec

    # saved attorneys
    def save(self, user_id: str, attorney_id: str) -> list[str]:
        self.saved.setdefault(user_id, set()).add(attorney_id)
        return sorted(self.saved[user_id])

    def export(self) -> list[dict]:
        return [asdict(a) for a in self.attorneys.values()]
