"""Миксины Excel: шаблон, экспорт по фильтру, аудит импорта."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import path, reverse

from apps.auditlog.services import log_event

from .templates import build_template_response


class TemplateDownloadMixin:
    template_columns = ()
    template_example = ()
    template_lists = {}
    template_filename = "template.xlsx"

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                "download-template/",
                self.admin_site.admin_view(self.download_template_view),
                name=f"{self.opts.app_label}_{self.opts.model_name}_download_template",
            )
        ]
        return custom + urls

    def download_template_view(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied
        return build_template_response(
            self.template_filename,
            self.template_columns,
            self.template_example,
            self.template_lists,
        )

    @admin.action(description="Скачать шаблон Excel")
    def download_template(self, request, queryset):
        self._audit(request, "export", {"template": True})
        return HttpResponseRedirect(
            reverse(f"admin:{self.opts.app_label}_{self.opts.model_name}_download_template")
        )

    @staticmethod
    def _audit(request, action, details):
        log_event(
            action,
            request=request,
            target_model="",
            details=details,
        )


class ExcelExportActionMixin:
    export_filename = "export.xlsx"

    @admin.action(description="Экспорт в Excel (с учётом фильтра)")
    def export_xlsx(self, request, queryset):
        resource_classes = self.get_export_resource_classes(request)
        resource = resource_classes[0]()
        dataset = resource.export(queryset)
        payload = dataset.export("xlsx")
        response = HttpResponse(
            payload,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = f'attachment; filename="{self.export_filename}"'
        filename = self.export_filename
        log_event(
            "export",
            request=request,
            target_model=f"{self.opts.app_label}.{self.opts.model_name}",
            details={"count": queryset.count(), "file": filename},
        )
        return response


class ImportAuditMixin:
    def process_import(self, request, **kwargs):
        response = super().process_import(request, **kwargs)
        if request.method == "POST":
            log_event(
                "import",
                request=request,
                target_model=f"{self.opts.app_label}.{self.opts.model_name}",
                details={"file": request.POST.get("import_file_name", "")},
            )
        return response
