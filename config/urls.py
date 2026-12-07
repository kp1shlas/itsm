from django.contrib import admin
from django.urls import include, path

from apps.core import views as core_views

urlpatterns = [
    path("healthz/", core_views.healthz, name="healthz"),
    path("vault/", include("apps.vault.urls")),
    path("admin/", admin.site.urls),
]

admin.site.site_header = "Учёт ИТ-активов"
admin.site.site_title = "ITAM"
admin.site.index_title = "Панель управления"
