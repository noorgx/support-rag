"""Score every answer before it is sent. No self-reported confidence: three things we can measure.
- relevance: reranker probability of the best source (is the question covered by the help center at all?)
- citations: every [n] points at a real source, and there is at least one
- grounded: each answer sentence is close (embedding cosine) to a sentence of the sources it cites"""
import re
from dataclasses import dataclass

import numpy as np

from .models import embed

SENT = re.compile(r"(?<=[.!?。！？])\s+|\n+")
CITE = re.compile(r"\[(\d+)\]")


@dataclass
class Score:
    relevance: float
    citations_ok: bool
    cited: list[int]
    grounded: float
    total: float


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT.split(text) if len(s.strip()) > 12]


def grounded(answer: str, sources: list[str], cited: list[int]) -> float:
    claims = [CITE.sub("", s).strip() for s in sentences(answer)]
    claims = [c for c in claims if len(c) > 12]
    pool = [s for i in cited for s in sentences(sources[i - 1])] or [s for src in sources for s in sentences(src)]
    if not claims or not pool:
        return 0.0
    a, b = embed(claims), embed(pool)
    sims = np.asarray(a) @ np.asarray(b).T
    return float(np.clip(sims.max(axis=1), 0, 1).mean())


def score(answer: str, sources: list[str], relevance: float) -> Score:
    cited = sorted({int(n) for n in CITE.findall(answer)})
    ok = bool(cited) and all(1 <= n <= len(sources) for n in cited)
    g = grounded(answer, sources, [n for n in cited if 1 <= n <= len(sources)])
    total = 0.4 * relevance + 0.4 * g + (0.2 if ok else 0.0)
    return Score(round(relevance, 3), ok, cited, round(g, 3), round(total, 3))


def merge_citations(text: str, cites: list[dict]) -> tuple[str, list[dict]]:
    """Chunks of one section cited separately become one source. Numbers follow first use and the text is rewritten to match."""
    new_n: dict[int, int] = {}
    by_key: dict[tuple[str, str], int] = {}
    merged: list[dict] = []
    for c in sorted(cites, key=lambda c: c["n"]):
        key = (c["url"], c["heading"])
        if key not in by_key:
            by_key[key] = len(merged) + 1
            merged.append({**c, "n": by_key[key]})
        new_n[c["n"]] = by_key[key]
    text = re.sub(r"\[(\d+)\]", lambda m: f"[{new_n.get(int(m.group(1)), int(m.group(1)))}]", text)
    return text, merged
