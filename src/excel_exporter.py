import logging
import os
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter
from src.models import Resume

logger = logging.getLogger(__name__)

FIELD_MAP = [
    ("来源文件", lambda r: r.source_file),
    ("简历序号", lambda r: r.resume_index),
    ("页码范围", lambda r: r.page_range),
    ("姓名", lambda r: r.name),
    ("性别", lambda r: r.gender),
    ("年龄", lambda r: r.age),
    ("籍贯", lambda r: r.birthplace),
    ("电话", lambda r: r.phone),
    ("邮箱", lambda r: r.email),
    ("第一学历", lambda r: r.first_degree),
    ("第一学历学校", lambda r: r.first_school),
    ("第一学历专业", lambda r: r.first_major),
    ("最高学历", lambda r: r.highest_degree),
    ("最高学历学校", lambda r: r.highest_school),
    ("最高学历专业", lambda r: r.highest_major),
    ("最高学历毕业时间", lambda r: r.highest_graduation),
    ("最高学历学校性质", lambda r: r.school_type),
    ("研究课题", lambda r: r.research_topic),
    ("工作经历概括", lambda r: r.work_summary),
    ("是否为简历首页", lambda r: r.is_first_page),
    ("解析状态", lambda r: r.parse_status),
    ("错误信息", lambda r: r.error_msg),
]

HEADERS = [header for header, _ in FIELD_MAP]

_YELLOW_FILL = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
_HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
_HEADER_FONT = Font(color="FFFFFF", bold=True, size=11)
_DATA_FONT = Font(size=10)


def export_to_excel(resumes: list[Resume], output_path: str):
    """Export list of Resume to Excel file."""
    output_dir = os.path.dirname(output_path)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "简历解析结果"

    # Write headers
    for col, (header, _) in enumerate(FIELD_MAP, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center")

    # Write data rows
    for row_idx, resume in enumerate(resumes, 2):
        for col_idx, (_, getter) in enumerate(FIELD_MAP, 1):
            value = getter(resume)
            if value is None:
                value = ""
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = _DATA_FONT
            cell.alignment = Alignment(vertical="center", wrap_text=True)

        if resume.parse_status == "failed":
            for col in range(1, len(FIELD_MAP) + 1):
                ws.cell(row=row_idx, column=col).fill = _YELLOW_FILL

    # Auto-adjust column widths
    for col in range(1, len(FIELD_MAP) + 1):
        max_width = len(FIELD_MAP[col - 1][0]) * 2
        for row in range(2, len(resumes) + 2):
            cell_value = str(ws.cell(row=row, column=col).value or "")
            char_width = sum(2 if ord(c) > 127 else 1 for c in cell_value)
            max_width = max(max_width, char_width)
        ws.column_dimensions[get_column_letter(col)].width = min(max_width + 2, 60)

    # Freeze header row
    ws.freeze_panes = "A2"

    wb.save(output_path)
    logger.info(f"Exported {len(resumes)} resumes to {output_path}")
