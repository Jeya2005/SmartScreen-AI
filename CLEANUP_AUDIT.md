# SmartScreen AI — Cleanup Audit Report

**Date:** 2026-11-20  
**Repository:** D:\SmartScreen AI  
**Auditor:** OpenCode Agent  

---

## 1. Current Repository Structure (Pre-Cleanup)

### Total Files: ~200+ source/config files (excluding `__pycache__`, `node_modules`, `dist`, `.git`, logs, uploads)

### Directory Breakdown

```
SmartScreen AI/
├── Root level: ~40 files
├── api/ (FastAPI backend): ~15 files
├── app/ (Production services): 2 files
├── configs/: 4 files
├── core/: 4 files
├── data/
│   ├── external/: ~10 CSV files + ~150+ downloaded/archived datasets
│   └── sources/: 7 files
├── docs/reports/: ~25 markdown/JSON reports
├── experiments/: ~80+ files (multiple experiment directories)
├── frontend/ (React + TypeScript + Vite): ~100 files
├── logs/: 5 files
├── models/: ~8 files + 6 artifact files
├── nlp/: ~6 files
├── pages/ (Streamlit pages): 7 files
├── services/: ~5 files
├── state/: 2 files
├── ui/ (Streamlit UI components): ~20 files
├── uploads/: 2 user files
└── tests/: ~30 test files + fixtures
```

---

## 2. Confirmed Application Entry Points

### Backend (FastAPI)
- **Primary:** `api/main.py` → `uvicorn api.main:app --host 127.0.0.1 --port 8000`
- **Routes:** `/screen/resume`, `/screen/batch`, `/screen/batch-zip`, `/dashboard/*`, `/health`, `/model/reload`, `/config`, `/auth/*`
- **Dependencies:** `api.dependencies.py` loads `app/services.py` (production) or `app/services_experimental.py` (experimental)

### Frontend (React + Vite)
- **Primary:** `frontend/` → `npm run dev` (port 5173) / `npm run build`
- **Entry:** `frontend/src/main.tsx` → `App.tsx` with React Router
- **API Client:** `frontend/src/api/client.ts` → talks to FastAPI on port 8000

### Streamlit (Legacy - NOT primary anymore)
- **Entry:** `streamlit_app.py` → `streamlit run streamlit_app.py` (port 8501)
- **Pages:** `pages/single_resume.py`, `pages/batch_screening.py`, `pages/dashboard.py`, `pages/settings.py`, `pages/help.py`
- **Status:** Kept for reference but NOT the production UI

### Model Training
- **Entry:** `python -m models.train_model`
- **Artifacts:** `models/artifacts/` (6 files: classifier, vectorizer, scaler, encoder, category_mapping, training_meta, artifact_manifest)

---

## 3. Essential Runtime Files — MUST KEEP

