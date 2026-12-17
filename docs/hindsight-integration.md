# ShadowTrace Hindsight Persistent Memory Integration

ShadowTrace integrates the official **Hindsight** Python SDK (`hindsight-client>=1.3.0`) as its persistent agent memory engine — never substituting chat history tables or simulated mock panels.

## Memory Banks
Configured via `HINDSIGHT_BANK_PREFIX` (default: `shadowtrace`):
1. `shadowtrace-incidents`: Incident summaries, compromise patterns, and resolutions.
2. `shadowtrace-entities`: Behavioral baselines for accounts, devices, IPs, locations, and resources.
3. `shadowtrace-feedback`: Analyst verdicts, false-positive rationales, and supersessions.

## Supported Memory Categories (Provenance-Tracked)
`incident`, `account`, `device`, `ip_location`, `behaviour`, `investigation`, `analyst_feedback`, `resolution`, `false_positive`, `relationship`.

Every retained or recalled Hindsight fact is recorded in PostgreSQL (`memory_references`) with `hindsight_bank_id`, `hindsight_fact_id`, `memory_category`, `memory_type`, `occurred_start`, `relevance_score`, `influence_note`, and `retention_status` (`synced` | `pending_retry` | `superseded`).

## Running `hindsight-embed` Locally on Windows
`hindsight-embed` (`1.3.2`) is installed in `backend/.venv`. To launch the local Hindsight daemon on `http://localhost:8888`:

1. Create a profile with your preferred LLM provider for Hindsight's internal fact extraction (e.g., Groq or OpenAI):
   ```powershell
   .\backend\.venv\Scripts\hindsight-embed.exe profile create shadowtrace --port 8888 --env HINDSIGHT_API_LLM_PROVIDER=groq --env HINDSIGHT_API_LLM_API_KEY=<YOUR_GROQ_KEY>
   .\backend\.venv\Scripts\hindsight-embed.exe profile set-active shadowtrace
   .\backend\.venv\Scripts\hindsight-embed.exe daemon start
   ```
2. Verify ShadowTrace's live probe at `GET /api/v1/memory/status` or `GET /api/v1/health`.
3. If `hindsight-embed` daemon is offline, ShadowTrace honestly marks Hindsight `unavailable`, queues pending retentions locally in `memory_references` (`pending_retry`), and syncs them via `POST /api/v1/memory/retry-pending` once the daemon is started.
