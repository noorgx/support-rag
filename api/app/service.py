"""One customer message in, one decision out: answer (with citations and a score) or hand off."""
import re
import time
import uuid
from dataclasses import asdict, dataclass

from psycopg.types.json import Jsonb

from . import handoff, llm, retrieval
from .checks import merge_citations, score
from .config import settings
from .db import conn
from .lang import detect
from .telemetry import span

# Explicit requests only: "can more than one person be assigned" must not trigger a handoff.
HUMAN = re.compile(r"\b(talk|speak|chat)\s+(to|with)\s+(a\s+|an\s+|someone|somebody)?\s*(human|person|agent|representative|someone|support)|"
                   r"\b(real|live)\s+(person|human|agent)\b|\bhuman\b|\bhablar con (un|una) (humano|persona|agente)|\bmit einem (menschen|mitarbeiter)|"
                   r"\bparler (à|a) (un|une) (humain|conseiller|personne)|\bfalar com (um|uma) (humano|pessoa|atendente)|إنسان|موظف", re.I)


@dataclass
class Reply:
    conversation_id: str
    text: str
    decision: str            # answered | handoff
    lang: str
    citations: list[dict]
    score: float | None
    relevance: float | None
    grounded: float | None
    ticket_id: str | None
    latency_ms: int
    provider: str | None


def conversation(channel: str, external_id: str | None, conversation_id: str | None) -> str:
    with conn() as c:
        if conversation_id:
            row = c.execute("select id from conversations where id = %s", (conversation_id,)).fetchone()
            if row:
                return str(row[0])
        if external_id:
            row = c.execute("insert into conversations (id, channel, external_id) values (%s,%s,%s) on conflict (channel, external_id) "
                            "do update set channel = excluded.channel returning id", (str(uuid.uuid4()), channel, external_id)).fetchone()
            return str(row[0])
        cid = str(uuid.uuid4())
        c.execute("insert into conversations (id, channel) values (%s,%s)", (cid, channel))
        return cid


def _save(cid: str, role: str, body: str, **kw):
    with conn() as c:
        c.execute("insert into messages (conversation_id, role, body, citations, score, relevance, grounded, provider, latency_ms, decision) "
                  "values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)", (cid, role, body, Jsonb(kw.get("citations")) if kw.get("citations") is not None else None,
                  kw.get("score"), kw.get("relevance"), kw.get("grounded"), kw.get("provider"), kw.get("latency_ms"), kw.get("decision")))


def _handoff(cid: str, channel: str, lang: str, reason: str, t0: float, **kw) -> Reply:
    with conn() as c:
        row = c.execute("select ticket_id from conversations where id = %s", (cid,)).fetchone()
        transcript = c.execute("select role, body from messages where conversation_id = %s order by id", (cid,)).fetchall()
    ticket = row[0] if row and row[0] else handoff.create_ticket(cid, channel, reason, transcript)
    with conn() as c:
        c.execute("update conversations set handed_off = true, ticket_id = %s where id = %s", (ticket, cid))
    text = handoff.message(lang, ticket)
    ms = int((time.perf_counter() - t0) * 1000)
    _save(cid, "assistant", text, decision="handoff", latency_ms=ms, **kw)
    return Reply(cid, text, "handoff", lang, [], kw.get("score"), kw.get("relevance"), kw.get("grounded"), ticket, ms, kw.get("provider"))


def handle(question: str, channel: str = "web", external_id: str | None = None, conversation_id: str | None = None,
           provider: str | None = None, model: str | None = None) -> Reply:
    t0 = time.perf_counter()
    cid = conversation(channel, external_id, conversation_id)
    lang = detect(question)
    _save(cid, "customer", question)
    with span("support.answer", channel=channel, lang=lang) as s:
        if HUMAN.search(question):
            return _handoff(cid, channel, lang, "asked for a person", t0)
        with span("retrieve"):
            hits = retrieval.search(question)
        relevance = hits[0].relevance if hits and hits[0].relevance is not None else 0.0
        if relevance < settings.min_relevance:
            return _handoff(cid, channel, lang, f"not covered: relevance {relevance:.2f}", t0, relevance=relevance)
        sources = [f"{h.heading}\n{h.body}" for h in hits]
        with span("generate", provider=provider or settings.llm):
            draft = llm.write(question, sources, lang, provider, model)
        if draft.refused or "NO_ANSWER" in draft.text:
            return _handoff(cid, channel, lang, "model found no answer in sources", t0, relevance=relevance, provider=draft.provider)
        sc = score(draft.text, sources, relevance)
        s.set_attribute("score", sc.total)
        if sc.total < settings.min_score or not sc.citations_ok:
            return _handoff(cid, channel, lang, f"low score {sc.total:.2f}", t0, score=sc.total, relevance=sc.relevance,
                            grounded=sc.grounded, provider=draft.provider)
        cites = [{"n": n, "title": hits[n - 1].title, "heading": hits[n - 1].heading, "url": hits[n - 1].url, "doc": hits[n - 1].doc_id}
                 for n in sc.cited]
        text, cites = merge_citations(draft.text, cites)
        ms = int((time.perf_counter() - t0) * 1000)
        _save(cid, "assistant", text, citations=cites, score=sc.total, relevance=sc.relevance, grounded=sc.grounded,
              provider=draft.provider, latency_ms=ms, decision="answered")
        return Reply(cid, text, "answered", lang, cites, sc.total, sc.relevance, sc.grounded, None, ms, draft.provider)


def as_dict(r: Reply) -> dict:
    return asdict(r)
