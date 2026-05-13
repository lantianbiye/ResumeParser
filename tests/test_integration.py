# tests/test_integration.py
import os
import tempfile
import pytest
from src.pdf_parser import parse_pdf
from src.api_client import extract_resumes
from src.controller import process_folder, export_to_excel


TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "Test", "TestData")

NEEDS_API_KEY = bool(os.environ.get("QWEN_API_KEY"))
skip_if_no_api = pytest.mark.skipif(not NEEDS_API_KEY, reason="QWEN_API_KEY not set")


@skip_if_no_api
def test_parse_single_resume():
    """End-to-end: parse a single-resume PDF and verify extracted fields."""
    pdf_path = os.path.join(TEST_DATA_DIR, "吴双媛-华农硕士.pdf")
    if not os.path.exists(pdf_path):
        pytest.skip("Test data not found")

    text, images, mode, page_count = parse_pdf(pdf_path)
    assert page_count > 0

    resumes = extract_resumes(text, images, mode, "吴双媛-华农硕士.pdf")
    assert len(resumes) >= 1

    r = resumes[0]
    assert r.parse_status == "success"
    # At least some identifying info should be extracted
    assert r.name != "" or r.phone != "" or r.email != "", "Should extract at least some info"


@skip_if_no_api
def test_parse_all_test_pdfs():
    """Parse all test PDFs and verify no crashes."""
    if not os.path.isdir(TEST_DATA_DIR):
        pytest.skip("Test data directory not found")

    pdf_files = [f for f in os.listdir(TEST_DATA_DIR) if f.endswith(".pdf")]
    assert len(pdf_files) >= 3, "Expected at least 3 test PDFs"

    for pdf_file in pdf_files:
        pdf_path = os.path.join(TEST_DATA_DIR, pdf_file)
        text, images, mode, page_count = parse_pdf(pdf_path)

        resumes = extract_resumes(text, images, mode, pdf_file)
        assert len(resumes) >= 1
        for r in resumes:
            assert r.source_file == pdf_file
            assert r.parse_status in ("success", "failed")


@skip_if_no_api
def test_full_pipeline():
    """Test full pipeline: scan -> process -> export."""
    resumes = process_folder(TEST_DATA_DIR)
    assert len(resumes) >= 3

    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        output_path = f.name
    try:
        export_to_excel(resumes, output_path)
        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0
    finally:
        os.unlink(output_path)
