import hashlib
import hmac
import time


def slack_ok(secret: str, timestamp: str, body: bytes, signature: str, now: float | None = None) -> bool:
    """Slack: v0=HMAC-SHA256(secret, 'v0:{ts}:{body}'); reject requests older than 5 minutes (replay)."""
    try:
        if abs((now or time.time()) - int(timestamp)) > 300:
            return False
    except ValueError:
        return False
    mac = "v0=" + hmac.new(secret.encode(), f"v0:{timestamp}:".encode() + body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, signature or "")


def whatsapp_ok(app_secret: str, body: bytes, signature: str) -> bool:
    """WhatsApp Cloud API (Meta): X-Hub-Signature-256: sha256=HMAC-SHA256(app_secret, raw body)."""
    mac = "sha256=" + hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(mac, signature or "")
