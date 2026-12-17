# Customer Support Assistant: Chat + RAG on a help center

Showcase project. Answers customer questions from a help center with citations, in the customer's language, on 3 channels.

- **Answers with citations:** hybrid search (keyword + vector) over 75 GitLab documentation pages (CC BY-SA 4.0), 1,071 chunks.
- **Scored:** every answer is scored; low scores and off-topic questions go to a person as a Zendesk ticket.
- **Channels:** web widget, Slack, WhatsApp.
- **Languages:** answers in the customer's language.

![Widget](docs/widget.png)

## Results

Local GPU, `eval/results.json`. 72 hand-written questions: 64 in scope (46 English, 18 in Spanish, German, French, Portuguese, Arabic), 8 off-topic.

| Search mode | Right page 1st | Right page in top 5 | MRR@10 |
|---|---|---|---|
| Keyword (Postgres FTS) | 0.47 | 0.72 | 0.57 |
| Vector (qwen3-embedding 0.6B) | 0.59 | 0.94 | 0.74 |
| **Hybrid (RRF)** | **0.83** | **0.92** | **0.87** |

| Answers (qwen3.5:4b, Ollama, RTX 5060 Ti) | Result |
|---|---|
| In-scope questions answered | 95.3% (61/64) |
| Correct page cited, when answered | 93.4% |
| Non-English questions answered | 17/18 |
| Off-topic handed to a person | 7/8 (missed: "Jira with Bitbucket", near a real topic) |
| Average answer score | 0.81 |
| Latency per answer (warm) | p50 2.2 s, p95 2.7 s (first build: 1.8 s, 2.3 s) |
| Search latency | ~19 ms |
| Ingest, 75 pages | 21.5 s to 1,071 chunks (first build: 65 s); re-runs touch only changed pages |

## What testing found

1. **Hybrid search beat both single modes on first-page hits:** 0.83 right page first, against 0.47 keyword and 0.59 vector.
2. **One off-topic question slipped through:** "Jira with Bitbucket", close to a real topic.
3. **A cold model hurts the first run, not the answers:** rerun 2026-12-18 right after start: answered 92.2%, p95 7.1 s. Warm rerun: 95.3% and p95 2.7 s, same retrieval scores to two decimals.
4. **Git Bash rewrites container paths:** `exec api python -m app.ingest /data/docs` from Git Bash ingested 0 pages (path became a Windows path). Run it with `MSYS_NO_PATHCONV=1` on Windows; noted in Run it.

## How it works

- **Search:** Postgres 17 + pgvector. Keyword (any-word FTS) and vector (HNSW) top 30 each, fused with reciprocal rank fusion, top 5 to the writer.
- **Writer:** one local model, qwen3.5:4b (3.3 GB), told to answer only from numbered sources, cite each sentence [n], reply in the customer's language, or say NO_ANSWER. Claude and OpenAI adapters switch on with a key.
- **Score on every answer:** 0.4 relevance (best cosine) + 0.4 grounded (each sentence vs its cited sources) + 0.2 valid citations. Below 0.55, NO_ANSWER, or a request for a person: Zendesk ticket.
- **Channels:** web widget (Next.js 16), Slack Events API, WhatsApp Cloud API. Signatures checked, retries deduped by event id, replies sent in the background.
- **Handoff:** one Zendesk ticket per conversation with the transcript and the reason, message to the customer in their language.
- **Ops:** every message stored with score parts and latency (`/stats`), Prometheus `/metrics`, OpenTelemetry spans (Langfuse via OTLP).

| Part | Tech |
|---|---|
| API | FastAPI, psycopg 3 pool, pgvector, lingua (language), OpenTelemetry, Prometheus |
| Models (Ollama, GPU) | qwen3.5:4b (answers), qwen3-embedding:0.6b (search), about 4 GB VRAM |
| Data | Postgres 17 + pgvector 0.8.7 |
| Widget | Next.js 16, React 19, Tailwind 4 |
| Tests | pytest unit + e2e on the compose stack with fake Zendesk/Slack/WhatsApp; CI runs a CPU embedder and the extractive writer |

## Screenshots

Widget on the local stack: qwen3.5:4b + qwen3-embedding:0.6b in Ollama, 75 pages, 1,071 chunks. Each answer shows its sources, the score it passed (0.89 and 0.75 here) and the time (about 2 s warm).

<!-- gallery:screenshots:start -->
4 screenshots from local runs (showcase, not client data).

