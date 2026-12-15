"""Stand-in for Zendesk, the Slack Web API and the WhatsApp Cloud API in local runs and CI. Records every call.
Request shapes follow the public docs: POST /api/v2/tickets.json, POST /chat.postMessage, POST /{phone_id}/messages."""
from fastapi import FastAPI, Request

app = FastAPI()
calls: list[dict] = []
tickets: dict[str, int] = {}


@app.post("/api/v2/tickets.json")
async def ticket(req: Request):
    body = await req.json()
    t = body["ticket"]
    assert t["comment"]["body"] and t["subject"], "Zendesk requires subject and comment.body"
    tid = tickets.setdefault(t.get("external_id") or str(len(tickets)), 1000 + len(tickets))
    calls.append({"api": "zendesk", "auth": req.headers.get("authorization", "")[:6], "body": body})
    return {"ticket": {"id": tid, "status": "new", "external_id": t.get("external_id")}}


@app.post("/chat.postMessage")
async def slack(req: Request):
    body = await req.json()
    calls.append({"api": "slack", "body": body})
    return {"ok": True, "ts": "1765771000.000200", "channel": body["channel"]}


@app.post("/{phone_id}/messages")
async def whatsapp(phone_id: str, req: Request):
    body = await req.json()
    calls.append({"api": "whatsapp", "phone_id": phone_id, "body": body})
    return {"messaging_product": "whatsapp", "contacts": [{"wa_id": body["to"]}], "messages": [{"id": "wamid.TEST"}]}


@app.get("/_calls")
def all_calls():
    return calls
