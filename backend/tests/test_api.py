"""HTTP smoke tests. Skipped automatically where FastAPI is not installed."""
import os

import pytest

os.environ["LN_DISABLE_LLM"] = "1"
pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

c = TestClient(app)


def test_health():
    assert c.get("/api/health").json()["ok"]


def test_chat_flow_returns_results():
    sid = None
    for msg in ["I was in a car accident", "Seattle", "Yes, I was", "No", "No", "Claim compensation",
                "This week", "English is fine"]:
        r = c.post("/api/chat", json={"message": msg, "session_id": sid}).json()
        sid = r["session_id"]
    assert r["ready_to_search"] and r["results"]
    assert "disclaimer" in r


def test_search_profile_report_compare_error_report():
    res = c.get("/api/attorneys", params={"specialization": "immigration"}).json()["results"]
    aid = res[0]["id"]
    assert c.get(f"/api/attorneys/{aid}").status_code == 200
    rep = c.get(f"/api/attorneys/{aid}/report").json()
    assert "Information Gaps" in rep["sections"]
    cmp = c.post("/api/compare", json={"attorney_ids": [r["id"] for r in res[:2]]}).json()
    assert len(cmp["rows"]) == 2
    er = c.post(f"/api/attorneys/{aid}/error-reports",
                json={"field": "phone", "description": "Number changed", "reporter_role": "attorney"})
    assert er.status_code == 201


def test_unknown_specialization_rejected():
    assert c.get("/api/attorneys", params={"specialization": "nope"}).status_code == 400
