"""Embedding and reranking models, loaded once per process."""
from functools import lru_cache

from .config import settings


def _device() -> str:
    if settings.device != "auto":
        return settings.device
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(settings.embed_model, device=_device())


@lru_cache(maxsize=1)
def reranker():
    if not settings.rerank_model:
        return None
    from sentence_transformers import CrossEncoder
    return CrossEncoder(settings.rerank_model, device=_device(), max_length=512)


def embed(texts: list[str]):
    """EMBED_MODEL "ollama:<name>" uses the Ollama server (GPU, no PyTorch in the API); anything else is a sentence-transformers model."""
    if settings.embed_model.startswith("ollama:"):
        import httpx
        import numpy as np
        out = []
        for i in range(0, len(texts), 64):
            r = httpx.post(f"{settings.ollama_url}/api/embed", json={"model": settings.embed_model.split(":", 1)[1], "input": texts[i:i + 64]}, timeout=120)
            r.raise_for_status()
            out.extend(r.json()["embeddings"])
        v = np.asarray(out, dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    return embedder().encode(texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True)