### Core Application Files
| File | Purpose |
|------|---------|
| `api/main.py` | FastAPI app entry point |
| `api/routes/screening.py` | Resume screening endpoints |
| `api/routes/dashboard.py` | Dashboard stats/history endpoints |
| `api/routes/health.py` | Health check & model reload |
| `api/routes/config.py` | Config & upload capabilities |
| `api/routes/auth.py` | Authentication endpoints |
| `api/dependencies.py` | Backend loader, file validation |
| `api/auth.py` | Local authentication (PBKDF2) |
| `api/schemas.py` | Pydantic request/response models |
| `api/upload_security.py` | Upload validation & ZIP extraction |
| `api/history.py` | Screening history management |
| `app/services.py` | **Production inference pipeline** |
| `services/backend.py` | Streamlit backend wrapper |
| `services/batch_processor.py` | Concurrent batch processing |
| `services/async_backend.py` | Async adapter for FastAPI |
| `services/file_watcher.py` | File watching for live dashboard |
| `state/session.py` | Session state management |
| `models/artifact_contract.py` | Artifact manifest validation |
| `models/legacy_artifact_contract.py` | Legacy v1 manifest validation |
| `models/preprocessing.py` | Text cleaning (must match training) |
| `models/role_taxonomy.py` | Canonical 34-role taxonomy |
| `models/dataset_provenance.py` | Dataset fingerprinting/licensing |
| `models/evaluation.py` | Calibration/abstention/fairness metrics |
| `nlp/extractor.py` | Feature extraction (name, email, skills, etc.) |
| `nlp/enhanced_extractor.py` | Nemotron Parse enhanced extraction |
| `nlp/skill_matcher.py` | PhraseMatcher-based skill detection |
| `nlp/explainer.py` | Human-readable explanations |
| `nlp/jd_requirements.py` | JD requirement extraction |
| `nlp/requirement_evidence.py` | Evidence building for ranking |
| `nlp/ranking_explainer.py` | Ranking comparison explanations |
| `nlp/nemotron_parse.py` | Document structure parsing |
| `nlp/spacy_loader.py` | spaCy model loader |
| `core/okf_builder.py` | OKF profile builder |
| `core/okf_schema.py` | OKF dataclasses |
| `core/temp_files.py` | Temp file tracking |
| `scripts/parse_pdf.py` | PyMuPDF text extraction |
| `scripts/parse_docx.py` | python-docx extraction |
| `scripts/ocr_image.py` | Tesseract OCR |
| `scripts/clean_text.py` | Text cleaning (inference) |
| `configs/model_config.yaml` | **Skill ontology + model/app settings** |
| `configs/local_auth.json` | Authentication config (REQUIRED) |
| `configs/dataset_license_registry.json` | Dataset licensing evidence |
| `configs/legacy_taxonomy_migration_v1_to_v2.json` | Legacy→v2 mapping |

### Model Artifacts (Production) — MUST KEEP
| File | Purpose |
|------|---------|
| `models/artifacts/category_classifier.joblib` | RandomForest classifier |
| `models/artifacts/tfidf_vectorizer.joblib` | TF-IDF vectorizer (6000 features) |
| `models/artifacts/sbert_scaler.joblib` | StandardScaler for SBERT embeddings |
| `models/artifacts/label_encoder.joblib` | LabelEncoder (29 classes v1) |
| `models/artifacts/category_mapping.joblib` | Category mapping |
| `models/artifacts/training_meta.json` | Training metadata |
| `models/artifacts/artifact_manifest.json` | **Signed manifest with SHA256 hashes** |

### Frontend Files — MUST KEEP
| Path | Purpose |
|------|---------|
| `frontend/package.json` | Dependencies & scripts |
| `frontend/package-lock.json` | Lockfile |
| `frontend/tsconfig*.json` | TypeScript config |
| `frontend/vite.config.ts` | Vite config |
| `frontend/src/` | Complete React application |
| `frontend/public/` | Static assets |
| `frontend/tests/` | Unit/integration/E2E tests |

### Data Files — MUST KEEP
| File | Purpose |
|------|---------|
| `data/external/Resume.csv` | Training data (referenced in README) |
| `data/external/UpdatedResumeDataSet.csv` | Training data (referenced in README) |
| `data/external/combined_resumes.csv` | Training data (referenced in README) |
| `data/sources/manifest.json` | Data source manifest |
| `data/sources/manifests/manifest.json` | Data source manifests |
| `logs/screening_history.json` | Screening history (runtime data) |
| `uploads/` | User uploaded files (runtime data) |

### Documentation — MUST KEEP
| File | Purpose |
|------|---------|
| `README.md` | Main documentation |
| `AGENTS.md` | Engineering instructions |
| `Dockerfile` | Container build |
| `requirements.txt` | Python dependencies |
| `PATCH_MANIFEST.json` | Patch verification |

---

## 4. Files Proposed for Removal

### A. Obsolete Experiment Scripts (One-time dataset building/inspection)
| File | Reason |
|------|--------|
| `build_final*.py` (4 files) | Old corpus building scripts, superseded by `models/train_model.py` |
| `build_curated*.py` (4 files) | Old curated dataset scripts |
| `check_*.py` (20+ files) | One-time dataset/HF API/credential validation scripts |
| `check_v2_model.py` | Old model validation |
| `verify_artifacts.py` | One-time artifact verification |
| `final_check.py` | One-time validation |
| `train_model_updated.py` | Duplicate/old training script |

