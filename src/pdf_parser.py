import logging
import os

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

MIN_TEXT_CHARS = 100


def parse_pdf(pdf_path: str, image_dpi: int = 150) -> tuple[str | None, list[bytes] | None, str, int]:
    """Hybrid PDF parsing. Returns (text, images, mode, page_count)."""
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    try:
        doc = fitz.open(pdf_path)
    except fitz.FileDataError as e:
        raise ValueError(f"Failed to open PDF (corrupt or invalid): {pdf_path}") from e

    with doc:
        page_count = doc.page_count
        logger.info(f"Parsing PDF: {pdf_path} ({page_count} pages)")

        # Extract text from all pages
        text_parts = []
        for i in range(page_count):
            page = doc[i]
            page_text = page.get_text()
            text_parts.append(f"[第{i + 1}页]\n{page_text}")

        full_text = "\n".join(text_parts)

        if len(full_text.strip()) >= MIN_TEXT_CHARS:
            logger.info(f"Text mode: extracted {len(full_text)} chars")
            return (full_text, None, "text", page_count)

        # Fallback to image mode
        logger.info(f"Text too short ({len(full_text)} chars), falling back to image mode")
        images = []
        for i in range(page_count):
            page = doc[i]
            pix = page.get_pixmap(dpi=image_dpi)
            img_bytes = pix.tobytes("png")
            images.append(img_bytes)

        logger.info(f"Image mode: rendered {len(images)} pages at {image_dpi} DPI")
        return (None, images, "image", page_count)
