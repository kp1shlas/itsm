from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.crypto import get_random_string
from django.utils.safestring import mark_safe

from unfold.admin import ModelAdmin

from .models import Department, Person, User


@admin.register(User)
class UserAdmin(ModelAdmin, BaseUserAdmin):
    list_display = ("username", "full_name", "email", "is_active", "is_staff", "object_level_only", "last_login")
    list_filter = ("is_active", "is_staff", "is_superuser", "object_level_only", "groups")
    search_fields = ("username", "full_name", "email")
    ordering = ("username",)

    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Личные данные", {"fields": ("full_name", "email", "phone")}),
        ("Права", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions", "object_level_only")}),
        ("Важные даты", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "full_name", "email", "password1", "password2")}),
        ("Права", {"fields": ("groups", "object_level_only", "is_staff", "is_superuser")}),
    )
    filter_horizontal = ("groups", "user_permissions")

    actions = ("reset_password", "deactivate_users", "activate_users")

    def save_model(self, request, obj, form, change):
        created = not change
        if created:
            obj.must_change_password = True
        super().save_model(request, obj, form, change)
        if created:
            self._audit(request, "user_created", obj, {"username": obj.username})

    @admin.action(description="Сбросить пароль (выдать временный)")
    def reset_password(self, request, queryset):
        temps = []
        for user in queryset:
            temp = get_random_string(16, allowed_chars="abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789")
            user.set_password(temp)
            user.must_change_password = True
            user.save(update_fields=["password", "must_change_password"])
            temps.append(f"{user.username}: {temp}")
            self._audit(request, "password_reset", user, {"username": user.username})
        self.message_user(
            request,
            mark_safe("Временные пароли (скопируйте и передайте):<br>" + "<br>".join(temps)),
            level=messages.WARNING,
        )

    @admin.action(description="Отключить пользователей")
    def deactivate_users(self, request, queryset):
        count = queryset.update(is_active=False)
        for user in queryset:
            self._audit(request, "user_disabled", user, {"username": user.username})
        self.message_user(request, f"Отключено пользователей: {count}.")

    @admin.action(description="Включить пользователей")
    def activate_users(self, request, queryset):
        count = queryset.update(is_active=True)
        self.message_user(request, f"Включено пользователей: {count}.")

    @staticmethod
    def _audit(request, action, user, details):
        try:
            from apps.auditlog.services import log_event

            log_event(
                action=action,
                request=request,
                actor=request.user,
                target_model="accounts.user",
                target_pk=user.pk,
                details=details,
            )
        except Exception:  # pragma: no cover
            pass


@admin.register(Department)
class DepartmentAdmin(ModelAdmin):
    list_display = ("name", "head", "notes")
    search_fields = ("name",)


@admin.register(Person)
class PersonAdmin(ModelAdmin):
    list_display = ("full_name", "position", "department", "email", "phone", "is_active", "user")
    list_filter = ("is_active", "department")
    search_fields = ("full_name", "position", "email", "phone")
    autocomplete_fields = ("department", "user")
    search_help_text = "Поиск по ФИО, должности, e-mail, телефону"
