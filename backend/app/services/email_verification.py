"""Activation links for new and changed email addresses.

Messages go through Django's email backend. The development default is the
console backend, so the activation link is written to the server log instead of
being delivered; set EMAIL_HOST (and the other EMAIL_* variables) in the
environment to send real mail. Nothing else changes when real mail is enabled.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core import signing
from django.core.mail import send_mail

from backend.app.models import UserProfile

SALT = "trustlens.email-verification"
logger = logging.getLogger(__name__)


def _signer() -> signing.TimestampSigner:
    return signing.TimestampSigner(salt=SALT)


def profile_for(user) -> UserProfile:
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def build_token(user) -> str:
    return _signer().sign(f"{user.pk}:{user.email}")


def read_token(token: str) -> tuple[int, str]:
    """Return (user_id, email) or raise signing.BadSignature / SignatureExpired."""
    value = _signer().unsign(token, max_age=settings.EMAIL_VERIFICATION_MAX_AGE)
    user_id, _, email = value.partition(":")
    return int(user_id), email


def activation_link(user) -> str:
    base = settings.FRONTEND_URL.rstrip("/")
    return f"{base}/verify/{build_token(user)}"


def send_activation_email(user) -> str:
    """Send the activation link and return it (also logged while DEBUG is on)."""
    profile_for(user)  # every account carries its verification state from the start
    link = activation_link(user)
    send_mail(
        subject="Activate your TRUSTLENS account",
        message=(
            f"Hello {user.get_username()},\n\n"
            "Confirm this email address to finish creating your TRUSTLENS account:\n\n"
            f"{link}\n\n"
            f"The link is valid for {settings.EMAIL_VERIFICATION_MAX_AGE // 86400} days. "
            "If you did not create this account you can ignore this message.\n"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
    if settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
        logger.warning("Activation link for %s (console email backend): %s", user.email, link)
    return link


def mark_verified(user, email: str) -> bool:
    """Mark the address verified when the token still matches the stored email."""
    profile = profile_for(user)
    if email.strip().lower() != (user.email or "").strip().lower():
        return False
    if not profile.email_verified:
        from django.utils import timezone

        profile.email_verified = True
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=("email_verified", "email_verified_at", "updated_at"))
    return True


def activate_now(user):
    """Mark an account usable without waiting for the email round trip."""
    from django.utils import timezone

    profile = profile_for(user)
    if not profile.email_verified:
        profile.email_verified = True
        profile.email_verified_at = timezone.now()
        profile.save(update_fields=("email_verified", "email_verified_at", "updated_at"))
    return profile
