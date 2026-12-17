# SHADOWTRACE

> **EVERY THREAT LEAVES A TRACE.**
> **EVERY INVESTIGATION MAKES US SMARTER.**

**ShadowTrace** is an AI-powered cybersecurity investigation and persistent threat intelligence platform built for **Hack with Hyderabad 4.0** (*AI Agents that Learn Using Hindsight*).

It combines **deterministic identity detection**, **explainable risk scoring**, **PostgreSQL operational persistence**, **Hindsight persistent agent memory** (`hindsight-client` / `hindsight-embed`), **cross-incident entity correlation**, and a **provider-independent Cyber LLM reasoning layer** inside a futuristic 3D cyberpunk SOC web application.

---

## Core Capabilities

1. **Cinematic Public Experience & 10-Module SOC Console:**
   - Public landing page featuring bespoke 3D Cyber Guardian, Cyber Shield, and Neural Memory Core visuals plus an interactive Three.js / React Three Fiber Holographic Threat Globe (with SVG fallback and `prefers-reduced-motion` support).
   - Authenticated SOC modules: Overview Dashboard, Security Event Explorer, Investigation Workspace, Threat Intelligence Graph (`@xyflow/react`), Memory Evolution Lab, Case Management, AI Investigation Workspace, Reports, System Health, and Settings.
2. **Event Ingestion & Normalization (`CSV` / `JSON`):**
   - Validates schemas, normalizes UTC timestamps and IPs, extracts `accounts`, `devices`, `ip_addresses`, and `resources`, reports invalid rows, and deduplicates using canonical SHA-256 hashes.
   - Includes clearly labeled **synthetic multi-wave demonstration datasets** in `data/sample/`.
3. **Deterministic Identity Detection & Explainable Scoring:**
   - Evaluates repeated failed logins, impossible travel (Haversine velocity), unfamiliar/unmanaged devices, unusual login locations / VPN / Tor indicators, sensitive resource access / MFA tampering, repeated access failures, and multi-signal bursts.
   - Separates deterministic `risk_score` (0–100) and `evidence_confidence` (0–1) from `analyst_verdict` — never inventing risk scores via an LLM.
4. **Hindsight Persistent Memory (`retain`, `recall`, `reflect`):**
   - Integrated via the official `hindsight-client` SDK across isolated banks (`shadowtrace-incidents`, `shadowtrace-entities`, `shadowtrace-feedback`) and 10 provenance-tracked categories (`memory_references` table).
   - Retains distilled analyst-confirmed outcomes, recalls cross-day infrastructure/entity history during new investigations, supports `reflect()` synthesis, and permits analyst supersession/corrections.
5. **Cross-Incident Correlation & Interactive Threat Graph:**
   - Connects shared attacker IPs, unmanaged devices, sensitive targets, and repeated rule sequences into verifiable `IncidentCluster` groups backed by event/alert IDs.
6. **Provider-Independent Cyber LLM & Prompt-Injection Defense:**
   - Supports Groq, Ollama, OpenAI-compatible local servers, or `none` (deterministic-only fallback).
   - Budgets evidence packets, isolates untrusted log text inside `<UNTRUSTED_EVIDENCE_DATA>` delimiters, validates structured JSON outputs, strips hallucinated references, and handles HTTP `429`/timeouts cleanly.
7. **Case Management, Audit Trail & PDF Reports:**
   - Full `CASE-YYYY-NNNN` lifecycle with immutable `audit_logs` and clean printable ReportLab PDF exports separating Observed Facts, Deterministic Detection, Hindsight Memories, AI Hypotheses, and Analyst Findings.

---

## Repository Structure

```text
shadowtrace/
├── .env.example
├── data/sample/                    # Synthetic multi-wave CSV/JSON datasets + notice
├── docs/
│   ├── architecture.md             # System & intelligence pipeline diagrams
│   ├── hindsight-integration.md    # Official SDK & hindsight-embed setup
│   ├── installation-windows.md     # Verified Windows install & troubleshooting
│   └── demo-script.md              # Live demo scenario, video plan & limitations
├── scripts/
│   ├── setup_windows.ps1           # Local environment & DB migration setup
│   └── check_health.ps1            # Live backend/Postgres/Hindsight health probe
├── backend/                        # FastAPI, SQLAlchemy async, Alembic, Pytest
└── frontend/                       # React 18, TypeScript, Vite, Tailwind, R3F, React Flow, Recharts
```

---

## Quickstart (Windows)

See [docs/installation-windows.md](docs/installation-windows.md) for complete setup instructions and troubleshooting.

```powershell
# 1. Run automated Windows setup (creates .env if missing, installs deps, runs Alembic migrations)
.\scripts\setup_windows.ps1

# 2. (Optional) Start local Hindsight daemon for live memory recall/retain
.\backend\.venv\Scripts\hindsight-embed.exe daemon start

# 3. Start Backend (Terminal 1)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 4. Start Frontend (Terminal 2)
cd frontend
npm run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` and click **Login / Launch Platform** to bootstrap your initial Administrator account on first run.

---

## Verification & Test Commands

```powershell
# Backend unit, integration, security, and 14-step E2E suite (PostgreSQL shadowtrace_test)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend component & UI suite
cd frontend
npm test

# Frontend TypeScript & production bundle check
npm run build

# Live health check
.\scripts\check_health.ps1
```

---

## Known Limitations & Hackathon Checklist

See [docs/demo-script.md](docs/demo-script.md#technical-limitations--known-issues) for detailed technical limitations, external credential prerequisites (Hindsight LLM key / optional Groq key), and Hackathon submission items (demo video recording and Band AI desktop usage).
