# pages/help.py
"""Help & Support Page for SmartScreen AI — Stub Implementation."""

import streamlit as st

st.set_page_config(
    page_title="Help & Support | SmartScreen AI",
    page_icon=":material/help:",
    layout="wide",
)

st.title("Help & Support", icon=":material/help:")
st.caption("Get help with SmartScreen AI")

st.divider()

# ─── How SmartScreen Works ────────────────────────────────────────────────────

st.subheader("How SmartScreen Works", icon=":material/psychology:")
st.caption("Understanding the AI-powered screening pipeline")

st.markdown("""
SmartScreen AI uses a hybrid ML pipeline to screen resumes:

1. **Parse** — Extract text from PDF, DOCX, or image files (OCR for images)
2. **Clean** — Normalize text, remove noise, standardize formatting
3. **Extract** — Identify skills, experience, education, contact info
4. **Embed** — Generate SBERT + TF-IDF vector representations
5. **Predict** — Classify resume into job categories with confidence scores
6. **Explain** — Generate feature contribution analysis (Model Feature Contributions)
7. **Match** — Semantic similarity with Job Description (SBERT cosine)
8. **Gap** — Compare resume skills vs. JD requirements
9. **Log** — Save results to screening history for analytics
""")

st.divider()

# ─── Supported Resume Formats ────────────────────────────────────────────────

st.subheader("Supported Resume Formats", icon=":material/description:")
st.caption("File types and limits supported by SmartScreen AI")

format_col1, format_col2 = st.columns(2)
with format_col1:
    st.markdown("""
    **Document Formats**
    - **PDF** — Text extraction via PyMuPDF
    - **DOCX** — Text extraction via python-docx
    
    **Image Formats** (with OCR)
    - **PNG** — Tesseract OCR
    - **JPG / JPEG** — Tesseract OCR
    """)
with format_col2:
    st.markdown("""
    **Limits**
    - Max file size: **16 MB**
    - Max batch size: **50 files**
    - Supported encodings: UTF-8, Latin-1
    """)

st.divider()

# ─── Understanding Confidence ────────────────────────────────────────────────

st.subheader("Understanding Confidence", icon=":material/trending_up:")
st.caption("What the confidence score means")

st.markdown("""
**Classifier Confidence** is the maximum class-probability output returned by the current classifier.

It describes the model's relative preference among its trained labels. It is not established here as a calibrated probability, candidate-fit score, or likelihood of interview success. A high value does not verify the predicted role or the candidate's qualifications. Review the original resume and extracted evidence manually.
""")

st.divider()

# ─── Understanding JD Match ────────────────────────────────────────────────

st.subheader("Understanding JD Match", icon=":material/match_case:")
st.caption("What the Job Description Match score means")

st.markdown("""
**JD Semantic Similarity** is a rescaled SBERT cosine-similarity score between the extracted resume text and the supplied job-description text.

It is a text-similarity signal only. It does not measure requirement coverage, establish proficiency, verify experience, or estimate candidate suitability. Skill-term comparisons are based on extracted terms; an unmatched term may reflect parsing or wording differences and is not proof that the candidate lacks the skill.
""")

st.divider()

# ─── Need Help? ────────────────────────────────────────────────────────────

st.subheader("Need Help?", icon=":material/support:")
st.caption("Get assistance or report issues")

help_col1, help_col2 = st.columns(2)
with help_col1:
    st.markdown("""
    **Documentation**
    - [How SmartScreen Works](#how-smartscreen-works)
    - [Understanding Confidence](#understanding-confidence)
    - [Understanding JD Match](#understanding-jd-match)
    """)
with help_col2:
    st.markdown("""
    **Support**
    - 📧 Email: support@smartscreen.ai
    - 🐛 Report a Bug
    - 💡 Request a Feature
    """)

st.divider()

st.caption("SmartScreen AI v1.0.0 — Smarter Hiring, Brighter Teams.")