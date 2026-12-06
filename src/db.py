"""SQLite storage for it-ops-ai. DB path read per call from ITOPS_DB env var."""
import os, sqlite3
from datetime import datetime, timedelta

def db_path():
    return os.getenv("ITOPS_DB", os.path.join(os.path.dirname(__file__), "..", "data", "itops.db"))

def connect():
    path = db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn

def _hours_ago(h):
    return (datetime.now() - timedelta(hours=h)).isoformat(timespec="seconds")

SEED_INCIDENTS = [
    # id, title, category, impact, reporter, status, severity, users, created_at
    (1, "Core switch down — head office offline", "Network", "All 120 users offline", "NOC Monitor", "In Progress", "P1", 120, None),
    (2, "VPN very slow for remote team", "Network", "Remote work degraded", "Shahriar Ahmed", "Open", "P2", 25, None),
    (3, "Finance printer not printing", "Hardware", "One department affected", "Fariha Rahman", "Open", "P4", 3, None),
    (4, "Outlook login failing for new joiners", "Software", "New joiners cannot access email", "HR Team", "In Progress", "P2", 8, None),
    (5, "UPS battery alarm in server room", "Hardware", "Risk to server uptime", "NOC Monitor", "Resolved", "P2", 120, None),
    (6, "Suspicious login attempts on firewall", "Security", "Possible brute-force attack", "SOC Alert", "Open", "P1", 120, None),
]
SEED_CHANGES = [
    # id, title, type, systems, rollback, window, status, requested_by
    (1, "Upgrade core firewall firmware", "Firewall", 4, "Rollback to previous firmware image", "Maintenance window", "Pending", "Muktadir Rahman"),
    (2, "ERP patch — asset module", "Software", 2, "Restore DB snapshot", "Maintenance window", "Approved", "Mehedi Hasan"),
    (3, "Replace server-room UPS batteries", "Hardware", 3, "Keep old batteries on standby", "Business hours", "Pending", "Muktadir Rahman"),
]
SEED_VENDORS = [
    (1, "TechServe BD", "Network hardware", "sales@techserve.example", 850000, 4.5),
    (2, "CloudLink ISP", "Internet & leased line", "support@cloudlink.example", 420000, 4.0),
    (3, "PowerSafe Ltd", "UPS & power", "care@powersafe.example", 310000, 4.8),
    (4, "SoftHub", "ERP licences", "hello@softhub.example", 1200000, 4.2),
]
SEED_UPTIME = [
    ("Core Network", 99.95), ("Internet / ISP", 99.90), ("Email (M365)", 99.99),
    ("ERP System", 99.85), ("VPN Gateway", 99.80),
]

def ensure_db():
    conn = connect()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS incidents
            (id INTEGER PRIMARY KEY, title TEXT, category TEXT, impact TEXT,
             reporter TEXT, status TEXT, severity TEXT, users_affected INTEGER, created_at TEXT);
        CREATE TABLE IF NOT EXISTS changes
            (id INTEGER PRIMARY KEY, title TEXT, type TEXT, systems_affected INTEGER,
             rollback_plan TEXT, window TEXT, status TEXT, requested_by TEXT);
        CREATE TABLE IF NOT EXISTS vendors
            (id INTEGER PRIMARY KEY, name TEXT, service TEXT, contact TEXT,
             contract_value_bdt INTEGER, rating REAL);
        CREATE TABLE IF NOT EXISTS uptime
            (service TEXT PRIMARY KEY, uptime_pct REAL);
    """)
    if conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0] == 0:
        rows = [(i[0], i[1], i[2], i[3], i[4], i[5], i[6], i[7], _hours_ago(h))
                for i, h in zip(SEED_INCIDENTS, (2, 5, 30, 10, 50, 1))]
        conn.executemany("INSERT INTO incidents VALUES (?,?,?,?,?,?,?,?,?)", rows)
        conn.executemany("INSERT INTO changes VALUES (?,?,?,?,?,?,?,?)", SEED_CHANGES)
        conn.executemany("INSERT INTO vendors VALUES (?,?,?,?,?,?)", SEED_VENDORS)
        conn.executemany("INSERT INTO uptime VALUES (?,?)", SEED_UPTIME)
    conn.commit()
    return conn

def row_to_dict(r):
    return dict(r) if r else None
