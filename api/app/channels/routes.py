"""Slack Events API and WhatsApp Cloud API webhooks. Both: verify the signature, ack fast, dedupe retries by event id,
answer in the background, reply through the platform API."""
import json
import logging
import re

import httpx
from fastapi import APIRouter, BackgroundTasks, HTTPException, Query, Request, Response
from psycopg.errors import UniqueViolation

from .. import service
from ..config import settings
from ..db import conn
from .signatures import slack_ok, whatsapp_ok

router = APIRouter()
log = logging.getLogger("channels")


def first_time(channel: str, event_id: str) -> bool:
    try:
        with conn() as c:
            c.execute("insert into inbound_events (channel, event_id) values (%s,%s)", (channel, event_id))
        return True
    except UniqueViolation:
        return False


def format_reply(r: service.Reply, link: str) -> str:
    if r.decision != "answered":
        return r.text
    refs = "\n".join(link.format(url=c["url"], title=c["title"], n=c["n"]) for c in r.citations)
    return f"{r.text}\n\n{refs}"


def slack_answer(text: str, channel: str, thread: str, user: str):
    r = service.handle(text, "slack", external_id=f"{channel}:{thread}")
    if not settings.slack_bot_token:
        log.error("SLACK_BOT_TOKEN not set: answer stored, not sent (conversation %s)", r.conversation_id)
        return
    httpx.post(f"{settings.slack_url}/chat.postMessage", headers={"Authorization": f"Bearer {settings.slack_bot_token}"}, timeout=15,
               json={"channel": channel, "thread_ts": thread, "text": format_reply(r, "[{n}] <{url}|{title}>")})


@router.post("/channels/slack/events")
async def slack(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not slack_ok(settings.slack_signing_secret, request.headers.get("X-Slack-Request-Timestamp", ""), body,
                    request.headers.get("X-Slack-Signature", "")):
        raise HTTPException(401, "bad signature")
    data = json.loads(body)
    if data.get("type") == "url_verification":
        return {"challenge": data["challenge"]}
    ev = data.get("event", {})
    if ev.get("bot_id") or ev.get("type") not in ("app_mention", "message") or not first_time("slack", data.get("event_id", "")):
        return {"ok": True}
    text = re.sub(r"<@[A-Z0-9]+>", "", ev.get("text", "")).strip()
    background.add_task(slack_answer, text, ev["channel"], ev.get("thread_ts") or ev["ts"], ev.get("user", ""))
    return {"ok": True}


def whatsapp_answer(text: str, sender: str):
    r = service.handle(text, "whatsapp", external_id=sender)
    if not settings.whatsapp_token:
        log.error("WHATSAPP_TOKEN not set: answer stored, not sent (conversation %s)", r.conversation_id)
        return
    httpx.post(f"{settings.whatsapp_url}/{settings.whatsapp_phone_id}/messages", headers={"Authorization": f"Bearer {settings.whatsapp_token}"},
               timeout=15, json={"messaging_product": "whatsapp", "to": sender, "type": "text",
                                 "text": {"preview_url": False, "body": format_reply(r, "[{n}] {title}: {url}")[:4096]}})


@router.get("/channels/whatsapp/webhook")
def whatsapp_verify(mode: str = Query(alias="hub.mode"), token: str = Query(alias="hub.verify_token"), challenge: str = Query(alias="hub.challenge")):
    if mode == "subscribe" and token == settings.whatsapp_verify_token:
        return Response(challenge, media_type="text/plain")
    raise HTTPException(403)


@router.post("/channels/whatsapp/webhook")
async def whatsapp(request: Request, background: BackgroundTasks):
    body = await request.body()
    if not whatsapp_ok(settings.whatsapp_app_secret, body, request.headers.get("X-Hub-Signature-256", "")):
        raise HTTPException(401, "bad signature")
    for entry in json.loads(body).get("entry", []):
        for change in entry.get("changes", []):
            for m in change.get("value", {}).get("messages", []):
                if m.get("type") == "text" and first_time("whatsapp", m["id"]):
                    background.add_task(whatsapp_answer, m["text"]["body"], m["from"])
    return {"ok": True}
