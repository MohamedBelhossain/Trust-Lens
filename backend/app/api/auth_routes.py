"""Registration with email verification, token login/logout, profile, and account settings."""

import logging
import threading

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.db import IntegrityError
from django.urls import path
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle


class OptionalScopedThrottle(ScopedRateThrottle):
    """A scoped throttle that simply does not limit when no rate is configured.

    DRF raises ImproperlyConfigured for a scope without a rate; tests and small
    deployments legitimately run without one, so absence means "no limit".
    """

    def get_rate(self):
        # Read the configured rates on every request so a settings override
        # (tests, a different deployment) takes effect without a restart.
        from rest_framework.settings import api_settings

        rates = api_settings.DEFAULT_THROTTLE_RATES or {}
        if getattr(self, "scope", None) not in rates:
            return None
        return rates[self.scope]
from rest_framework.response import Response
from rest_framework.views import APIView

logger = logging.getLogger(__name__)

from backend.app.serializers import (
    PasswordChangeSerializer,
    ProfileUpdateSerializer,
    RegistrationSerializer,
    UserSerializer,
)
from backend.app.services import email_verification
from backend.app.services.turnstile import TurnstileUnavailable, verify_token

User = get_user_model()


def _client_ip(request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")


def _check_turnstile(request) -> Response | None:
    """Return an error response when human verification fails, else None."""
    token = str(request.data.get("turnstile_token", "") or "")
    try:
        result = verify_token(token, _client_ip(request))
    except TurnstileUnavailable as exc:
        return Response(
            {"error": "Human verification is not available right now. Please try again shortly.", "code": "turnstile_unavailable", "detail": str(exc)},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if not result["success"]:
        return Response(
            {
                "error": "Human verification failed. Complete the check and try again.",
                "code": "turnstile_failed",
                "details": result["error_codes"],
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    return None


class AuthConfigView(APIView):
    """Public settings the sign-up and sign-in forms need."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    def get(self, request):
        from django.conf import settings

        return Response(
            {
                "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
                "turnstile_enabled": bool(settings.TURNSTILE_ENABLED),
                "email_verification_required": bool(getattr(settings, "EMAIL_VERIFICATION_REQUIRED", True)),
                "email_sender": settings.DEFAULT_FROM_EMAIL,
            }
        )


class RegistrationView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (OptionalScopedThrottle,)
    throttle_scope = "register"

    def post(self, request):
        failed = _check_turnstile(request)
        if failed is not None:
            return failed
        payload = {key: value for key, value in request.data.items() if key != "turnstile_token"}
        serializer = RegistrationSerializer(data=payload)
        serializer.is_valid(raise_exception=True)
        try:
            user = serializer.save()
        except IntegrityError:
            return Response(
                {"username": ["That username is already taken."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        verification_required = bool(getattr(settings, "EMAIL_VERIFICATION_REQUIRED", True))
        if not verification_required:
            email_verification.activate_now(user)
        # A mail outage must not cost the account: the send is short (HTTPS API)
        # and any failure is logged, never raised.
        try:
            email_verification.send_activation_email(user)
        except Exception as exc:
            logger.warning("Activation email for %s could not be sent: %s", user.email, exc)
        detail = (
            "Account created. Open the activation link we sent to your email address to activate it, then sign in."
            if verification_required
            else "Account created. You can sign in now; the confirmation email is optional."
        )
        return Response(
            {
                "user": UserSerializer(user).data,
                "email_verified": not verification_required,
                "detail": detail,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (OptionalScopedThrottle,)
    throttle_scope = "login"

    def post(self, request):
        identifier = str(request.data.get("username") or request.data.get("email") or "").strip()
        password = request.data.get("password", "")
        username = identifier
        if "@" in identifier:
            # People sign in with the address they registered; usernames are internal.
            account = User.objects.filter(email__iexact=identifier).first()
            username = account.username if account else identifier
        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response({"error": "Username or password is incorrect."}, status=status.HTTP_401_UNAUTHORIZED)
        profile = email_verification.profile_for(user)
        if not profile.email_verified and not bool(getattr(settings, "EMAIL_VERIFICATION_REQUIRED", True)):
            email_verification.activate_now(user)
            profile = email_verification.profile_for(user)
        if not profile.email_verified:
            return Response(
                {
                    "error": "Confirm your email address before signing in. We can send the activation link again.",
                    "code": "email_not_verified",
                    "email": user.email,
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        token, _ = Token.objects.get_or_create(user=user)
        return Response({"token": token.key, "user": UserSerializer(user).data}, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        if request.auth:
            request.auth.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentUserView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class VerifyEmailView(APIView):
    """Consume an activation link. Public: the token is the credential."""

    permission_classes = (AllowAny,)
    authentication_classes = ()

    def get(self, request, token):
        return self._verify(token)

    def post(self, request, token):
        return self._verify(token)

    def _verify(self, token):
        try:
            user_id, email = email_verification.read_token(token)
        except signing.SignatureExpired:
            return Response(
                {"verified": False, "code": "expired", "error": "This activation link has expired. Request a new one."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except (signing.BadSignature, ValueError):
            return Response(
                {"verified": False, "code": "invalid", "error": "This activation link is not valid."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = User.objects.filter(pk=user_id).first()
        if user is None or not email_verification.mark_verified(user, email):
            return Response(
                {"verified": False, "code": "mismatch", "error": "This link no longer matches the account email address."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"verified": True, "user": UserSerializer(user).data})


class ResendVerificationView(APIView):
    permission_classes = (AllowAny,)
    authentication_classes = ()
    throttle_classes = (OptionalScopedThrottle,)
    throttle_scope = "verification"

    def post(self, request):
        identifier = str(request.data.get("identifier", "") or request.data.get("email", "")).strip()
        user = User.objects.filter(email__iexact=identifier).first() or User.objects.filter(username=identifier).first()
        if user is not None:
            profile = email_verification.profile_for(user)
            if not profile.email_verified:
                email_verification.send_activation_email(user)
        return Response({"detail": "If that account exists and is not yet activated, a new link is on its way."})


class ProfileView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        user = request.user
        changed_fields = []
        for field in ("first_name", "last_name"):
            if field in values:
                setattr(user, field, values[field])
                changed_fields.append(field)
        email_changed = False
        if "email" in values and values["email"].lower() != (user.email or "").lower():
            user.email = values["email"]
            changed_fields.append("email")
            email_changed = True
        if changed_fields:
            user.save(update_fields=[*changed_fields, "email"] if "email" not in changed_fields else changed_fields)
        if email_changed:
            profile = email_verification.profile_for(user)
            profile.email_verified = False
            profile.email_verified_at = None
            profile.save(update_fields=("email_verified", "email_verified_at", "updated_at"))
            email_verification.send_activation_email(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "email_changed": email_changed,
                "detail": "Profile updated. Confirm the new address from the activation link we sent." if email_changed else "Profile updated.",
            }
        )


class PasswordChangeView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        Token.objects.filter(user=request.user).delete()
        token = Token.objects.create(user=request.user)
        return Response({"detail": "Password updated. Other sessions were signed out.", "token": token.key})


urlpatterns = [
    path("config/", AuthConfigView.as_view(), name="auth-config"),
    path("register/", RegistrationView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", CurrentUserView.as_view(), name="auth-me"),
    path("verify/<str:token>/", VerifyEmailView.as_view(), name="auth-verify"),
    path("resend-verification/", ResendVerificationView.as_view(), name="auth-resend"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
    path("password/", PasswordChangeView.as_view(), name="auth-password"),
]