<table>
<tr><td width="50%" valign="top"><a href="docs/screenshots/01-answer-english.png"><img src="docs/screenshots/01-answer-english.png" alt="English: cited answer, with sources, score and time"></a><br><sub>English: cited answer, with sources, score and time</sub></td><td width="50%" valign="top"><a href="docs/screenshots/02-answer-spanish.png"><img src="docs/screenshots/02-answer-spanish.png" alt="Spanish: answered in Spanish"></a><br><sub>Spanish: answered in Spanish</sub></td></tr>
<tr><td width="50%" valign="top"><a href="docs/screenshots/03-off-topic-handoff.png"><img src="docs/screenshots/03-off-topic-handoff.png" alt="Off-topic: handed to a person"></a><br><sub>Off-topic: handed to a person</sub></td><td width="50%" valign="top"><a href="docs/screenshots/04-eval-run.png"><img src="docs/screenshots/04-eval-run.png" alt="Fresh eval 2026-12-18: hybrid search 0.83 right page first; 95.3% answered, 93.4% cited, 7/8 off-topic handed off; p95 2.7 s warm"></a><br><sub>Fresh eval 2026-12-18: hybrid search 0.83 right page first; 95.3% answered, 93.4% cited, 7/8 off-topic handed off; p95 2.7 s warm</sub></td></tr>
</table>
<!-- gallery:screenshots:end -->

## Architecture

<!-- gallery:architecture:start -->
Nine draw.io diagrams; source in `docs/diagrams/architecture.drawio`. Click for full size.

<table>
<tr><td width="33%" valign="top"><a href="docs/diagrams/1-context.png"><img src="docs/diagrams/1-context.png" alt="1. System context"></a><br><sub>1. System context</sub></td><td width="33%" valign="top"><a href="docs/diagrams/2-containers.png"><img src="docs/diagrams/2-containers.png" alt="2. Containers"></a><br><sub>2. Containers</sub></td><td width="33%" valign="top"><a href="docs/diagrams/3-deployment.png"><img src="docs/diagrams/3-deployment.png" alt="3. Deployment"></a><br><sub>3. Deployment</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/4-data-flow.png"><img src="docs/diagrams/4-data-flow.png" alt="4. Data flow"></a><br><sub>4. Data flow</sub></td><td width="33%" valign="top"><a href="docs/diagrams/5-sequence.png"><img src="docs/diagrams/5-sequence.png" alt="5. Sequence"></a><br><sub>5. Sequence</sub></td><td width="33%" valign="top"><a href="docs/diagrams/6-use-cases.png"><img src="docs/diagrams/6-use-cases.png" alt="6. Use cases"></a><br><sub>6. Use cases</sub></td></tr>
<tr><td width="33%" valign="top"><a href="docs/diagrams/7-modules.png"><img src="docs/diagrams/7-modules.png" alt="7. Modules"></a><br><sub>7. Modules</sub></td><td width="33%" valign="top"><a href="docs/diagrams/8-data-model.png"><img src="docs/diagrams/8-data-model.png" alt="8. ERD"></a><br><sub>8. ERD</sub></td><td width="33%" valign="top"><a href="docs/diagrams/9-state-machines.png"><img src="docs/diagrams/9-state-machines.png" alt="9. State machine"></a><br><sub>9. State machine</sub></td></tr>
</table>
<!-- gallery:architecture:end -->

## Run it

```bash
sh scripts/fetch_docs.sh                  # 7 GitLab doc sections (CC BY-SA 4.0) into data/docs
docker compose --profile llm up -d
docker compose exec ollama ollama pull qwen3.5:4b
docker compose exec ollama ollama pull qwen3-embedding:0.6b
docker compose exec api python -m app.ingest /data/docs      # Git Bash on Windows: prefix MSYS_NO_PATHCONV=1
docker compose exec api python eval/run_eval.py --answers           # writes eval/results.json
docker compose --profile web up -d widget                             # http://localhost:3000
```

## Cloud version

No cloud deployment. Cost estimate:

| Item | Monthly |
|---|---|
| Local / showcase (own GPU) | $0 per answer |
| Cloud GPU VM with a 16 GB card (e.g. L4), always on | ~$400 to $550 |
| Small CPU VM + hosted LLM at ~10k answers (~2k tokens each) | ~$40 VM + LLM per-token cost |

## Decisions

<!-- gallery:decisions:start -->
- [1. Hybrid retrieval in Postgres: full-text + pgvector, fused with RRF](docs/adr/0001-hybrid-retrieval.md)
- [2. Every answer is scored by checks we can measure](docs/adr/0002-measured-checks-not-self-confidence.md)
- [3. Answer writers: local open model by default, hosted APIs behind a key](docs/adr/0003-providers.md)
- [4. Channels and handoff](docs/adr/0004-channels-and-handoff.md)
- [5. Observability: per-message records, Prometheus, OpenTelemetry to Langfuse](docs/adr/0005-observability.md)
<!-- gallery:decisions:end -->

## Limits

- Needs accounts, not set up here: Zendesk account + API token, Slack app (signing secret, bot token), Meta app for WhatsApp (app secret, token, phone id).
- Optional: Anthropic or OpenAI key to run `run_eval.py --answers --provider claude|openai` (billed).
