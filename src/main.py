"""IT Operations & DevOps Manager — incidents, changes, vendors, uptime, SLA.

FastAPI + SQLite. AI triage / change-risk are local heuristics (src/ai.py).
Built from real IT-ops practice: 250+ tickets/month, 99.9% uptime, 120+ users.
"""
import os
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field
from src.db import ensure_db, row_to_dict
from src import ai
from src.ai import SLA_HOURS

app = FastAPI(title="IT Ops AI", version="1.0.0",
              description="Incident & Change Management with AI triage, change-risk scoring and SLA tracking (local heuristic).")

class IncidentIn(BaseModel):
    title: str = Field(min_length=2)
    category: str = "Network"
    impact: str = ""
    reporter: str = "User"
    users_affected: int = Field(default=1, ge=1)

class IncidentStatus(BaseModel):
    status: str

class ChangeIn(BaseModel):
    title: str = Field(min_length=2)
    type: str = "Software"
    systems_affected: int = Field(default=1, ge=1)
    rollback_plan: str = ""
    window: str = "Maintenance window"
    requested_by: str = "Muktadir Rahman"

class ChangeDecision(BaseModel):
    decision: str  # Approved / Rejected
    note: str = ""

class VendorIn(BaseModel):
    name: str = Field(min_length=2)
    service: str = ""
    contact: str = ""
    contract_value_bdt: int = 0
    rating: float = Field(default=4.0, ge=0, le=5)

@app.get("/health")
def health():
    return {"status": "ok", "service": "it-ops-ai", "mode": "local-heuristic"}

@app.get("/")
def root():
    return {"message": "IT Ops AI — see /docs",
            "endpoints": ["/incidents", "/changes", "/vendors", "/uptime", "/sla", "/ui/"]}

def _all(conn, table, where="", args=()):
    return [row_to_dict(r) for r in conn.execute(f"SELECT * FROM {table} {where}", args)]

# --- Incidents ---
@app.get("/incidents")
def list_incidents(status: str = "", severity: str = ""):
    conn = ensure_db()
    if status:
        return _all(conn, "incidents", "WHERE status=?", (status,))
    if severity:
        return _all(conn, "incidents", "WHERE severity=?", (severity,))
    return _all(conn, "incidents")

@app.post("/incidents", status_code=201)
def create_incident(i: IncidentIn):
    from datetime import datetime
    conn = ensure_db()
    t = ai.triage(i.title, i.impact, i.users_affected)
    cur = conn.execute(
        "INSERT INTO incidents (title, category, impact, reporter, status, severity, users_affected, created_at)"
        " VALUES (?,?,?,?,?,?,?,?)",
        (i.title, i.category, i.impact, i.reporter, "Open", t["severity"],
         i.users_affected, datetime.now().isoformat(timespec="seconds")))
    conn.commit()
    row = row_to_dict(conn.execute("SELECT * FROM incidents WHERE id=?", (cur.lastrowid,)).fetchone())
    row["ai_triage"] = t
    return row

@app.get("/incidents/{incident_id}")
def get_incident(incident_id: int):
    conn = ensure_db()
    row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    if not row:
        return JSONResponse({"error": "incident not found"}, status_code=404)
    d = row_to_dict(row)
    d["sla"] = ai.sla_status(d["severity"], d["created_at"])
    return d

@app.patch("/incidents/{incident_id}")
def update_incident(incident_id: int, s: IncidentStatus):
    if s.status not in ("Open", "In Progress", "Resolved", "Closed"):
        return JSONResponse({"error": "invalid status"}, status_code=400)
    conn = ensure_db()
    conn.execute("UPDATE incidents SET status=? WHERE id=?", (s.status, incident_id))
    conn.commit()
    row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    return row_to_dict(row) or JSONResponse({"error": "incident not found"}, status_code=404)

@app.post("/incidents/{incident_id}/triage")
def triage_incident(incident_id: int):
    conn = ensure_db()
    row = conn.execute("SELECT * FROM incidents WHERE id=?", (incident_id,)).fetchone()
    if not row:
        return JSONResponse({"error": "incident not found"}, status_code=404)
    d = row_to_dict(row)
    return {"incident_id": incident_id, **ai.triage(d["title"], d["impact"], d["users_affected"])}

# --- Changes ---
@app.get("/changes")
def list_changes(status: str = ""):
    conn = ensure_db()
    return _all(conn, "changes", "WHERE status=?" if status else "", (status,) if status else ())

@app.post("/changes", status_code=201)
def create_change(c: ChangeIn):
    conn = ensure_db()
    risk = ai.change_risk(c.model_dump())
    cur = conn.execute(
        "INSERT INTO changes (title, type, systems_affected, rollback_plan, window, status, requested_by)"
        " VALUES (?,?,?,?,?,?,?)",
        (c.title, c.type, c.systems_affected, c.rollback_plan, c.window, "Pending", c.requested_by))
    conn.commit()
    row = row_to_dict(conn.execute("SELECT * FROM changes WHERE id=?", (cur.lastrowid,)).fetchone())
    row["ai_change_risk"] = risk
    return row

@app.post("/changes/{change_id}/approve")
def decide_change(change_id: int, d: ChangeDecision):
    if d.decision not in ("Approved", "Rejected"):
        return JSONResponse({"error": "decision must be Approved or Rejected"}, status_code=400)
    conn = ensure_db()
    conn.execute("UPDATE changes SET status=? WHERE id=?", (d.decision, change_id))
    conn.commit()
    row = conn.execute("SELECT * FROM changes WHERE id=?", (change_id,)).fetchone()
    return row_to_dict(row) or JSONResponse({"error": "change not found"}, status_code=404)

# --- Vendors / uptime / SLA ---
@app.get("/vendors")
def list_vendors():
    return _all(ensure_db(), "vendors")

@app.post("/vendors", status_code=201)
def create_vendor(v: VendorIn):
    conn = ensure_db()
    cur = conn.execute("INSERT INTO vendors (name, service, contact, contract_value_bdt, rating) VALUES (?,?,?,?,?)",
                       (v.name, v.service, v.contact, v.contract_value_bdt, v.rating))
    conn.commit()
    return row_to_dict(conn.execute("SELECT * FROM vendors WHERE id=?", (cur.lastrowid,)).fetchone())

@app.get("/uptime")
def uptime():
    conn = ensure_db()
    services = _all(conn, "uptime")
    overall = round(sum(s["uptime_pct"] for s in services) / len(services), 2) if services else 0
    return {"services": services, "overall_uptime_pct": overall, "target_pct": 99.9,
            "target_met": overall >= 99.9}

@app.get("/sla")
def sla():
    conn = ensure_db()
    out = []
    for inc in _all(conn, "incidents"):
        s = ai.sla_status(inc["severity"], inc["created_at"])
        out.append({"incident_id": inc["id"], "title": inc["title"], "severity": inc["severity"],
                    "status": inc["status"], **s})
    breached = sum(1 for x in out if x["status"] == "breached")
    return {"incidents": out, "total": len(out), "breached": breached,
            "compliance_pct": round(100 * (len(out) - breached) / len(out), 1) if out else 100.0,
            "sla_hours": SLA_HOURS}

@app.get("/ui/")
def ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "..", "static", "index.html"))
