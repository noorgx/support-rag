# Customer Support Assistant: Chat + RAG

Showcase project. Answers customer questions from a help center with citations, in the customer's language, on 3 channels. Every answer is scored; low scores and off-topic questions go to a person as a Zendesk ticket.

Help center used: 75 GitLab documentation pages (CC BY-SA 4.0), 1,071 chunks.

![Widget](docs/widget.png)

## Results (local GPU, eval/results.json)
72 hand-written questions: 64 in scope (46 English, 18 in Spanish, German, French, Portuguese, Arabic), 8 off-topic.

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
| Average answer score | 0.82 |
| Latency per answer | p50 1.8 s, p95 2.3 s |
| Search latency | ~19 ms |
| Ingest, 75 pages | 65 s; re-runs touch only changed pages |

## Screenshots
Widget on the local stack: qwen3.5:4b + qwen3-embedding:0.6b in Ollama, 75 pages, 1,071 chunks.

| English: cited answer | Spanish: answered in Spanish | Off-topic: handed to a person |
|---|---|---|
| ![English](docs/screenshots/01-answer-english.png) | ![Spanish](docs/screenshots/02-answer-spanish.png) | ![Off-topic](docs/screenshots/03-off-topic-handoff.png) |

Each answer shows its sources, the score it passed (0.89 and 0.75 here) and the time (about 2 s warm).

## How it works
- **Search:** Postgres 17 + pgvector. Keyword (any-word FTS) and vector (HNSW) top 30 each, fused with reciprocal rank fusion, top 5 to the writer.
- **Writer:** one local model, qwen3.5:4b (3.3 GB), told to answer only from numbered sources, cite each sentence [n], reply in the customer's language, or say NO_ANSWER. Claude and OpenAI adapters switch on with a key.
- **Score on every answer:** 0.4 relevance (best cosine) + 0.4 grounded (each sentence vs its cited sources) + 0.2 valid citations. Below 0.55, NO_ANSWER, or a request for a person: Zendesk ticket.
- **Channels:** web widget (Next.js 16), Slack Events API, WhatsApp Cloud API. Signatures checked, retries deduped by event id, replies sent in the background.
- **Handoff:** one Zendesk ticket per conversation with the transcript and the reason, message to the customer in their language.
- **Ops:** every message stored with score parts and latency (`/stats`), Prometheus `/metrics`, OpenTelemetry spans (Langfuse via OTLP).

## Stack
| Part | Tech |
|---|---|
| API | FastAPI, psycopg 3 pool, pgvector, lingua (language), OpenTelemetry, Prometheus |
| Models (Ollama, GPU) | qwen3.5:4b (answers), qwen3-embedding:0.6b (search), about 4 GB VRAM |
| Data | Postgres 17 + pgvector 0.8.7 |
| Widget | Next.js 16, React 19, Tailwind 4 |
| Tests | pytest unit + e2e on the compose stack with fake Zendesk/Slack/WhatsApp; CI runs a CPU embedder and the extractive writer |

## Run
```bash
docker compose --profile llm up -d
docker compose exec ollama ollama pull qwen3.5:4b
docker compose exec ollama ollama pull qwen3-embedding:0.6b
docker compose exec api python -m app.ingest /data/docs
docker compose exec api python eval/run_eval.py --answers           # writes eval/results.json
docker compose --profile web up -d widget                             # http://localhost:3000
```

## Cost
| Item | Monthly |
|---|---|
| Local / showcase (own GPU) | $0 per answer |
| Cloud GPU VM with a 16 GB card (e.g. L4), always on | ~$400 to $550 |
| Small CPU VM + hosted LLM at ~10k answers (~2k tokens each) | ~$40 VM + LLM per-token cost |

## Docs
- ADRs: [docs/adr](docs/adr) (retrieval, scoring, models, channels, observability)
- Diagrams (draw.io, 9 pages): [docs/diagrams](docs/diagrams)

## Owner todos
- Zendesk account + API token, Slack app (signing secret, bot token), Meta app for WhatsApp (app secret, token, phone id).
- Optional: Anthropic or OpenAI key to run `run_eval.py --answers --provider claude|openai` (billed).
