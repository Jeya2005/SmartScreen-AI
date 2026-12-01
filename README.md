# SmartScreen AI

An intelligent resume screening platform that classifies resumes into job categories, extracts skills, matches against job descriptions, and identifies skill gaps — all powered by a hybrid SBERT + TF-IDF ML pipeline.

---

## Features

- **Multi-format parsing**: PDF (PyMuPDF), DOCX (python-docx), Images (Tesseract OCR)
- **Smart text cleaning**: Removes URLs, emails, phones while preserving Unicode names
- **Skill extraction**: Config-driven ontology (YAML) with 600+ skills across 8 categories
- **Classification**: Hybrid SBERT embeddings + TF-IDF (LinearSVC, LogisticRegression, RF, MLP)
- **Explainability**: Coefficient × TF-IDF weights for prediction drivers
- **JD Matching**: Semantic similarity via SBERT cosine
- **Skill Gap Analysis**: Resume skills vs. JD requirements (phrase-aware)
- **Dashboard**: Live analytics, category distribution, skill trends, history
- **Batch Processing**: Screen up to 50 resumes, ranked by JD match or confidence
- **Modern UI**: Professional Streamlit UI with dark theme, real-time progress, interactive charts

---

## Quick Start

### 1. Install Dependencies

```bash
# Install PyTorch with CUDA first (adjust for your CUDA version)
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install remaining dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Windows: Install Tesseract from https://github.com/UB-Mannheim/tesseract/wiki
# Ubuntu: sudo apt install tesseract-ocr
```

### 2. Prepare Training Data

Place labeled CSV files in `data/external/` with columns:
- `text` / `Resume` / `Resume_str` — resume text
- `category` / `Category` / `Title` — job category label

Supported filenames (auto-detected):
- `combined_resumes.csv`
- `Resume.csv`
- `UpdatedResumeDataSet.csv`
- `data job posts.csv`

### 3. Train the Model

```bash
# Full training with MLflow tracking
python -m models.train_model

# Without MLflow
python -m models.train_model --no-mlflow
```

Artifacts saved to `models/artifacts/`:
- `category_classifier.joblib`
- `tfidf_vectorizer.joblib`
- `sbert_scaler.joblib`
- `label_encoder.joblib`
- `training_meta.json`

### 4. Run the App

```bash
# Streamlit UI (primary) — Professional dark-theme dashboard
streamlit run streamlit_app.py
# Opens at http://localhost:8501

# FastAPI REST API (optional)
python -m uvicorn api.main:app --reload
# Opens at http://localhost:8000
# API docs at http://localhost:8000/docs
```

---

## Project Structure

```
smart_screen_ai/
├── api/                       # FastAPI REST API
│   ├── main.py                # FastAPI app + routing
│   ├── dependencies.py        # Backend loading, file validation
│   ├── routes/
│   │   ├── screening.py       # /screen/resume, /screen/batch, /screen/batch-zip
│   │   ├── dashboard.py       # /dashboard/stats, /dashboard/history
│   │   └── health.py          # /health, /model/reload
│   └── schemas.py             # Pydantic request/response models
├── app/
│   └── services.py            # Core inference pipeline (ML pipeline)
├── nlp/
│   ├── extractor.py           # Feature extraction (name, email, skills, etc.)
│   ├── skill_matcher.py       # PhraseMatcher-based skill detection
│   └── explainer.py           # SHAP-style coefficient × TF-IDF explanations
├── scripts/
│   ├── parse_pdf.py           # PDF text extraction (PyMuPDF)
│   ├── parse_docx.py          # DOCX text extraction (python-docx)
│   ├── ocr_image.py           # Image OCR via Tesseract
│   ├── clean_text.py          # Text cleaning
│   ├── preprocess_all.py      # Batch preprocessing
│   └── label_new_data.py      # Auto-label with trained model
├── models/
│   ├── train_model.py         # Production training pipeline
│   ├── evaluate_model.py      # Model evaluation
│   ├── fairness_check.py      # SHAP explainability
│   └── artifacts/             # Trained model artifacts
├── nlp/
│   ├── extractor.py           # Feature extraction
│   ├── skill_matcher.py       # Skill detection
│   └── explainer.py           # Explanation generation
├── ui/                        # Streamlit UI components
│   ├── components.py          # Reusable UI components (metrics, badges, tables)
│   ├── charts.py              # Altair chart builders
│   ├── step_indicator.py      # Pipeline progress visualization
│   ├── auto_refresh.py        # Live dashboard auto-refresh
│   └── custom/                # CCv2 custom components
│       ├── confidence_gauge.py
│       ├── skill_network.py
│       └── resume_timeline.py
├── pages/                     # Streamlit pages
│   ├── single_resume.py       # Single resume screening
│   ├── batch_screening.py     # Batch screening with live progress
│   └── dashboard.py           # Analytics dashboard
├── services/                  # Backend services
│   ├── backend.py             # Sync backend wrapper
│   ├── batch_processor.py     # Parallel batch processing
│   ├── file_watcher.py        # File system polling for live updates
│   └── async_backend.py       # Async processing with callbacks
├── state/
│   └── session.py             # Session state management + TTL
├── configs/
│   └── model_config.yaml      # Skill ontology + model settings
├── data/
│   ├── external/              # Training CSVs (user-provided)
│   ├── raw/                   # Raw resume files
│   └── processed/             # Cleaned JSON files
├── configs/
│   └── model_config.yaml      # Skill ontology + model settings
├── logs/
│   └── screening_history.json # Dashboard data
├── models/
│   └── artifacts/             # Trained model artifacts
├── .streamlit/
│   └── config.toml            # Streamlit theme (dark, Inter + JetBrains Mono)
├── streamlit_app.py           # Streamlit entry point (multi-page)
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## Configuration

Edit `configs/model_config.yaml` to customize:

- **Skill ontology**: Add/remove skills per category (no code changes)
- **Model settings**: SBERT model, TF-IDF features, confidence threshold
- **Training params**: CV folds, test size, min samples per class
- **App settings**: Upload limits, batch size, history retention

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Health check |
| `/model/reload` | POST | Reload model artifacts |
| `/screen/resume` | POST | Single resume screening |
| `/screen/batch` | POST | Batch screening (files) |
| `/screen/batch-zip` | POST | Batch screening (ZIP archive) |
| `/dashboard/stats` | GET | Dashboard statistics |
| `/dashboard/history` | GET | Screening history (paginated) |

---

## UI Overview

### Streamlit UI (Primary)

Professional dark-theme data-dense dashboard with:

- **Single Resume**: Split view (38% upload / 62% results) with animated confidence gauges, step-by-step pipeline visualization, skill gap analysis, SHAP explanations
- **Batch Screening**: Real-time per-file progress with cancel support, sortable/filterable results table with progress columns, CSV export
- **Dashboard**: Live auto-refresh (5s–60s), KPI cards with sparklines, interactive Altair charts (category, skills, confidence, volume), file-watching for instant updates

---

## Batch Processing

```bash
# Preprocess raw resumes in data/raw/
python -m scripts.preprocess_all

# Auto-label with trained model
python -m scripts.label_new_data
# Outputs: data/labeled/pseudo_labeled_resumes.csv
```

---

## Model Evaluation

```bash
# Evaluate on test split
python -m models.evaluate_model

# SHAP explainability report
python -m models.fairness_check
# Outputs: models/reports/shap_summary.png, shap_top_features.txt
```

---

## Requirements

- Python 3.10+
- PyTorch (CUDA recommended)
- 8 GB RAM minimum
- Tesseract OCR (for image parsing)

---

## License

MIT License