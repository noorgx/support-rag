# 4. Channels and handoff

Date: 2026-12-15. Status: accepted.

## Decision
- Web widget (Next.js) calls `POST /chat`. Slack (Events API) and WhatsApp (Cloud API) call webhooks.
- Webhooks: verify the signature first (Slack v0 HMAC with a 5-minute replay window, Meta X-Hub-Signature-256),
  return 200 at once, answer in the background, reply through the platform API (Slack in the thread).
- Platforms retry webhooks: `inbound_events (channel, event_id)` primary key, so a retry never answers twice.
- One conversation per Slack thread / WhatsApp number / widget session.
- Handoff: one Zendesk ticket per conversation (stored on the conversation, reused), private note with the transcript
  and the reason, tags `ai-handoff`, channel, reason. Customer gets a message in their language.
- Local and CI: a fake platform service with the same request shapes records every call.
