# ShadowTrace Architecture

## End-to-End Intelligence Pipeline

```mermaid
flowchart TD
    A["CSV / JSON Security Events"] --> B["Ingestion & Normalization (SHA-256 Dedup)"]
    B --> C[("PostgreSQL 16 (Entities & Events)")]
    C --> D["Deterministic Identity Detection Engine"]
    D --> E["Explainable Risk Score & Confidence"]
    E --> F["Hindsight Memory Recall (TEMPR)"]
    C --> G["Cross-Incident Correlation Engine"]
    F --> H["Compact Evidence Packet (<UNTRUSTED_EVIDENCE_DATA>)"]
    G --> H
    E --> H
    H --> I["Cyber LLM Adapter (Groq / Ollama / Fallback)"]
    I --> J["Investigation Workspace (Facts vs Hypotheses)"]
    J --> K{"Analyst Confirmation Modal"}
    K -->|"Confirmed / False Positive"| L["Hindsight Retain + Provenance DB"]
    L -->|"Informs Future Waves"| F
```

## Architectural Separation

1. **PostgreSQL 16 (Relational Operational Truth):**
   - Stores `users`, `roles`, `user_sessions`, `audit_logs`, `imported_datasets`, `accounts`, `devices`, `ip_addresses`, `resources`, `security_events`, `alerts`, `investigations`, `investigation_findings`, `analyst_feedback`, `cases`, `evidence_items`, `incident_relationships`, `model_executions`, `app_settings`, and `memory_references`.
2. **Hindsight (`hindsight-client` / `hindsight-embed`):**
   - Dedicated persistent agent memory across 3 isolated banks: `shadowtrace-incidents`, `shadowtrace-entities`, and `shadowtrace-feedback`.
   - Tracks memory provenance in PostgreSQL (`memory_references`) including `pending_retry` queuing if the Hindsight daemon is temporarily offline.
3. **Resilience Guarantees:**
   - **No LLM per log line:** Ingestion and deterministic detection never call an LLM.
   - **Graceful Degradation:** If LLM or Hindsight is offline, deterministic detection, scoring, correlation, case management, and PDF reporting continue operating without fabricating AI or memory output.
