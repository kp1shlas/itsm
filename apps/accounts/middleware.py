"""Middleware принудительной смены пароля."""
from django.shortcuts import redirect

ALLOWED_PATHS = (
    "/admin/password_change/",
    "/admin/logout/",
    "/admin/login/",
    "/healthz/",
    "/static/",
)


class MustChangePasswordMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (
            user
            and user.is_authenticated
            and getattr(user, "must_change_password", False)
            and not request.path.startswith(ALLOWED_PATHS)
        ):
            return redirect("admin:password_change")
        return self.get_response(request)
