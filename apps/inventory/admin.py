from django.contrib import admin

from import_export.admin import ImportExportModelAdmin
from simple_history.admin import SimpleHistoryAdmin
from unfold.admin import ModelAdmin
from unfold.contrib.import_export.forms import ExportForm, ImportForm

from apps.core.admin_mixins import BulkCreateMixin, BulkUpdateMixin, CloneMixin, GuardedModelAdminMixin
from apps.exchange.mixins import ExcelExportActionMixin, ImportAuditMixin, TemplateDownloadMixin
from apps.exchange.resources import EquipmentResource
from apps.exchange.templates_config import (
    EQUIPMENT_COLUMNS,
    EQUIPMENT_EXAMPLE,
    EQUIPMENT_LISTS,
)

from .models import Equipment


@admin.register(Equipment)
class EquipmentAdmin(
    GuardedModelAdminMixin,
    CloneMixin,
    BulkCreateMixin,
    BulkUpdateMixin,
    TemplateDownloadMixin,
    ExcelExportActionMixin,
    ImportAuditMixin,
    SimpleHistoryAdmin,
    ModelAdmin,
    ImportExportModelAdmin,
):
    resource_classes = [EquipmentResource]
    import_form_class = ImportForm
    export_form_class = ExportForm

    template_columns = EQUIPMENT_COLUMNS
    template_example = EQUIPMENT_EXAMPLE
    template_lists = EQUIPMENT_LISTS
    template_filename = "shablon-oborudovanie.xlsx"
    export_filename = "oborudovanie.xlsx"

    list_display = (
        "name",
        "kind",
        "brand",
        "model",
        "serial_number",
        "inventory_number",
        "status",
        "location",
        "assigned_to",
        "department",
    )
    list_filter = ("status", "kind", "department", "location")
    search_fields = (
        "name",
        "brand",
        "model",
        "serial_number",
        "inventory_number",
        "network_name",
        "assigned_to__full_name",
        "notes",
    )
    autocomplete_fields = ("location", "assigned_to", "department", "tags")
    actions = ("clone_selected", "bulk_update", "download_template", "export_xlsx")
    bulk_update_fields = ("status", "location", "assigned_to", "department")
    clone_exclude = (
        "name",
        "serial_number",
        "inventory_number",
        "network_name",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        ("Основное", {"fields": ("kind", "name", "brand", "model", "status")}),
        ("Идентификация", {"fields": ("serial_number", "inventory_number", "network_name")}),
        ("Размещение и ответственные", {"fields": ("location", "assigned_to", "department")}),
        ("Закупка и гарантия", {"fields": ("purchase_date", "warranty_until", "supplier", "cost")}),
        ("Прочее", {"fields": ("tags", "notes")}),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def import_action(self, request, *args, **kwargs):
        """Handle both initial upload and confirm form submission."""
        if not self.has_import_permission(request):
            raise PermissionDenied

        # Check if this is a confirm form submission
        if request.POST and "import_file_name" in request.POST:
            return self.process_import(request, *args, **kwargs)

        # Otherwise, use standard import flow
        return super().import_action(request, *args, **kwargs)
