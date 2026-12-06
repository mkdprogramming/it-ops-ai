import pytest
from fastapi.testclient import TestClient

@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    monkeypatch.setenv("ITOPS_DB", str(tmp_path / "test.db"))

from src.main import app
from src.ai import triage, change_risk, sla_status
from datetime import datetime, timedelta

client = TestClient(app)

def test_health():
    assert client.get("/health").json()["status"] == "ok"

def test_seed_data():
    assert len(client.get("/incidents").json()) == 6
    assert len(client.get("/changes").json()) == 3
    assert len(client.get("/vendors").json()) == 4

def test_triage_p1_outage():
    t = triage("Core switch down — office offline", "All users offline", 120)
    assert t["severity"] == "P1" and t["sla_hours"] == 4

def test_triage_p4_printer():
    t = triage("Printer not printing", "Finance printer jam", 2)
    assert t["severity"] in ("P3", "P4")

def test_create_incident_auto_triages():
    r = client.post("/incidents", json={"title": "Internet down in branch office",
                                        "category": "Network", "impact": "Branch offline", "users_affected": 40})
    assert r.status_code == 201
    assert r.json()["severity"] == "P1"
    assert r.json()["ai_triage"]["sla_hours"] == 4

def test_change_risk_and_approval_flow():
    r = client.post("/changes", json={"title": "Firewall rule change", "type": "Firewall",
                                      "systems_affected": 5, "rollback_plan": "", "window": "Business hours"})
    assert r.status_code == 201
    assert r.json()["ai_change_risk"]["level"] == "High"
    cid = r.json()["id"]
    assert client.post(f"/changes/{cid}/approve", json={"decision": "Approved"}).json()["status"] == "Approved"
    assert client.post(f"/changes/{cid}/approve", json={"decision": "Maybe"}).status_code == 400

def test_uptime_target():
    u = client.get("/uptime").json()
    assert u["overall_uptime_pct"] >= 99.8
    assert u["target_pct"] == 99.9
    assert len(u["services"]) == 5

def test_sla_and_status_update():
    sla = client.get("/sla").json()
    assert sla["total"] == 6
    assert sla["compliance_pct"] <= 100
    # Incident 5 was created 50h ago with P2 SLA 8h -> breached (seed is deterministic)
    by_id = {x["incident_id"]: x for x in sla["incidents"]}
    assert by_id[5]["status"] == "breached"
    assert client.patch("/incidents/3", json={"status": "Resolved"}).json()["status"] == "Resolved"
    assert client.get("/incidents/3").json()["sla"]["status"] in ("within-sla", "at-risk", "breached")
    assert sla_status("P1", (datetime.now() - timedelta(hours=1)).isoformat())["status"] == "within-sla"

def test_vendors_and_404():
    assert client.post("/vendors", json={"name": "Test Vendor", "service": "Cables"}).status_code == 201
    assert client.get("/incidents/999").status_code == 404
