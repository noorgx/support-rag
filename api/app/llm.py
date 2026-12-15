"""Answer writers. All get the same prompt and sources and must cite them as [n].
- ollama: local open model on our GPU (default, $0).
- claude / openai: hosted APIs, used only when a key is set (billed).
- extractive: no model; returns the best source sentences. CI and fallback."""
import re
import time
from dataclasses import dataclass

import httpx

from .config import settings

SYSTEM = """You are the support assistant for GitLab's help center.
Rules:
- Answer only from the numbered sources. If they do not contain the answer, reply exactly: NO_ANSWER
- End every sentence with the number of the source it comes from, in brackets, like [1] or [2]. A sentence without [n] is not allowed.
- Reply in the same language as the customer's question ({lang}), even though the sources are in English.
- Be brief: at most 6 short sentences or steps. No greetings."""


@dataclass
class Draft:
    text: str
    provider: str
    latency_ms: int
    refused: bool = False


def prompt(question: str, sources: list[str]) -> str:
    blocks = "\n\n".join(f"[{i}] {s}" for i, s in enumerate(sources, 1))
    return f"Sources:\n{blocks}\n\nCustomer question: {question}\n\nAnswer briefly, every sentence ending with its source number like [1]."


def _ollama(question: str, sources: list[str], lang: str, model: str | None = None) -> str:
    r = httpx.post(f"{settings.ollama_url}/api/chat", timeout=120, json={
        "model": model or settings.ollama_model, "stream": False, "think": False, "options": {"temperature": 0.1, "num_ctx": 8192},
        "messages": [{"role": "system", "content": SYSTEM.format(lang=lang)}, {"role": "user", "content": prompt(question, sources)}]})
    r.raise_for_status()
    return re.sub(r"<think>.*?</think>", "", r.json()["message"]["content"], flags=re.S).strip()


def _claude(question: str, sources: list[str], lang: str) -> tuple[str, bool]:
    import anthropic
    msg = anthropic.Anthropic().messages.create(
        model=settings.claude_model, max_tokens=1024, output_config={"effort": "low"},
        system=SYSTEM.format(lang=lang), messages=[{"role": "user", "content": prompt(question, sources)}])
    if msg.stop_reason == "refusal":
        return "", True
    return "".join(b.text for b in msg.content if b.type == "text").strip(), False


def _openai(question: str, sources: list[str], lang: str) -> str:
    from openai import OpenAI
    if not settings.openai_model:
        raise RuntimeError("set OPENAI_MODEL")
    r = OpenAI().responses.create(model=settings.openai_model, instructions=SYSTEM.format(lang=lang), input=prompt(question, sources))
    return r.output_text.strip()


def _extractive(question: str, sources: list[str]) -> str:
    words = {w for w in re.findall(r"\w{4,}", question.lower())}
    best = []
    for i, s in enumerate(sources[:3], 1):
        sents = re.split(r"(?<=[.!?])\s+", s.split("\n", 1)[-1])
        top = max(sents, key=lambda x: len(words & set(re.findall(r"\w{4,}", x.lower()))), default="")
        if top:
            best.append(f"{top.strip()} [{i}]")
    return " ".join(best) or "NO_ANSWER"


def write(question: str, sources: list[str], lang: str, provider: str | None = None, model: str | None = None) -> Draft:
    p = provider or settings.llm
    t = time.perf_counter()
    refused = False
    if p == "ollama":
        text = _ollama(question, sources, lang, model)
    elif p == "claude":
        text, refused = _claude(question, sources, lang)
    elif p == "openai":
        text = _openai(question, sources, lang)
    else:
        text = _extractive(question, sources)
    return Draft(text, f"ollama:{model or settings.ollama_model}" if p == "ollama" else p, int((time.perf_counter() - t) * 1000), refused)
