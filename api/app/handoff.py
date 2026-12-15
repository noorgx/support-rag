"""Hand a conversation to a person: one Zendesk ticket per conversation (idempotent), with the transcript and why."""
import httpx

from .config import settings

TEXT = {"en": "I'm passing this to our support team. You'll get a reply by email (ticket #{id}).",
        "es": "Paso tu consulta a nuestro equipo de soporte. Recibirás respuesta por correo (ticket #{id}).",
        "de": "Ich gebe das an unser Support-Team weiter. Sie erhalten eine Antwort per E-Mail (Ticket #{id}).",
        "fr": "Je transmets votre demande à notre équipe support. Vous recevrez une réponse par e-mail (ticket #{id}).",
        "pt": "Vou encaminhar para a nossa equipe de suporte. Você receberá resposta por e-mail (ticket #{id}).",
        "ar": "سأحوّل طلبك إلى فريق الدعم. ستصلك الإجابة عبر البريد الإلكتروني (تذكرة رقم {id})."}


def create_ticket(conversation_id: str, channel: str, reason: str, transcript: list[tuple[str, str]], requester: dict | None = None) -> str:
    body = f"Reason: {reason}\nChannel: {channel}\nConversation: {conversation_id}\n\n" + "\n".join(f"{r}: {t}" for r, t in transcript)
    payload = {"ticket": {"subject": f"[{channel}] {transcript[-1][1][:80] if transcript else 'Support request'}",
                          "comment": {"body": body, "public": False}, "tags": ["ai-handoff", channel, reason.split(":")[0]],
                          "external_id": conversation_id, "requester": requester or {"name": "Chat visitor", "email": "visitor@example.com"}}}
    r = httpx.post(f"{settings.zendesk_url}/api/v2/tickets.json", json=payload, auth=(f"{settings.zendesk_email}/token", settings.zendesk_token),
                   timeout=15)
    r.raise_for_status()
    return str(r.json()["ticket"]["id"])


def message(lang: str, ticket_id: str) -> str:
    return TEXT.get(lang, TEXT["en"]).format(id=ticket_id)
