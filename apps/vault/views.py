"""Эндпоинты показа/копирования секретов с проверкой прав и аудитом."""
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST

from apps.auditlog.services import log_event

from .models import Credential

REVEAL_LIMIT_PER_MINUTE = 20


def has_reveal_permission(user, credential) -> bool:
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    if user.has_perm("vault.reveal_credential"):
        return True
    return user.has_perm("vault.reveal_credential", credential) or user.has_perm(
        "vault.change_credential", credential
    )


def _rate_limited(user) -> bool:
    key = f"vault-reveal:{user.pk}"
    count = cache.get(key, 0)
    if count >= REVEAL_LIMIT_PER_MINUTE:
        return True
    cache.set(key, count + 1, 60)
    return False


def _secret_response(request, pk, action):
    credential = get_object_or_404(Credential, pk=pk)
    if not has_reveal_permission(request.user, credential):
        log_event("reveal_denied", request=request, target=credential)
        return JsonResponse({"error": "Нет прав на просмотр секрета."}, status=403)
    if _rate_limited(request.user):
        return JsonResponse({"error": "Слишком много запросов. Повторите через минуту."}, status=429)

    secret = credential.get_secret()
    log_event(action, request=request, target=credential)
    response = JsonResponse({"secret": secret, "login": credential.login})
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    response["Pragma"] = "no-cache"
    return response


@login_required
@require_POST
def reveal_secret(request, pk):
    return _secret_response(request, pk, "reveal_secret")


@login_required
@require_POST
def copy_secret(request, pk):
    return _secret_response(request, pk, "copy_secret")