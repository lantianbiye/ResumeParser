import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from src.models import Resume
from src.pdf_parser import parse_pdf
from src.api_client import extract_resumes
from src.excel_exporter import export_to_excel as do_export

logger = logging.getLogger(__name__)

MAX_WORKERS = 3


def scan_pdf_files(folder_path: str) -> list:
    """Scan folder recursively for PDF files, return sorted absolute paths."""
    if not os.path.isdir(folder_path):
        logger.warning(f"Folder not found: {folder_path}")
        return []
    pdf_files = []
    for root, _, files in os.walk(folder_path):
        for f in files:
            if f.lower().endswith(".pdf"):
                pdf_files.append(os.path.join(root, f))
    pdf_files.sort()
    logger.info(f"Found {len(pdf_files)} PDF files in {folder_path}")
    return pdf_files


def _process_single_pdf(pdf_path: str, progress_lock: threading.Lock,
                        progress_callback, total: int, idx: int) -> list:
    """Process a single PDF file, return list of Resume objects."""
    filename = os.path.basename(pdf_path)
    logger.info(f"[{idx}/{total}] Processing: {filename}")

    if progress_callback:
        with progress_lock:
            progress_callback(idx, total, filename, "parsing")

    try:
        text, images, mode, page_count = parse_pdf(pdf_path)
    except Exception as e:
        logger.error(f"PDF parse failed: {filename}: {e}")
        if progress_callback:
            with progress_lock:
                progress_callback(idx, total, filename, "failed")
        return [Resume(
            source_file=filename,
            parse_status="failed",
            error_msg=f"PDF parse error: {e}",
        )]

    if progress_callback:
        with progress_lock:
            progress_callback(idx, total, filename, "extracting")

    try:
        resumes = extract_resumes(text, images, mode, filename)
        logger.info(f"[{idx}/{total}] Extracted {len(resumes)} resume(s) from {filename}")

        if progress_callback:
            with progress_lock:
                progress_callback(idx, total, filename, "done")

        return resumes
    except Exception as e:
        logger.error(f"API extraction failed: {filename}: {e}")
        if progress_callback:
            with progress_lock:
                progress_callback(idx, total, filename, "failed")
        return [Resume(
            source_file=filename,
            parse_status="failed",
            error_msg=f"API error: {e}",
        )]


def process_folder(folder_path: str, progress_callback=None) -> list[Resume]:
    """Process all PDFs in folder concurrently, return list of Resume objects."""
    pdf_files = scan_pdf_files(folder_path)
    if not pdf_files:
        logger.warning("No PDF files found")
        return []

    total = len(pdf_files)
    all_resumes = []
    progress_lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_pdf = {}
        for idx, pdf_path in enumerate(pdf_files, 1):
            future = executor.submit(
                _process_single_pdf, pdf_path, progress_lock,
                progress_callback, total, idx
            )
            future_to_pdf[future] = pdf_path

        for future in as_completed(future_to_pdf):
            pdf_path = future_to_pdf[future]
            try:
                resumes = future.result()
                all_resumes.extend(resumes)
            except Exception as e:
                logger.error(f"Unexpected error processing {pdf_path}: {e}")
                all_resumes.append(Resume(
                    source_file=os.path.basename(pdf_path),
                    parse_status="failed",
                    error_msg=f"Unexpected: {e}",
                ))

    all_resumes.sort(key=lambda r: (r.source_file, r.resume_index))
    logger.info(f"Total: {len(all_resumes)} resume(s) from {total} PDF(s)")
    return all_resumes


def export_to_excel(resumes: list[Resume], output_path: str):
    """Export resumes to Excel file."""
    do_export(resumes, output_path)
    logger.info(f"Exported to {output_path}")
