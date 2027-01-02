"""Django email backend that delivers through Brevo's HTTPS API.

Railway blocks outbound SMTP, so activation mail goes over HTTPS (port 443)
instead. The API key is read from the environment only.
"""

from __future__ import annotations

import json
import os
from email.utils import parseaddr
import urllib.error
import urllib.request

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend
from django.core.mail.message import sanitize_address

API_URL = "https://api.brevo.com/v3/smtp/email"


class BrevoEmailBackend(BaseEmailBackend):
    def __init__(self, fail_silently: bool = False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.api_key = os.getenv("BREVO_API_KEY", "")

    def send_messages(self, email_messages) -> int:
        if not self.api_key:
            if self.fail_silently:
                return 0
            raise RuntimeError("BREVO_API_KEY is not configured")
        sent = 0
        for message in email_messages:
            name, address = parseaddr(message.from_email or "")
            if not address:
                name, address = parseaddr(settings.DEFAULT_FROM_EMAIL or "")
            payload = {
                "sender": {"email": address, "name": name or "TRUSTLENS"},
                "to": [{"email": recipient} for recipient in message.to],
                "subject": message.subject,
                "textContent": message.body,
            }
            if message.cc:
                payload["cc"] = [{"email": recipient} for recipient in message.cc]
            request = urllib.request.Request(
                API_URL,
                data=json.dumps(payload).encode("utf-8"),
                headers={"api-key": self.api_key, "content-type": "application/json", "accept": "application/json"},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=8) as response:  # noqa: S310 - fixed HTTPS endpoint
                    response.read()
                sent += 1
            except urllib.error.HTTPError as exc:
                detail = ""
                try:
                    detail = exc.read().decode("utf-8", "replace")[:300]
                except Exception:  # noqa: BLE001 - diagnostics only
                    detail = ""
                if not self.fail_silently:
                    raise RuntimeError(f"Brevo API rejected the message ({exc.code}): {detail}") from exc
            except (urllib.error.URLError, TimeoutError) as exc:
                if not self.fail_silently:
                    raise RuntimeError(f"Brevo API delivery failed: {exc}") from exc
        return sent
