"""Privacy-conscious OCR for image-based resumes (PNG and JPEG)."""
from __future__ import annotations

import logging
import os
import platform
import shutil
import threading

import pytesseract
from PIL import Image, ImageFilter, ImageOps

logger = logging.getLogger(__name__)
_tesseract_lock = threading.Lock()
MAX_IMAGE_PIXELS = 40_000_000

TESSERACT_PATHS = {
    "Windows": [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
        os.path.expandvars(r"%PROGRAMFILES%\Tesseract-OCR\tesseract.exe"),
    ],
    "Linux": ["/usr/bin/tesseract", "/usr/local/bin/tesseract", "/opt/tesseract/bin/tesseract", "/snap/bin/tesseract"],
    "Darwin": ["/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/opt/local/bin/tesseract"],
}


def _find_tesseract() -> str | None:
    path_in_path = shutil.which("tesseract")
    if path_in_path:
        return path_in_path
    for candidate in TESSERACT_PATHS.get(platform.system(), []):
        if candidate and os.path.isfile(candidate):
            return candidate
    return None


def _preprocess_image(image: Image.Image) -> Image.Image:
    if image.mode != "L":
        image = image.convert("L")
    image = ImageOps.autocontrast(image)
    min_dimension = 1000
    if image.width < min_dimension or image.height < min_dimension:
        scale = max(min_dimension / image.width, min_dimension / image.height)
        image = image.resize(
            (max(1, int(image.width * scale)), max(1, int(image.height * scale))),
            Image.Resampling.LANCZOS,
        )
    image = image.filter(ImageFilter.MedianFilter(size=3))
    return image.point(lambda value: 0 if value < 128 else 255, "1")


def extract_text_from_image(image_path: str, tesseract_cmd: str | None = None) -> str:
    """Extract image text without logging the source path, filename, or OCR text."""
    if not os.path.isfile(image_path):
        return "Error: Image file is unavailable."

    command = tesseract_cmd or _find_tesseract()
    if not command:
        return "Error: Tesseract OCR is not installed or could not be located."

    try:
        with Image.open(image_path) as image:
            width, height = image.size
            if width <= 0 or height <= 0 or width * height > MAX_IMAGE_PIXELS:
                return "Error: Image dimensions exceed the safe OCR processing limit."
            image.verify()
    except Exception as exc:
        logger.warning("Image validation failed (%s)", type(exc).__name__)
        return "Error: Image is malformed or unreadable."

    try:
        with Image.open(image_path) as image:
            processed = _preprocess_image(image)

        # pytesseract stores the executable path globally; change it only while
        # holding the lock, and always restore the previous value.
        with _tesseract_lock:
            original_command = pytesseract.pytesseract.tesseract_cmd
            try:
                pytesseract.pytesseract.tesseract_cmd = command
                text = pytesseract.image_to_string(processed, config="--psm 6", timeout=60)
            finally:
                pytesseract.pytesseract.tesseract_cmd = original_command

        logger.debug("Image OCR completed; extracted %d characters", len(text))
        return text if text else "Error: No text was detected in the image."
    except pytesseract.TesseractNotFoundError:
        logger.error("Tesseract executable was not available to the OCR process")
        return "Error: Tesseract OCR could not be started."
    except Exception as exc:
        logger.error("Image OCR failed (%s)", type(exc).__name__)
        return "Error: Image could not be processed by OCR."


if __name__ == "__main__":
    import sys

    path = sys.argv[1] if len(sys.argv) > 1 else "../data/raw/sample_resume.png"
    extracted = extract_text_from_image(path)
    if extracted.startswith("Error:"):
        print(extracted)
    else:
        print(f"Image OCR completed. Characters extracted: {len(extracted)}")
