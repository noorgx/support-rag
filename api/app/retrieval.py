"""Hybrid retrieval: Postgres full-text + pgvector HNSW, fused with reciprocal rank fusion, then a cross-encoder rerank."""
import math
from dataclasses import dataclass, field

from .db import conn
from .models import embed, reranker

RRF_K = 60


@dataclass
class Hit:
    chunk_id: int
    doc_id: str
    title: str
    url: str
    heading: str
    body: str
    ranks: dict = field(default_factory=dict)
    rrf: float = 0.0
    relevance: float | None = None     # reranker probability, 0..1


SELECT = "select c.id, c.doc_id, d.title, d.url, c.heading, c.body from chunks c join docs d on d.id = c.doc_id"


def keyword(q: str, k: int = 30) -> list[Hit]:
    with conn() as c:
        # Any-word match (OR), ranked by cover density: an all-words AND finds almost nothing for chatty questions.
        rows = c.execute(SELECT + ", to_tsquery('english', replace(plainto_tsquery('english', %s)::text, ' & ', ' | ')) query "
                         "where c.tsv @@ query order by ts_rank_cd(c.tsv, query, 32) desc limit %s", (q, k)).fetchall()
    return [Hit(*r) for r in rows]


def vector(q: str, k: int = 30) -> list[Hit]:
    v = embed([q])[0]
    with conn() as c:
        c.execute("set local hnsw.ef_search = 80")
        rows = c.execute(SELECT.replace("select ", "select 1 - (c.embedding <=> %s) as sim, ", 1) + " order by c.embedding <=> %s limit %s",
                         (v, v, k)).fetchall()
    hits = []
    for sim, *rest in rows:
        h = Hit(*rest)
        h.relevance = float(sim)          # cosine; replaced by the reranker probability when a reranker is on
        hits.append(h)
    return hits


def fuse(*lists: tuple[str, list[Hit]]) -> list[Hit]:
    by_id: dict[int, Hit] = {}
    for name, hits in lists:
        for rank, h in enumerate(hits, 1):
            cur = by_id.setdefault(h.chunk_id, h)
            cur.ranks[name] = rank
            cur.rrf += 1.0 / (RRF_K + rank)
    return sorted(by_id.values(), key=lambda h: h.rrf, reverse=True)


def rerank(q: str, hits: list[Hit]) -> list[Hit]:
    model = reranker()
    if model is None or not hits:
        return hits
    scores = model.predict([(q, f"{h.heading}\n{h.body}") for h in hits], batch_size=16)
    for h, s in zip(hits, scores):
        s = float(s)
        h.relevance = s if 0.0 <= s <= 1.0 else 1 / (1 + math.exp(-s))
    return sorted(hits, key=lambda h: h.relevance, reverse=True)


def search(q: str, mode: str = "hybrid_rerank", k: int = 5, pool: int = 20) -> list[Hit]:
    if mode == "keyword":
        return keyword(q)[:k]
    if mode == "vector":
        return vector(q)[:k]
    vec = vector(q)
    fused = fuse(("keyword", keyword(q)), ("vector", vec))
    best_cosine = vec[0].relevance if vec else 0.0
    if mode == "hybrid" or reranker() is None:
        out = fused[:k]
        for h in out:                      # question coverage = best cosine seen; fused order decides the sources
            h.relevance = best_cosine if h is out[0] else h.relevance
        return out
    return rerank(q, fused[:pool])[:k]
