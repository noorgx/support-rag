"""Runs inside the api container against the compose stack (Postgres + fake platforms) after ingest."""
import hashlib
import hmac
import json
import os
import time
import uuid

import httpx
import pytest

API = os.getenv("API", "http://localhost:8000")
FAKE = os.getenv("FAKE", "http://fake-platforms:8099")
SLACK_SECRET = os.getenv("SLACK_SIGNING_SECRET", "local-only-slack-secret")
WA_SECRET = os.getenv("WHATSAPP_APP_SECRET", "local-only-wa-secret")
pytestmark = pytest.mark.skipif(not os.getenv("E2E"), reason="needs the running stack (E2E=1)")


def calls(api):
    return [c for c in httpx.get(f"{FAKE}/_calls").json() if c["api"] == api]


def wait_for(fn, timeout=90):
    end = time.time() + timeout
    while time.time() < end:
        r = fn()
        if r:
            return r
        time.sleep(1)
    raise AssertionError("timed out")


def test_web_answer_has_citations_and_a_score():
    r = httpx.post(f"{API}/chat", json={"message": "How do I create a personal access token?"}, timeout=180).json()
    assert r["decision"] == "answered", r
    assert any(c["doc"] == "user/profile/personal_access_tokens.md" for c in r["citations"])
    assert r["score"] >= 0.55 and r["grounded"] > 0 and r["relevance"] > 0


def test_asking_for_a_person_opens_one_ticket_per_conversation():
    before = len(calls("zendesk"))
    first = httpx.post(f"{API}/chat", json={"message": "I want to talk to a human please"}, timeout=60).json()
    assert first["decision"] == "handoff" and first["ticket_id"]
    again = httpx.post(f"{API}/chat", json={"message": "hello? can I talk to a human now?", "conversation_id": first["conversation_id"]}, timeout=60).json()
    assert again["ticket_id"] == first["ticket_id"]
    assert len(calls("zendesk")) == before + 1
    body = calls("zendesk")[-1]["body"]["ticket"]
    assert "ai-handoff" in body["tags"] and "talk to a human" in body["comment"]["body"]


def test_off_topic_question_is_handed_off_not_answered():
    r = httpx.post(f"{API}/chat", json={"message": "What's the weather in Manchester tomorrow?"}, timeout=180).json()
    assert r["decision"] == "handoff"


def slack_post(payload: dict, secret=SLACK_SECRET):
    body = json.dumps(payload).encode()
    ts = str(int(time.time()))
    sig = "v0=" + hmac.new(secret.encode(), f"v0:{ts}:".encode() + body, hashlib.sha256).hexdigest()
    return httpx.post(f"{API}/channels/slack/events", content=body, headers={"X-Slack-Request-Timestamp": ts, "X-Slack-Signature": sig,
                                                                              "content-type": "application/json"})


def test_slack_signed_events_answer_in_thread_once():
    assert slack_post({"type": "url_verification", "challenge": "abc"}).json() == {"challenge": "abc"}
    assert slack_post({"type": "url_verification", "challenge": "x"}, secret="wrong").status_code == 401
    eid = f"Ev{uuid.uuid4().hex[:10]}"
    ev = {"type": "event_callback", "event_id": eid, "event": {"type": "app_mention", "text": "<@U0BOT> how do I squash commits when merging?",
                                                               "channel": "C1", "ts": "1765771000.000100", "user": "U1"}}
    before = len(calls("slack"))
    assert slack_post(ev).status_code == 200
    assert slack_post(ev).status_code == 200          # Slack retry: same event_id
    msg = wait_for(lambda: calls("slack")[before:] or None)
    time.sleep(3)
    assert len(calls("slack")) == before + 1
    assert msg[0]["body"]["thread_ts"] == "1765771000.000100" and msg[0]["body"]["channel"] == "C1"


def test_whatsapp_verify_and_signed_message():
    v = httpx.get(f"{API}/channels/whatsapp/webhook", params={"hub.mode": "subscribe", "hub.verify_token": "local-only-verify", "hub.challenge": "42"})
    assert v.text == "42"
    payload = {"entry": [{"changes": [{"value": {"messages": [{"id": f"wamid.{uuid.uuid4().hex}", "from": "447700900123", "type": "text",
                                                               "text": {"body": "¿Cómo activo la autenticación de dos factores?"}}]}}]}]}
    body = json.dumps(payload).encode()
    bad = httpx.post(f"{API}/channels/whatsapp/webhook", content=body, headers={"X-Hub-Signature-256": "sha256=00"})
    assert bad.status_code == 401
    sig = "sha256=" + hmac.new(WA_SECRET.encode(), body, hashlib.sha256).hexdigest()
    before = len(calls("whatsapp"))
    assert httpx.post(f"{API}/channels/whatsapp/webhook", content=body, headers={"X-Hub-Signature-256": sig}).status_code == 200
    msg = wait_for(lambda: calls("whatsapp")[before:] or None)
    assert msg[0]["body"]["to"] == "447700900123" and msg[0]["body"]["text"]["body"]
