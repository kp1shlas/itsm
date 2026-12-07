"""Генерация Excel-шаблонов с выпадающими списками."""
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation


def build_template_response(filename, columns, example, lists=None):
    lists = lists or {}
    wb = Workbook()
    ws = wb.active
    ws.title = "Данные"

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="4F46E5")
    for idx, column in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=idx, value=column)
        cell.font = header_font
        cell.fill = header_fill
        ws.column_dimensions[get_column_letter(idx)].width = max(14, min(32, len(str(column)) + 6))

    if example:
        for idx, value in enumerate(example, start=1):
            ws.cell(row=2, column=idx, value=value)

    ws.freeze_panes = "A2"

    if lists:
        lists_sheet = wb.create_sheet("_lists")
        for list_index, (column, values) in enumerate(lists.items(), start=1):
            if column not in columns or not values:
                continue
            letter = get_column_letter(list_index)
            lists_sheet.cell(row=1, column=list_index, value=column).font = Font(bold=True)
            for row_index, value in enumerate(values, start=2):
                lists_sheet.cell(row=row_index, column=list_index, value=value)
            ref = f"_lists!${letter}$2:${letter}${len(values) + 1}"
            validation = DataValidation(type="list", formula1=ref, allow_blank=True, showDropDown=False)
            ws.add_data_validation(validation)
            col_letter = get_column_letter(columns.index(column) + 1)
            validation.add(f"{col_letter}2:{col_letter}2000")
        lists_sheet.sheet_state = "hidden"

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response
