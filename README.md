# IT Ops AI 🛠️

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=flat-square&logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)
![CI](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white)

**IT Operations & DevOps Manager** — incident & change management, vendor tracking, uptime monitoring and SLA compliance, with AI triage and change-risk scoring.

Built from how I actually run IT operations at Astha IT: **250+ tickets a month, 120+ users, 99.9% uptime target**, CCNA / MikroTik networking, Jira-style incident & change workflows, and vendor management.

> AI here is a **transparent local heuristic** (keyword + impact triage, blast-radius change risk, SLA burn-down). No API key, no cloud bill. Set `OPENAI_API_KEY` in `.env` to plug a real LLM in later.

## Features

- **Incidents / tickets** — create, list (filter by `?status=&severity=`), update status; every new incident is **auto-triaged** to P1–P4 with reasons and SLA hours
- **AI incident triage** — `POST /incidents/{id}/triage`: outage / breach / down → P1 (4h SLA); degradation → P2 (8h); peripheral requests → P3/P4; scaled by users affected
- **Change management** — create changes with rollback plan; `POST /changes/{id}/approve` approves / rejects (approval workflow, not auto-apply)
- **AI change-risk score** — systems affected, missing rollback plan, high-risk type (Firewall / Core Network / Database), business-hours window → Low / Medium / High
- **Vendors** — track suppliers, services, contract value (BDT) and rating
- **Uptime monitor** — `GET /uptime`: per-service uptime vs the 99.9% target
- **SLA tracker** — `GET /sla`: per-incident burn-down, breached count and compliance %

## Architecture

```
Dashboard UI (/ui/) ──► FastAPI (src/main.py) ──► SQLite (data/itops.db)
                              │
                              ├─ src/ai.py — triage / change-risk / SLA (local heuristic)
                              └─ src/db.py — schema + seed (6 incidents, 3 changes, 4 vendors)
```

## Tech Stack

| Layer | Choice |
|---|---|
| API | Python 3.12, FastAPI, Pydantic |
| Data | SQLite (file `data/itops.db`, `ITOPS_DB` env override) |
| AI | Local heuristic rules (see `src/ai.py`) |
| DevOps | Dockerfile, docker-compose, GitHub Actions CI, pytest |

## Quickstart

```bash
git clone https://github.com/mkdprogramming/it-ops-ai.git
cd it-ops-ai
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
# Docs: http://localhost:8000/docs  •  Dashboard: http://localhost:8000/ui/
```

## Docker

```bash
docker compose up --build
# http://localhost:8000/docs
```

## API Endpoints

| Method | Endpoint | What it does |
|---|---|---|
| GET | `/health` | Health check |
| GET / POST | `/incidents` | List (filter `?status=&severity=`) / create (auto-triaged) |
| GET / PATCH | `/incidents/{id}` | Get (+ SLA) / update status |
| POST | `/incidents/{id}/triage` | AI triage: severity, score, SLA hours, reasons |
| GET / POST | `/changes` | List (filter `?status=`) / create (with AI risk score) |
| POST | `/changes/{id}/approve` | Approve / Reject a change |
| GET / POST | `/vendors` | List / add vendors |
| GET | `/uptime` | Per-service uptime vs 99.9% target |
| GET | `/sla` | SLA burn-down per incident + compliance % |
| GET | `/ui/` | Live dashboard HTML page |

### Example

```bash
curl -X POST localhost:8000/incidents -H 'Content-Type: application/json' \
  -d '{"title": "Internet down in branch office", "category": "Network", "impact": "Branch offline", "users_affected": 40}'
curl -X POST localhost:8000/changes/1/approve -H 'Content-Type: application/json' -d '{"decision": "Approved"}'
curl localhost:8000/sla
```

## Seed Data

- **6 incidents**: core switch down (P1), VPN slow (P2), printer (P4), Outlook login (P2), UPS alarm (P2, resolved), suspicious firewall logins (P1)
- **3 changes**: firewall firmware upgrade, ERP patch, UPS battery replacement
- **4 vendors**: network hardware, ISP, UPS & power, ERP licences — ৳2.78M in contracts
- **Uptime**: Core Network 99.95%, Internet 99.90%, Email 99.99%, ERP 99.85%, VPN 99.80%

## Project Structure

```
it-ops-ai/
├── src/
│   ├── main.py      # FastAPI app, all endpoints
│   ├── ai.py        # triage, change-risk, SLA (local heuristic)
│   └── db.py        # SQLite schema + seed data
├── static/index.html # Ops dashboard UI
├── tests/test_app.py
├── Dockerfile  docker-compose.yml  .github/workflows/ci.yml
└── README.md
```

## Roadmap

- [ ] PagerDuty-style alerting + on-call rotation
- [ ] Change calendar with conflict detection
- [ ] Real LLM triage summaries (optional `OPENAI_API_KEY`)
- [ ] Prometheus metrics + Grafana dashboard

## License

MIT — see [LICENSE](LICENSE).

---

Built by Md Muktadir Rahman — AI Software Engineer | DevOps
