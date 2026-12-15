import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

from . import retrieval, service
from .channels.routes import router as channels
from .db import conn, migrate

ANSWERS = Counter("support_replies_total", "Replies by decision", ["channel", "decision"])
LATENCY = Histogram("support_reply_seconds", "Time to reply", ["channel"], buckets=(0.25, 0.5, 1, 2, 4, 8, 16, 32))


@asynccontextmanager
async def lifespan(app: FastAPI):
    migrate()
    yield


app = FastAPI(title="Support RAG", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(channels)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    conversation_id: str | None = None


class SearchIn(BaseModel):
    q: str = Field(min_length=1, max_length=500)
    mode: str = Field("hybrid_rerank", pattern="^(keyword|vector|hybrid|hybrid_rerank)$")
    k: int = Field(5, ge=1, le=20)


@app.get("/healthz")
def healthz():
    with conn() as c:
        n = c.execute("select count(*) from chunks").fetchone()[0]
    return {"ok": True, "chunks": n}


@app.post("/chat")
def chat(body: ChatIn):
    t = time.perf_counter()
    r = service.handle(body.message, "web", conversation_id=body.conversation_id)
    ANSWERS.labels("web", r.decision).inc()
    LATENCY.labels("web").observe(time.perf_counter() - t)
    return service.as_dict(r)


@app.post("/search")
def search(body: SearchIn):
    return [{"doc": h.doc_id, "title": h.title, "heading": h.heading, "url": h.url, "relevance": h.relevance, "ranks": h.ranks}
            for h in retrieval.search(body.q, body.mode, body.k)]


@app.get("/stats")
def stats():
    with conn() as c:
        rows = c.execute("""select coalesce(decision,'-'), count(*), round(avg(score)::numeric,3), percentile_cont(0.5) within group (order by latency_ms),
                            percentile_cont(0.95) within group (order by latency_ms) from messages where role='assistant' group by 1""").fetchall()
    return [{"decision": d, "count": n, "avg_score": float(s) if s is not None else None, "p50_ms": p50, "p95_ms": p95} for d, n, s, p50, p95 in rows]


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
