from contextlib import contextmanager

from pgvector.psycopg import register_vector
from psycopg_pool import ConnectionPool

from .config import settings

SCHEMA = """
create extension if not exists vector;
create table if not exists docs (
  id text primary key, title text not null, url text not null, sha text not null, updated_at timestamptz not null default now()
);
create table if not exists chunks (
  id bigserial primary key,
  doc_id text not null references docs(id) on delete cascade,
  ord int not null,
  heading text not null,
  body text not null,
  tsv tsvector generated always as (setweight(to_tsvector('english', heading), 'A') || to_tsvector('english', body)) stored,
  embedding vector({dim}) not null
);
create index if not exists chunks_tsv on chunks using gin (tsv);
create index if not exists chunks_hnsw on chunks using hnsw (embedding vector_cosine_ops);
create table if not exists conversations (
  id uuid primary key, channel text not null, external_id text, lang text, created_at timestamptz not null default now(),
  handed_off boolean not null default false, ticket_id text, unique (channel, external_id)
);
create table if not exists messages (
  id bigserial primary key, conversation_id uuid not null references conversations(id), role text not null, body text not null,
  citations jsonb, score real, relevance real, grounded real, provider text, latency_ms int, decision text,
  created_at timestamptz not null default now()
);
create table if not exists inbound_events (
  channel text not null, event_id text not null, received_at timestamptz not null default now(), primary key (channel, event_id)
);
"""

_pool: ConnectionPool | None = None


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(settings.database_url, min_size=1, max_size=10, configure=register_vector, open=True)
    return _pool


@contextmanager
def conn():
    with pool().connection() as c:
        yield c


def migrate() -> None:
    import psycopg
    # The pool registers the vector type on every connection, which fails until the extension exists: create it first.
    with psycopg.connect(settings.database_url, autocommit=True) as c:
        c.execute("create extension if not exists vector")
    with conn() as c:
        c.execute(SCHEMA.format(dim=settings.embed_dim))
