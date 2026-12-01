# scripts/clean_text.py
"""
Clean resume text for inference — MUST match models/train_model.py clean_text exactly.

Training preprocessing (models/train_model.py:clean_text):
1. Remove explicitly labelled identifying fields (name, email, phone, address, location) by line
2. Remove URLs
3. Remove email addresses
4. Remove phone numbers
5. Remove non-printable control chars (Cc category) EXCEPT newline and tab
6. Collapse all whitespace (including newlines/tabs) to single space
"""
import re
import unicodedata


def clean_resume_text(text):
    if text is None:
        return ""
    value = str(text)
    # Remove explicitly labelled identifying fields before flattening lines.
    value = re.sub(
        r"(?im)^\s*(?:name|email|e-mail|phone|mobile|telephone|address|location)\s*[:=-].*(?:\r?\n|$)",
        " ", value,
    )
    value = re.sub(r"https?://\S+|www\.\S+", " ", value)
    value = re.sub(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b", " ", value)
    value = re.sub(r"(\+?\d[\d\s\-().]{7,}\d)", " ", value)
    # Remove non-printable control chars (Cc category) EXCEPT newline and tab
    value = "".join(ch for ch in value if unicodedata.category(ch) != "Cc" or ch in "\n\t")
    return re.sub(r"\s+", " ", value).strip()


if __name__ == '__main__':
    tests = [
        "John   Doe\nEmail: john.doe@example.com\nhttps://johndoe.dev\n123-456-7890",
        "Vansh Rajput — Python Developer at MIT-ADT University, Pune",
        "Müller, José and Søren — machine learning engineers",
        "PROFILE\nDeveloped scalable web applications using Python.\nSKILLS\nPython. Designed REST APIs.",
        "Name: John Doe\nEmail: john@example.com\nPython Developer",
    ]
    for t in tests:
        print(f"IN : {t!r}")
        print(f"OUT: {clean_resume_text(t)!r}\n")