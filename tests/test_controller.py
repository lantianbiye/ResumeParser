import os
import tempfile
from src.controller import scan_pdf_files


TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "Test", "TestData")


def test_scan_pdf_files():
    pdfs = scan_pdf_files(TEST_DATA_DIR)
    assert len(pdfs) >= 3
    for pdf in pdfs:
        assert pdf.endswith(".pdf")
        assert os.path.isabs(pdf)


def test_scan_empty_folder():
    with tempfile.TemporaryDirectory() as tmpdir:
        pdfs = scan_pdf_files(tmpdir)
        assert pdfs == []


def test_scan_nonexistent_folder():
    pdfs = scan_pdf_files("/nonexistent/path")
    assert pdfs == []
