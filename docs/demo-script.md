# ShadowTrace Live Demo Scenario, Video Plan & Technical Limitations

## Repeatable Live Demo Scenario (Wave 1 → Feedback → Wave 2)

1. **Public Showcase (`/`)**:
   - Present the cyberpunk landing page, 3D Cyber Guardian, interactive Threat Globe, and live subsystem indicators.
2. **Authentication (`/login`)**:
   - Sign in (or bootstrap the initial SOC Administrator).
3. **Wave 1 Ingestion & Detection (`/app/events`)**:
   - Click **Load Synthetic Wave 1** (`18` synthetic events).
   - Click **Run Detection** — observe benign accounts (`alice.chen`, `david.patel`, normal London→Paris travel `elena.k`) remain clean, while `maya.sharma` (brute-force + Tor IP `185.220.101.42` + `dev-unknown-404` + MFA enroll) and `rahul.verma` (Hyderabad→Moscow impossible travel + `vault-prod-secrets`) trigger explainable alerts.
4. **Investigation 1 & Analyst Feedback (`/app/investigations`)**:
   - Start an investigation for `maya.sharma`. Show **0 recalled memories** initially.
   - Enter analyst rationale and click **Mark Suspicious** → confirm in the modal.
   - Show that the verdict is retained into **Hindsight** (`memory_references` shows `synced`).
5. **Wave 2 Ingestion & Cross-Investigation Recall (`/app/events` → `/app/investigations`)**:
   - Return to `/app/events` and click **Load Synthetic Wave 2** (`vikram.rao` targeted from `185.220.101.42` and `dev-unknown-404`).
   - Start an investigation on `vikram.rao`.
   - **Key Hackathon Proof:** Wave 2 automatically recalls the Wave 1 `maya.sharma` compromise from Hindsight, passes it into the Cyber LLM reasoning packet, and surfaces the cross-incident link!
6. **Threat Graph, Memory Evolution & AI Workspace**:
   - Open `/app/threat-graph` → click **Rebuild Correlation** to inspect `CLUSTER-001` linking `maya.sharma`, `rahul.verma`, and `vikram.rao`.
   - Open `/app/memory` → inspect the learning timeline, run **Hindsight Reflect**, and demonstrate analyst supersession.
   - Open `/app/ai-workspace` → ask *"Have we seen this device or IP before?"* scoped to `vikram.rao`.
7. **Case Management, Reports & System Health**:
   - Open `/app/cases` → create a critical case attaching both investigations, attach evidence, and audit the timeline.
   - Open `/app/reports` → export a clean, printable Investigation PDF.
   - Open `/app/health` → show live PostgreSQL, Backend, Hindsight, and LLM telemetry.

---

## Demonstration Video Plan (~3 Minutes)

| Timestamp | Segment | Visual Focus |
|---|---|---|
| `0:00 – 0:25` | Problem & Identity | Landing page hero + tagline + hybrid architecture diagram |
| `0:25 – 1:05` | Wave 1 Detection | Event Explorer upload + deterministic scoring (`maya.sharma` vs benign `elena.k`) |
| `1:05 – 1:45` | Analyst Feedback & Hindsight Retain | Investigation 1 verdict modal + Memory Evolution provenance entry |
| `1:45 – 2:30` | Wave 2 Recall & Evolution | Wave 2 `vikram.rao` automatically recalling Wave 1 context + Threat Graph cluster + AI Workspace |
| `2:30 – 3:00` | Case, PDF Report & Closing | Case audit history, clean PDF export, and System Health probes |

---

## Technical Limitations & Known Issues

1. **External API Keys Required for Live Generative Synthesis:**
   - Running `hindsight-embed` fact extraction and Cyber LLM natural-language reasoning requires configuring a valid LLM key (e.g., Groq API key) in `.env` and `hindsight-embed profile create`. When unconfigured, ShadowTrace operates cleanly in deterministic fallback mode.
2. **Hardware Constraints on 8 GB RAM Laptops:**
   - Running heavy local 7B+ parameter models alongside PostgreSQL, FastAPI, and Vite on an 8 GB RAM / integrated-GPU system is not recommended; Groq inference + `hindsight-embed` is the recommended configuration.
3. **In-Memory Rate Limiter Scope:**
   - The current sliding-window rate limiter in `app/core/rate_limit.py` is process-local (suitable for single-node local/demo deployments; multi-worker production deployments should swap in Redis).
4. **Synthetic Demonstration Datasets:**
   - All included datasets (`data/sample/*.csv`, `*.json`) are synthetic demonstration fixtures and do not represent real production identities or organizations.
5. **External Hackathon Deliverables:**
   - Downloading and using **Band AI desktop** and recording/uploading the final **demonstration video** are manual user steps performed outside this codebase.
