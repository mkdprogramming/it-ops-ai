"""Local-heuristic AI for IT operations: incident triage, change risk, SLA.

Transparent rules, no model calls. Set OPENAI_API_KEY to plug a real LLM in later.
"""
from datetime import datetime, timedelta

SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
P1_KEYWORDS = ("down", "outage", "unreachable", "breach", "ransomware", "data loss", "core switch", "internet down")
P2_KEYWORDS = ("slow", "vpn", "email not", "login fail", "degraded", "intermittent")
P3_KEYWORDS = ("printer", "mouse", "keyboard", "software install", "password reset", "monitor flicker")

def triage(title, description, users_affected):
    """Severity P1 (critical) -> P4 (low) from keywords + impact."""
    text = f"{title} {description}".lower()
    score, reasons = 0, []
    if any(k in text for k in P1_KEYWORDS):
        score += 50; reasons.append("Matches critical keywords (outage / down / breach)")
    elif any(k in text for k in P2_KEYWORDS):
        score += 30; reasons.append("Matches service-degradation keywords")
    elif any(k in text for k in P3_KEYWORDS):
        score += 10; reasons.append("Matches low-impact keywords (peripheral / request)")
    if users_affected >= 100:
        score += 30; reasons.append(f"{users_affected} users affected (whole site)")
    elif users_affected >= 20:
        score += 20; reasons.append(f"{users_affected} users affected")
    elif users_affected >= 5:
        score += 10; reasons.append(f"{users_affected} users affected")
    if "security" in text or "breach" in text:
        score += 20; reasons.append("Security impact")
    score = min(score, 100)
    severity = "P1" if score >= 60 else "P2" if score >= 35 else "P3" if score >= 15 else "P4"
    return {"severity": severity, "triage_score": score, "sla_hours": SLA_HOURS[severity],
            "reasons": reasons or ["No strong signals — default low severity"],
            "method": "local-heuristic: keyword + impact scoring"}

def change_risk(change):
    """Change-risk score 0-100: blast radius, rollback plan, timing, type."""
    score, reasons = 0, []
    affected = change.get("systems_affected", 1)
    if affected >= 5:
        score += 30; reasons.append(f"{affected} systems affected")
    elif affected >= 3:
        score += 20; reasons.append(f"{affected} systems affected")
    if not change.get("rollback_plan"):
        score += 25; reasons.append("No rollback plan")
    if change.get("type") in ("Core Network", "Firewall", "Database"):
        score += 20; reasons.append(f"High-risk change type: {change['type']}")
    if change.get("window") == "Business hours":
        score += 15; reasons.append("Planned during business hours")
    score = min(score, 100)
    level = "High" if score >= 60 else "Medium" if score >= 30 else "Low"
    return {"change_risk_score": score, "level": level, "reasons": reasons or ["Low-risk change"],
            "method": "local-heuristic"}

def sla_status(severity, created_at):
    """Within SLA / at risk (>75% of SLA used) / breached, from created time."""
    budget = SLA_HOURS.get(severity, 72)
    try:
        created = datetime.fromisoformat(created_at)
    except ValueError:
        return {"status": "unknown", "sla_hours": budget, "used_pct": None}
    used_hours = (datetime.now() - created).total_seconds() / 3600
    used_pct = round(100 * used_hours / budget, 1)
    status = "breached" if used_hours > budget else "at-risk" if used_pct >= 75 else "within-sla"
    return {"status": status, "sla_hours": budget, "used_hours": round(used_hours, 1),
            "used_pct": used_pct, "method": "local-heuristic"}
