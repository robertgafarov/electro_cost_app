import logging
from pathlib import Path
from typing import Optional
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from models.assembly import Assembly

logger = logging.getLogger("ElectroSmeta.Utils.AssemblyExport")


def export_assembly_to_excel(assembly: Assembly, output_path: str) -> bool:
    """
    Экспортирует сборку в Excel-файл.
    Возвращает True при успехе.
    """
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "Состав сборки"

        # Стили
        header_font = Font(bold=True, size=11)
        header_fill = PatternFill(
            start_color="4472C4", end_color="4472C4", fill_type="solid"
        )
        header_alignment = Alignment(horizontal="center", vertical="center")
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Заголовок сборки
        ws.merge_cells("A1:D1")
        cell = ws["A1"]
        cell.value = f"СБОРКА: {assembly.code} - {assembly.name}"
        cell.font = Font(bold=True, size=14)
        cell.alignment = Alignment(horizontal="center", vertical="center")

        if assembly.description:
            ws.merge_cells("A2:D2")
            ws["A2"] = f"Описание: {assembly.description}"
            ws["A2"].font = Font(italic=True)

        # Заголовки таблицы
        headers = [
            "№",
            "Компонент",
            "Артикул",
            "Категория",
            "Ед.",
            "Кол-во",
            "Цена за ед.",
            "Сумма",
        ]
        ws.append(headers)

        # Стилизация заголовков
        for cell in ws[3]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # Данные
        total_cost = 0.0
        for idx, item in enumerate(assembly.items, start=1):
            comp = item.component
            row_total = comp.price * item.quantity
            total_cost += row_total

            ws.append(
                [
                    idx,
                    comp.name,
                    comp.article,
                    comp.category or "",
                    comp.unit,
                    item.quantity,
                    f"{comp.price:.2f}",
                    f"{row_total:.2f}",
                ]
            )

            # Применяем границы ко всем ячейкам строки
            for cell in ws[len(ws["A:A"])]:
                cell.border = thin_border

        # Итого
        ws.append([])
        #ws.append(["", "", "", "", "", "", "ИТОГО:", f"{total_cost:.2f}"])
        ws.append(["", "ИТОГО:", "", "", "", "", "", f"{total_cost:.2f}"])
        total_cell = ws.cell(row=ws.max_row, column=2)
        total_cell.font = Font(bold=True, size=12)
        total_cell.fill = PatternFill(
            start_color="FFC000", end_color="FFC000", fill_type="solid"
        )

        # Автоширина колонок
        ws.column_dimensions["A"].width = 5
        ws.column_dimensions["B"].width = 35
        ws.column_dimensions["C"].width = 15
        ws.column_dimensions["D"].width = 20
        ws.column_dimensions["E"].width = 6
        ws.column_dimensions["F"].width = 8
        ws.column_dimensions["G"].width = 12
        ws.column_dimensions["H"].width = 12

        # Сохраняем
        wb.save(output_path)
        logger.info(f"✅ Сборка экспортирована: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Ошибка экспорта сборки: {e}")
        return False
