# AEGIS SDLC — Multi-Agent Governance Platform

AEGIS (Autonomous Embedded Governance Intelligence System) is a multi-agent AI platform that embeds governance checkpoints directly into the software development lifecycle. Each domain has a specialist AI agent; a central Product Agent orchestrates them and synthesises cross-domain guidance.

## Architecture

```
Actor (UX Researcher / BA / Architect / Developer / DevOps)
    │
    ▼
Product Agent  ←──── Internal Agents (parallel pre-analysis, all 6 domains)
    │
    ├─► EA Agent          (Enterprise Architecture — ADRs, tech stack, integration)
    ├─► Security Agent    (Cybersecurity — threat model, SAST, secrets, controls)
    ├─► Data Agent        (Data & Privacy — GDPR/CCPA, PII, retention, consent)
    ├─► UX Agent          (UX & Design — WCAG, design system, accessibility)
    ├─► SRE Agent         (Reliability Engineering — SLOs, runbooks, DR)
    └─► Audit Agent       (Compliance & Audit — SOC 2, ISO 27001, waivers)
         │
         ▼
    Standards Knowledge Graph (SKG)  — policies, controls, regulatory standards
    Product Knowledge Graph (PKG)    — requirements, ADRs, evidence, approvals, incidents
         │
         ▼
    SDLC Gates: Requirements → Design → Development → Testing → Release
```

### Key Components

| Component | Purpose |
|-----------|---------|
| **Standards Knowledge Graph (SKG)** | Encodes governance standards, policies, and controls per domain |
| **Product Knowledge Graph (PKG)** | Persists requirements, design decisions, artifacts, control evidence, approvals, incidents, and waivers |
| **Internal Agents** | 6 specialist agents running in parallel to pre-analyse every query and flag risks before the actor sees a response |
| **Domain Agents** | User-facing governance specialists; each evaluates requests against their domain's SKG, records evidence in the PKG, and requests approvals |
| **Product Agent** | Central coordinator: runs internal analysis, orchestrates domain agents via tool use, produces a cross-domain synthesis |
| **SDLC Gates** | 5 formal checkpoints that evaluate PKG state against required controls and approvals before stage progression |

## Setup

```bash
cd aegis_sdlc
pip install -r requirements.txt
export GROQ_API_KEY=gsk_...
python main.py
```

Requires a [Groq](https://console.groq.com) API key (free tier works).

## Usage

The CLI presents a menu:

1. **Governance session** — Full Product Agent session. The agent runs internal pre-analysis, routes to relevant domain specialists, logs findings in the PKG, and synthesises a cross-domain governance response.
2. **Consult domain agent** — Direct query to a single domain specialist.
3. **SDLC gate check** — Evaluate all 5 pipeline gates against current PKG evidence.
4. **Production readiness** — AI-generated report assessing overall release readiness.
5. **Dashboard** — PKG summary + gate status + pending approvals at a glance.
6. **PKG detail** — Browse any PKG category (requirements, incidents, evidence, etc.).
7. **Standards (SKG)** — Browse governance standards and controls by domain.

## Domains & Controls

| Domain | Agent | Sample Controls |
|--------|-------|----------------|
| Enterprise Architecture | EA Agent | EA-001 Architecture Review, EA-002 ADR Required, EA-003 Tech Debt |
| Cybersecurity | Security Agent | SEC-001 Threat Model, SEC-002 SAST, SEC-003 DAST, SEC-004 Secrets |
| Data & Privacy | Data Agent | DATA-001 PII Classification, DATA-002 Retention, DATA-003 Consent, DATA-004 DPIA |
| UX & Design | UX Agent | UX-001 Accessibility Audit, UX-002 Design Review, UX-003 WCAG AA, UX-004 Responsive |
| Reliability Engineering | SRE Agent | SRE-001 SLO Definition, SRE-002 Load Test, SRE-003 Runbook |
| Compliance & Audit | Audit Agent | AUD-001 Change Record, AUD-002 Audit Trail, AUD-003 Risk Register |

## SDLC Gates

| Gate | Key Requirements |
|------|-----------------|
| Requirements | ≥1 requirement, DATA-001/004, UX-001 evidenced |
| Design | ADRs, threat model artifact, EA-001/002, SEC-001, architecture approval |
| Development | SAST + secrets scan evidence (SEC-001/002/004), EA-003 |
| Testing | Test results, WCAG audit, performance targets (UX-003/004, SRE-001/002) |
| Release | All 17 controls satisfied, architecture + production_readiness approvals |

## Project Structure

```
aegis_sdlc/
├── main.py                        # CLI entry point
├── config.py                      # Groq client, model, actors, domains
├── skg.py                         # Standards Knowledge Graph
├── pkg.py                         # Product Knowledge Graph (JSON persistence)
├── requirements.txt
├── agents/
│   ├── internal_agents.py         # Parallel pre-analysis across all 6 domains
│   ├── domain_agents.py           # 6 specialist domain governance agents
│   └── product_agent.py           # Central coordinator and synthesiser
├── workflows/
│   └── sdlc_gate.py               # 5 SDLC pipeline gate evaluators
├── ui/
│   └── console.py                 # Rich terminal UI components
└── aegis_data/
    └── skg.json                   # Standards knowledge (seeded on first run)
```

## Design Notes

- **Groq streaming + tool use** — Groq garbles tool names when streaming and tools are both active. The fix used throughout: never stream when `tools=` is set; re-issue the final message without tools using `stream=True` for a live feel.
- **Parallel internal agents** — `ThreadPoolExecutor` runs all 6 internal agents simultaneously, respecting Groq's rate limits via `max_workers=3`.
- **PKG persistence** — JSON file at `aegis_data/pkg.json` (gitignored). Reset it to start a fresh product.
- **Risk inference** — Domain agent responses are keyword-scanned to infer a risk level (critical/high/medium/low/info) displayed in the panel border colour.