### B. Old Smoke Test Variants
| File | Reason |
|------|--------|
| `smoke_test.py` | Old smoke test |
| `smoke_test_fixed.py` | Fixed variant |
| `smoke_test_final.py` | Final variant |
| `run_smoke.bat` / `run_smoke_test.bat` | Windows batch runners |
| `check_torch_version.bat` / `check_torch.py` | One-time torch check |

### C. Experimental Backend (Not production)
| File | Reason |
|------|--------|
| `app/services_experimental.py` | Experimental 34-role model (synthetic data) |
| `api/dependencies_experimental.py` | Experimental dependencies loader |
| `api/main_experimental.py` | Experimental API entry point |
| `api/routes/config.py.bak` | Backup of old config route |
| `api/routes/dashboard.py.bak` | Backup of old dashboard route |

### D. Legacy Streamlit Pages (Backup)
| File | Reason |
|------|--------|
| `pages/batch_screening_backup.py` | Backup of batch page |

### E. Experiment Directories (Complete)
| Directory | Reason |
|-----------|--------|
| `experiments/tech_role_classifier_v2_audit_20261014/` | Old audit |
| `experiments/phase45_audit/` | Old audit |
| `experiments/phase2c_recovery/` | Recovery data |
| `experiments/deadline_baseline_20261015/` | **EXCEPT artifacts** - synthetic model experiment |
| `experiments/tech_role_classifier_v2/` | Old training run |
| `experiments/phase2_master/` | Phase 2 data |
| `experiments/role_class_v1/` | V1 experiment |
| `experiments/scripts/` | Experiment scripts |

**Exception:** `experiments/deadline_baseline_20261015/artifacts/` - Keep if referenced by experimental backend, but experimental backend is being removed.

### F. Downloaded/Archived Datasets (Not used by production)
| Path | Reason |
|------|--------|
| `data/external/downloads/` | ~150+ files - raw downloads, not used at runtime |
| `data/external/archives/` | ~10+ zip archives - not used at runtime |
| `data/external/data job posts.csv` | Job postings, not resume data |
| `data/external/combined_resumes.csv` | May be derived - verify if source |

**Keep:** `data/external/Resume.csv`, `data/external/UpdatedResumeDataSet.csv` (referenced in README as training data sources)

### G. Documentation/Reports (Historical)
| File | Reason |
|------|--------|
| `README_CONFIG_AUTH_FIX.md` | Temporary fix documentation |
| `README_DASHBOARD_FIX.md` | Temporary fix documentation |
| `docs/reports/*.md` (25 files) | Historical experiment reports |
| `reports/legacy_taxonomy_migration.json` | Duplicate of configs/ file |

### H. Generated/Cache Files
| Pattern | Action |
|---------|--------|
| `__pycache__/` | Remove all |
| `.pytest_cache/` | Remove |
| `frontend/dist/` | Remove (build output) |
| `frontend/node_modules/` | Remove (dependencies) |
| `frontend/test-results/` | Remove |
| `frontend/playwright-report/` | Remove |
| `logs/*.log` (except screening_history.json) | Remove/rotate |

---

## 5. Files with Uncertain Purpose — KEEP (Conservative)

| File | Why Uncertain | Decision |
|------|---------------|----------|
| `with_server.py` | May be dev server helper | KEEP |
| `streamlit_app.py` | Legacy UI entry point | KEEP (reference) |
| `pages/*.py` (5 pages) | Streamlit UI pages | KEEP (legacy) |
| `models/train_model.py` | Training pipeline | KEEP |
| `models/create_legacy_v1_manifest.py` | Manifest creation | KEEP |
| `models/audit_legacy_taxonomy.py` | Taxonomy audit | KEEP |
| `models/promote_candidate.py` | Model promotion | KEEP |
| `models/legacy_artifact_contract.py` | Legacy validation | KEEP |
| `data/sources/*.py` (6 files) | Data source adapters | KEEP |
| `tests/*.py` (30 files) | Test suite | KEEP |
| `ui/` (20 files) | Streamlit UI components | KEEP |
| `core/` (4 files) | Shared utilities | KEEP |

