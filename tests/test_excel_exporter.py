import os
import tempfile
from openpyxl import load_workbook
from src.models import Resume
from src.excel_exporter import export_to_excel, FIELD_MAP, HEADERS


def test_export_single_resume():
    resumes = [
        Resume(
            name="张三",
            gender="男",
            age=28,
            birthplace="广东省深圳",
            phone="13800138000",
            email="test@test.com",
            highest_degree="硕士",
            highest_school="清华大学",
            highest_major="计算机科学",
            highest_graduation="2024-06",
            school_type="985",
            source_file="test.pdf",
        )
    ]
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        output_path = f.name
    try:
        export_to_excel(resumes, output_path)
        assert os.path.exists(output_path)
        wb = load_workbook(output_path)
        ws = wb.active

        for i, header in enumerate(HEADERS, 1):
            cell = ws.cell(row=1, column=i)
            assert cell.value == header
            assert cell.fill.start_color.rgb == "004472C4"
            assert cell.font.bold is True

        assert ws.cell(row=2, column=4).value == "张三"
        assert ws.cell(row=2, column=5).value == "男"
        assert ws.cell(row=2, column=6).value == 28
        assert ws.cell(row=2, column=13).value == "硕士"

        assert ws.freeze_panes == "A2"
        wb.close()
    finally:
        os.unlink(output_path)


def test_export_multiple_resumes():
    resumes = [
        Resume(name="张三", source_file="a.pdf", resume_index=1),
        Resume(name="李四", source_file="a.pdf", resume_index=2),
        Resume(name="王五", source_file="b.pdf", resume_index=1),
    ]
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        output_path = f.name
    try:
        export_to_excel(resumes, output_path)
        wb = load_workbook(output_path)
        ws = wb.active
        assert ws.max_row == 4  # header + 3 data rows
        assert ws.cell(row=2, column=4).value == "张三"
        assert ws.cell(row=3, column=4).value == "李四"
        assert ws.cell(row=4, column=4).value == "王五"
        wb.close()
    finally:
        os.unlink(output_path)


def test_export_failed_resume():
    resumes = [
        Resume(
            name="",
            source_file="bad.pdf",
            parse_status="failed",
            error_msg="PDF corrupted",
        )
    ]
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        output_path = f.name
    try:
        export_to_excel(resumes, output_path)
        wb = load_workbook(output_path)
        ws = wb.active
        assert ws.cell(row=2, column=len(HEADERS) - 1).value == "failed"
        assert ws.cell(row=2, column=len(HEADERS)).value == "PDF corrupted"
        fill = ws.cell(row=2, column=1).fill
        assert fill.start_color.rgb == "00FFFF00" or fill.start_color.index == "FFFF00"
        wb.close()
    finally:
        os.unlink(output_path)


def test_export_empty_resumes():
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        output_path = f.name
    try:
        export_to_excel([], output_path)
        wb = load_workbook(output_path)
        ws = wb.active
        for i, header in enumerate(HEADERS, 1):
            assert ws.cell(row=1, column=i).value == header
        assert ws.max_row == 1  # headers only, no data rows
        wb.close()
    finally:
        os.unlink(output_path)


def test_field_map_headers_consistency():
    """FIELD_MAP tuples and HEADERS list must be in sync."""
    assert len(FIELD_MAP) == len(HEADERS)
    for (header, _), expected in zip(FIELD_MAP, HEADERS):
        assert header == expected
