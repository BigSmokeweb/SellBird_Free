"""WhatsApp Cloud API client for outbound text and template messages."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

import httpx

logger = logging.getLogger("sellbird.whatsapp")

TIMEOUT = httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=10.0)


@dataclass
class WhatsAppResult:
    ok: bool
    message_id: str = ""
    error: str = ""


def connection_problem(env=None) -> str:
    """Return '' if WhatsApp Cloud API credentials exist, else what is missing."""
    if env is None:
        token = os.getenv("WHATSAPP_ACCESS_TOKEN", "").strip()
        phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    elif isinstance(env, dict):
        token = str(env.get("WHATSAPP_ACCESS_TOKEN", "")).strip()
        phone_id = str(env.get("WHATSAPP_PHONE_NUMBER_ID", "")).strip()
    else:
        token = (getattr(env, "whatsapp_access_token", "") or "").strip()
        phone_id = (getattr(env, "whatsapp_phone_number_id", "") or "").strip()

    missing = []
    if not token:
        missing.append("WHATSAPP_ACCESS_TOKEN")
    if not phone_id:
        missing.append("WHATSAPP_PHONE_NUMBER_ID")
    return f"Missing in .env: {', '.join(missing)}" if missing else ""


class WhatsAppClient:
    """Send WhatsApp messages via Meta's Cloud API."""

    def __init__(self, env=None):
        if env is None or isinstance(env, dict):
            src = os.environ if env is None else env
            self.access_token = str(src.get("WHATSAPP_ACCESS_TOKEN", "")).strip()
            self.phone_number_id = str(src.get("WHATSAPP_PHONE_NUMBER_ID", "")).strip()
            self.api_version = str(src.get("WHATSAPP_API_VERSION", "v21.0")).strip() or "v21.0"
        else:
            self.access_token = (getattr(env, "whatsapp_access_token", "") or "").strip()
            self.phone_number_id = (getattr(env, "whatsapp_phone_number_id", "") or "").strip()
            self.api_version = (getattr(env, "whatsapp_api_version", "v21.0") or "v21.0").strip()

    def is_configured(self) -> bool:
        return bool(self.access_token and self.phone_number_id)

    def _endpoint(self) -> str:
        return (
            f"https://graph.facebook.com/{self.api_version}/"
            f"{self.phone_number_id}/messages"
        )

    @staticmethod
    def _normalize_phone(phone: str) -> str:
        return "".join(ch for ch in str(phone or "") if ch.isdigit())

    async def send_text(self, to_phone: str, body: str) -> WhatsAppResult:
        return await self._post({
            "messaging_product": "whatsapp",
            "to": self._normalize_phone(to_phone),
            "type": "text",
            "text": {"body": body},
        })

    async def send_template(
        self, to_phone: str, template_name: str, language_code: str = "en_US"
    ) -> WhatsAppResult:
        return await self._post({
            "messaging_product": "whatsapp",
            "to": self._normalize_phone(to_phone),
            "type": "template",
            "template": {"name": template_name, "language": {"code": language_code}},
        })

    async def _post(self, payload: dict) -> WhatsAppResult:
        if not self.is_configured():
            return WhatsAppResult(ok=False, error="WhatsApp Cloud API credentials not configured.")
        if not payload.get("to"):
            return WhatsAppResult(ok=False, error="Recipient phone number is empty.")
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                r = await client.post(
                    self._endpoint(),
                    headers={
                        "Authorization": f"Bearer {self.access_token}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                r.raise_for_status()
            data = r.json()
            msgs = data.get("messages") or []
            msg_id = msgs[0].get("id", "") if msgs else ""
            return WhatsAppResult(ok=True, message_id=msg_id)
        except Exception as e:
            logger.warning("WhatsApp send failed: %s", e)
            return WhatsAppResult(ok=False, error=str(e))
