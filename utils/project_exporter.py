import logging
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from models.project import Project

logger = logging.getLogger("ElectroSmeta.Utils.ProjectExport")


def export_project_to_excel(project: Project, output_path: str) -> bool:
    """Экспортирует смету проекта в Excel."""
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Смета"

        # === Стили ===
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        header_font = Font(bold=True, size=11, color="FFFFFF")
        header_fill = PatternFill(
            start_color="4472C4", end_color="4472C4", fill_type="solid"
        )
        asm_fill = PatternFill(
            start_color="D6E4F0", end_color="D6E4F0", fill_type="solid"
        )
        total_fill = PatternFill(
            start_color="FFC000", end_color="FFC000", fill_type="solid"
        )

        # === Шапка проекта ===
        ws.merge_cells("A1:G1")
        title_cell = ws["A1"]
        title_cell.value = f"СМЕТА: {project.name}"
        title_cell.font = Font(bold=True, size=16)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")

        if project.description:
            ws.merge_cells("A2:G2")
            ws["A2"] = f"Описание: {project.description}"
            ws["A2"].font = Font(italic=True, size=10)

        # === Заголовки таблицы ===
        headers = [
            "№",
            "Тип",
            "Наименование",
            "Код/Артикул",
            "Ед.",
            "Кол-во",
            "Цена за ед.",
            "Сумма",
        ]
        header_row = 4 if project.description else 3

        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=header_row, column=col_idx, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = thin_border

        # === Данные ===
        current_row = header_row + 1
        num = 1

        for item in project.items:
            if item.is_assembly:
                # Строка сборки (выделена цветом)
                row_data = [
                    num,
                    "📦 Сборка",
                    item.assembly_name,
                    item.assembly_code,
                    "шт",
                    item.quantity,
                    item.unit_price,
                    item.total_price,
                ]
                for col_idx, val in enumerate(row_data, start=1):
                    cell = ws.cell(row=current_row, column=col_idx, value=val)
                    cell.fill = asm_fill
                    cell.border = thin_border
                    if col_idx >= 6:
                        cell.number_format = "#,##0.00"
                        cell.alignment = Alignment(horizontal="right")
            else:
                # Строка компонента
                row_data = [
                    num,
                    "🔩 Компонент",
                    item.component_name,
                    item.component_article,
                    "шт",
                    item.quantity,
                    item.unit_price,
                    item.total_price,
                ]
                for col_idx, val in enumerate(row_data, start=1):
                    cell = ws.cell(row=current_row, column=col_idx, value=val)
                    cell.border = thin_border
                    if col_idx >= 6:
                        cell.number_format = "#,##0.00"
                        cell.alignment = Alignment(horizontal="right")

            current_row += 1
            num += 1

        # === ИТОГО ===
        current_row += 1
        ws.merge_cells(
            start_row=current_row, start_column=1, end_row=current_row, end_column=7
        )
        total_label = ws.cell(row=current_row, column=1, value="ИТОГО:")
        total_label.font = Font(bold=True, size=13)
        total_label.alignment = Alignment(horizontal="right", vertical="center")
        total_label.fill = total_fill
        total_label.border = thin_border

        total_value = ws.cell(row=current_row, column=8, value=project.total_cost)
        total_value.font = Font(bold=True, size=13)
        total_value.number_format = "#,##0 ₽"
        total_value.alignment = Alignment(horizontal="right", vertical="center")
        total_value.fill = total_fill
        total_value.border = thin_border

        # === Ширина колонок ===
        widths = {"A": 5, "B": 14, "C": 35, "D": 15, "E": 6, "F": 10, "G": 12, "H": 14}
        for col_letter, width in widths.items():
            ws.column_dimensions[col_letter].width = width

        wb.save(output_path)
        logger.info(f"✅ Смета экспортирована: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Ошибка экспорта сметы: {e}", exc_info=True)
        return False
