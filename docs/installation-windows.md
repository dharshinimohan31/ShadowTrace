# Windows Installation & Troubleshooting Guide

## Prerequisites
- **Windows 10 / 11 (x64)**
- **Python 3.12** (`python --version`)
- **Node.js 20+ & npm** (`node --version`)
- **PostgreSQL 16** running on `localhost:5432`

---

## Step-by-Step Setup

### 1. Provision PostgreSQL Databases
Using `psql` (adjust superuser password as configured during PostgreSQL installation):
```powershell
psql -h localhost -U postgres -d postgres -c "CREATE ROLE shadowtrace WITH LOGIN PASSWORD 'shadowtrace_dev';"
psql -h localhost -U postgres -d postgres -c "CREATE DATABASE shadowtrace OWNER shadowtrace;"
psql -h localhost -U postgres -d postgres -c "CREATE DATABASE shadowtrace_test OWNER shadowtrace;"
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` (and `backend/.env`):
```powershell
Copy-Item .env.example .env
Copy-Item .env.example backend\.env
```
Update `SECRET_KEY` (at least 32 random hex characters) and your `DATABASE_URL` / `DATABASE_SYNC_URL` password.

### 3. Install Backend Dependencies & Apply Migrations
```powershell
python -m venv backend\.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
.\.venv\Scripts\alembic.exe upgrade head
```

### 4. Configure Local `hindsight-embed` (Persistent Memory)
`hindsight-embed` requires an LLM provider key to extract entities and observations inside its local daemon (`localhost:8888`):
```powershell
.\backend\.venv\Scripts\hindsight-embed.exe profile create shadowtrace --port 8888 --env HINDSIGHT_API_LLM_PROVIDER=groq --env HINDSIGHT_API_LLM_API_KEY=<YOUR_GROQ_API_KEY>
.\backend\.venv\Scripts\hindsight-embed.exe profile set-active shadowtrace
.\backend\.venv\Scripts\hindsight-embed.exe daemon start
```
*(To use Hindsight Cloud instead, set `HINDSIGHT_MODE=cloud`, `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io`, and `HINDSIGHT_API_KEY=hsk_...` in `.env`.)*

### 5. Configure Optional Cyber LLM Provider
- **Groq (Recommended for 8 GB RAM machines):**
  ```env
  LLM_PROVIDER=groq
  LLM_MODEL=llama-3.3-70b-versatile
  LLM_API_KEY=<YOUR_GROQ_API_KEY>
  ```
- **Deterministic-only mode (no external key required):** leave `LLM_PROVIDER=none`.

### 6. Install Frontend Dependencies & Run
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1 --port 5173
```

---

## Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `Hindsight endpoint unreachable (ConnectError)` on `/health` | `hindsight-embed` daemon not started or auto-slept after 5 min idle | Run `.\backend\.venv\Scripts\hindsight-embed.exe daemon start`, then click **Sync Pending Retentions** in Memory Evolution Lab. |
| `alembic` fails with `database "shadowtrace" does not exist` | PostgreSQL database not yet created | Run the `CREATE DATABASE shadowtrace OWNER shadowtrace;` command in Step 1. |
| `401 Invalid or expired authentication token` after restart | `SECRET_KEY` changed or session expired | Re-login at `/login`. |
| First-run login screen shows Admin Bootstrap form | PostgreSQL `users` table is empty | Complete the one-time Administrator setup form; subsequent runs show standard login. |
