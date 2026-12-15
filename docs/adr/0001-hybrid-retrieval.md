# 1. Hybrid retrieval in Postgres: full-text + pgvector, fused with RRF

Date: 2026-12-15. Status: accepted.

## Context
Support questions mix exact product words ("squash", "2FA") with paraphrases and other languages.

## Decision
- One Postgres 17 with pgvector: `chunks.tsv` (generated tsvector, heading weighted A) + `chunks.embedding` (HNSW, cosine).
- Top 30 from each, reciprocal rank fusion (k=60), top 5 to the writer. Keyword side matches any word (OR) ranked by
  cover density: an all-words match found the right page in the top 5 for only 20% of questions, any-word 72%.
- Embeddings `qwen3-embedding:0.6b` served by Ollama (multilingual, 1024 dims, 639 MB), so a Spanish or Arabic question
  finds English pages.
- No reranker by default (owner's choice: one answer model plus one small embedder). A cross-encoder can be switched on
  with RERANK_MODEL; the eval then adds a hybrid_rerank row.
- Incremental ingest: a page is re-chunked and re-embedded only when its sha256 changes; removed pages are deleted.

## Alternatives
- A separate vector DB (Qdrant, Pinecone): second store to sync and pay for; pgvector handles this size (thousands of chunks) with one backup.
- Vector only: misses exact terms. Measured per mode in eval/results.json.