---

## 6. Cleanup Plan

### Stage 1: Remove Obsolete Root Scripts (~30 files)
- All `build_*.py`, `check_*.py`, `smoke_test*.py`, `verify_artifacts.py`, `final_check.py`, `train_model_updated.py`
- Batch files: `run_smoke.bat`, `run_smoke_test.bat`, `check_torch_version.bat`

### Stage 2: Remove Experimental Backend (4 files)
- `app/services_experimental.py`
- `api/dependencies_experimental.py`
- `api/main_experimental.py`
- `api/routes/*.bak` (2 files)

### Stage 3: Remove Legacy Streamlit Backup (1 file)
- `pages/batch_screening_backup.py`

### Stage 4: Remove Experiment Directories (7 directories, ~80+ files)
- `experiments/tech_role_classifier_v2_audit_20261014/`
- `experiments/phase45_audit/`
- `experiments/phase2c_recovery/`
- `experiments/deadline_baseline_20261015/` (entire - experimental artifacts not needed)
- `experiments/tech_role_classifier_v2/`
- `experiments/phase2_master/`
- `experiments/role_class_v1/`
- `experiments/scripts/`

### Stage 5: Remove Downloaded/Archived Datasets
- `data/external/downloads/` (entire)
- `data/external/archives/` (entire)
- `data/external/data job posts.csv`

### Stage 6: Remove Temporary Documentation (2 files)
- `README_CONFIG_AUTH_FIX.md`
- `README_DASHBOARD_FIX.md`

### Stage 7: Remove Historical Reports (25 files)
- `docs/reports/*.md` (all)
- `reports/legacy_taxonomy_migration.json` (duplicate)

### Stage 8: Clean Generated/Cache Directories
- All `__pycache__/`
- `.pytest_cache/`
- `frontend/dist/`, `frontend/node_modules/`, `frontend/test-results/`, `frontend/playwright-report/`
- `logs/*.log` (keep `screening_history.json`, `screening_history_experimental.json`)

### Stage 9: Consolidate Duplicate Configs
- `configs/legacy_taxonomy_migration_v1_to_v2.json` and `models/legacy_taxonomy_migration_v1_to_v2.json` → **Keep both** (different import paths)

---

## 7. Expected Results

| Metric | Before | After | Reduction |
|--------|--------|-------|-----------|
| Root Python scripts | ~40 | ~10 | -75% |
| Experiment directories | 7 dirs (~80 files) | 0 | -100% |
| Downloaded datasets | ~200 files | 0 | -100% |
| Backup/temp files | ~10 | 0 | -100% |
| Total source/config files | ~200 | ~120 | -40% |
| Disk space (est.) | ~500 MB | ~50 MB | -90% |

---

## 8. Validation Checklist (Post-Cleanup)

- [ ] `python -m uvicorn api.main:app --reload` starts successfully
- [ ] `streamlit run streamlit_app.py` starts successfully (legacy UI)
- [ ] `cd frontend && npm run dev` starts successfully
- [ ] `python -m models.train_model --audit-only` runs without error
- [ ] Health endpoint returns `healthy: true`
- [ ] Single resume screening works via API
- [ ] Batch screening works via API
- [ ] Dashboard stats/history work
- [ ] Authentication works
- [ ] Model artifacts load (SHA256 verified)
- [ ] All pytest tests pass (or at least core tests)

---

## 9. Backup Strategy

Before deletion, create a timestamped backup outside the project:
```
D:\SmartScreen AI_backup_20261120\
```

This allows recovery if any file was incorrectly classified.

---

**Prepared by:** OpenCode Agent  
**Status:** Ready for execution upon approval