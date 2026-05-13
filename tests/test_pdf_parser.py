import os

import pytest

from src.pdf_parser import parse_pdf


TEST_DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "Test", "TestData")
TEXT_PDF = "武汉算法-史凯华 26年应届生.pdf"
IMAGE_PDF = "吴双媛-华农硕士.pdf"


def _require_test_data(filename: str) -> str:
    path = os.path.join(TEST_DATA_DIR, filename)
    if not os.path.exists(path):
        pytest.skip(f"Test data not found: {filename}")
    return path


def test_parse_pdf_returns_tuple():
    pdf_path = _require_test_data(IMAGE_PDF)
    result = parse_pdf(pdf_path)
    assert isinstance(result, tuple)
    assert len(result) == 4
    text, images, mode, page_count = result
    assert mode in ("text", "image")
    assert isinstance(page_count, int)
    assert page_count > 0


def test_parse_pdf_text_mode():
    pdf_path = _require_test_data(TEXT_PDF)
    text, images, mode, page_count = parse_pdf(pdf_path)
    assert text is not None
    assert len(text) >= 100
    assert "[第1页]" in text
    assert mode == "text"
    assert images is None


def test_parse_pdf_image_mode():
    pdf_path = _require_test_data(IMAGE_PDF)
    text, images, mode, page_count = parse_pdf(pdf_path)
    assert text is None
    assert images is not None
    assert len(images) > 0
    assert all(isinstance(img, bytes) for img in images)
    assert mode == "image"


def test_parse_nonexistent_pdf():
    with pytest.raises(FileNotFoundError):
        parse_pdf("/nonexistent/file.pdf")


def test_parse_pdf_page_count():
    pdf_path = _require_test_data(TEXT_PDF)
    text, images, mode, page_count = parse_pdf(pdf_path)
    assert mode == "text"
    assert page_count >= 1
    for i in range(1, page_count + 1):
        assert f"[第{i}页]" in text
