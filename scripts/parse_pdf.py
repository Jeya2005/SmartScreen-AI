"""Privacy-conscious PDF text extraction with bounded, generic error messages."""
from __future__ import annotations

import logging
import os
import tempfile
from pathlib import Path

import fitz  # PyMuPDF

logger = logging.getLogger(__name__)

try:
    from pdf2image import convert_from_path
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False
    logger.warning("pdf2image not installed; scanned-PDF OCR fallback is unavailable")

try:
    from scripts.ocr_image import extract_text_from_image
    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False
    logger.warning("OCR module not available; scanned-PDF OCR fallback is unavailable")


def _extract_text_with_ocr(pdf_path: str) -> str:
    """Fallback OCR extraction. Never place candidate filenames or content in logs."""
    if not PDF2IMAGE_AVAILABLE or not OCR_AVAILABLE:
        return "Error: OCR fallback is unavailable on this system."

    try:
        import subprocess

        try:
            subprocess.run(
                ["pdftoppm", "-v"],
                capture_output=True,
                check=False,
                timeout=5,
            )
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return "Error: OCR fallback requires a working Poppler installation."

        images = convert_from_path(pdf_path, dpi=300, timeout=60)
        if not images:
            return "Error: No pages could be rendered from this PDF."

        texts: list[str] = []
        with tempfile.TemporaryDirectory(prefix="smartscreen-pdf-ocr-") as tmpdir:
            for index, image in enumerate(images):
                image_path = os.path.join(tmpdir, f"page_{index}.png")
                image.save(image_path, "PNG")
                text = extract_text_from_image(image_path)
                if text and not text.startswith("Error"):
                    texts.append(text)

        combined = "\n".join(texts)
        logger.debug("PDF OCR completed; extracted %d characters", len(combined))
        return combined if combined else "Error: No text was detected in this scanned PDF."
    except Exception as exc:
        logger.error("PDF OCR fallback failed (%s)", type(exc).__name__)
        return "Error: OCR fallback could not process this PDF."


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract text from a PDF, falling back to OCR for scanned documents."""
    if not os.path.isfile(pdf_path):
        return "Error: PDF file is unavailable."

    try:
        with fitz.open(pdf_path) as document:
            text = "\n".join(page.get_text() for page in document)
        logger.debug("PDF text extraction completed; extracted %d characters", len(text))
        if text:
            return text
    except Exception as exc:
        message = str(exc).lower()
        if "password" in message or "encrypted" in message:
            return "Error: Password-protected PDF files are not supported."
        logger.error("PDF parsing failed (%s)", type(exc).__name__)
        return "Error: PDF could not be processed."

    logger.info("PDF contained no extractable text; attempting OCR fallback")
    return _extract_text_with_ocr(pdf_path)


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "../data/raw/sample_resume.pdf"
    extracted = extract_text_from_pdf(path)
    if extracted.startswith("Error:"):
        print(extracted)
    else:
        print(f"PDF extraction completed. Characters extracted: {len(extracted)}")
