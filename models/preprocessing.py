"""Versioned text preprocessing shared by training and inference."""
from __future__ import annotations
import re
import unicodedata

PREPROCESSING_VERSION = "smartscreen_resume_clean_v1"
PREPROCESSING_CONFIG = {
    "version": PREPROCESSING_VERSION,
    "remove_explicit_identity_lines": ["name", "email", "e-mail", "phone", "mobile", "telephone", "address", "location"],
    "remove_urls": True,
    "remove_email_addresses": True,
    "remove_phone_numbers": True,
    "remove_control_characters_except_newline_tab": True,
    "collapse_whitespace": True,
    "unicode_normalization": "none (preserve source text normalization as currently trained)",
}

def clean_resume_text(text: object) -> str:
    if text is None:
        return ""
    value = str(text)
    value = re.sub(r"(?im)^\s*(?:name|email|e-mail|phone|mobile|telephone|address|location)\s*[:=-].*(?:\r?\n|$)", " ", value)
    value = re.sub(r"https?://\S+|www\.\S+", " ", value)
    value = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", " ", value)
    value = re.sub(r"(\+?\d[\d\s\-().]{7,}\d)", " ", value)
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Cc" or ch in "\n\t")
    return re.sub(r"\s+", " ", value).strip()
