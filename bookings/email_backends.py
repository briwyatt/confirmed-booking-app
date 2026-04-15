"""
Resend email backend — bridges Django's EmailMessage API to the Resend SDK.
Supports plaintext + HTML alternatives + binary attachments (e.g., PDF).
"""

from __future__ import annotations

import base64
import logging

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

logger = logging.getLogger(__name__)


class ResendEmailBackend(BaseEmailBackend):
    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self._api_key = settings.RESEND_API_KEY

    def send_messages(self, email_messages):
        if not email_messages:
            return 0
        if not self._api_key:
            if not self.fail_silently:
                raise RuntimeError("RESEND_API_KEY is not set")
            return 0

        import resend

        resend.api_key = self._api_key

        sent = 0
        for message in email_messages:
            try:
                payload = self._to_resend_payload(message)
                resend.Emails.send(payload)
                sent += 1
            except Exception:
                logger.exception("Resend send failed for message: %s", message.subject)
                if not self.fail_silently:
                    raise
        return sent

    @staticmethod
    def _to_resend_payload(message) -> dict:
        text_body = message.body or ""
        html_body = ""
        for content, mimetype in getattr(message, "alternatives", []) or []:
            if mimetype == "text/html":
                html_body = content
                break

        payload: dict = {
            "from": message.from_email,
            "to": list(message.to),
            "subject": message.subject,
            "text": text_body,
        }
        if html_body:
            payload["html"] = html_body
        if message.cc:
            payload["cc"] = list(message.cc)
        if message.bcc:
            payload["bcc"] = list(message.bcc)
        if message.reply_to:
            payload["reply_to"] = list(message.reply_to)

        attachments = []
        for att in message.attachments:
            filename, content, mimetype = att if len(att) == 3 else (att[0], att[1], None)
            if isinstance(content, str):
                content = content.encode("utf-8")
            attachments.append(
                {
                    "filename": filename,
                    "content": base64.b64encode(content).decode("ascii"),
                }
            )
        if attachments:
            payload["attachments"] = attachments

        return payload
