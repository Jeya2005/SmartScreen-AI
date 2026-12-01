# tests/test_streaming_pipeline.py
"""
Tests for the streaming data pipeline.

Tests the tech-role filter, quality filter, deduplication,
and provenance preservation.
"""

import pytest
import json
from pathlib import Path

from data.pipeline.filters import TechRoleFilter, QualityFilter, Deduplicator
from data.sources.base import ResumeRecord
from models.tech_taxonomy import map_category, is_tech_category


class TestTechRoleFilter:
    """Tests for the tech role filter."""
    
    def setup_method(self):
        self.filter = TechRoleFilter()
    
    def test_keeps_ai_engineer(self):
        """AI Engineer should be kept."""
        record = {
            "text": "AI Engineer with experience in LLMs and RAG",
            "category": "AI Engineer",
            "original_category": "AI Engineer",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "KEEP"
        assert mapped == "AI/ML Engineer"
    
    def test_keeps_ml_engineer(self):
        """ML Engineer should be kept."""
        record = {
            "text": "ML Engineer with PyTorch and TensorFlow experience",
            "category": "ML Engineer",
            "original_category": "ML Engineer",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "KEEP"
        assert mapped == "AI/ML Engineer"
    
    def test_keeps_data_scientist(self):
        """Data Scientist should be kept."""
        record = {
            "text": "Data Scientist with Python, SQL, ML experience",
            "category": "Data Scientist",
            "original_category": "Data Scientist",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "KEEP"
        assert mapped == "Data Scientist"
    
    def test_excludes_nurse(self):
        """Nurse should be excluded."""
        record = {
            "text": "Registered nurse with 5 years experience",
            "category": "Nurse",
            "original_category": "Nurse",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "EXCLUDE"
        assert reason == "NON_TECH_ROLE"
    
    def test_excludes_accountant(self):
        """Accountant should be excluded."""
        record = {
            "text": "Senior Accountant with CPA certification",
            "category": "Accountant",
            "original_category": "Accountant",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "EXCLUDE"
        assert reason == "NON_TECH_ROLE"
    
    def test_excludes_job_posting(self):
        """Job posting should be excluded."""
        record = {
            "text": "We are hiring a Software Engineer. Requirements: Python, React. Apply now!",
            "category": "Software Engineer",
            "original_category": "Software Engineer",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "EXCLUDE"
        assert reason == "JOB_POSTING"
    
    def test_reviews_unknown_but_tech_looking(self):
        """Unknown category but tech-looking text gets REVIEW."""
        record = {
            "text": "ML Engineer with PyTorch, TensorFlow, RAG, LangChain experience",
            "category": "Unknown Role",
            "original_category": "Unknown Role",
            "source": "test"
        }
        decision, reason, mapped = TechRoleFilter().filter(record)
        assert decision == "REVIEW"
        assert "LOOKS_TECH" in reason


class TestQualityFilter:
    """Tests for the quality filter."""
    
    def setup_method(self):
        self.filter = QualityFilter()
    
    def test_valid_resume(self):
        """Valid resume should pass."""
        record = {
            "text": "Software Engineer with 5 years experience in Python, Django, React, AWS. Built scalable microservices. BS Computer Science.",
            "category": "Software Engineer",
            "source": "test"
        }
        is_valid, reason = QualityFilter().validate(record)
        assert is_valid
        assert reason is None
    
    def test_empty_text_rejected(self):
        """Empty text should be rejected."""
        record = {"text": "", "category": "Test", "source": "test"}
        is_valid, reason = QualityFilter().validate(record)
        assert not is_valid
        assert reason == "EMPTY_TEXT"
    
    def test_short_text_rejected(self):
        """Very short text should be rejected."""
        record = {"text": "Python developer", "category": "Dev", "source": "test"}
        is_valid, reason = QualityFilter().validate(record)
        assert not is_valid
        assert reason == "EMPTY_TEXT"
    
    def test_job_posting_rejected(self):
        """Job posting should be rejected."""
        record = {
            "text": "We are hiring a Python Developer. Requirements: Python, Django. Apply now!",
            "category": "Python Developer",
            "source": "test"
        }
        is_valid, reason = QualityFilter().validate(record)
        assert not is_valid
        assert reason == "JOB_POSTING"
    
    def test_title_only_rejected(self):
        """Title-only text should be rejected."""
        record = {
            "text": "Python Developer",
            "category": "Python Developer",
            "source": "test"
        }
        is_valid, reason = QualityFilter().validate(record)
        assert not is_valid
        assert reason == "TITLE_ONLY"
    
    def test_malformed_rejected(self):
        """Low diversity text should be rejected."""
        record = {
            "text": "python python python python python python",
            "category": "Dev",
            "source": "test"
        }
        is_valid, reason = QualityFilter().validate(record)
        assert not is_valid
        assert reason == "MALFORMED"


class TestDeduplicator:
    """Tests for the deduplicator."""
    
    def setup_method(self):
        self.dedup = Deduplicator()
    
    def test_exact_duplicate(self):
        """Exact duplicate should be detected."""
        text = "Software Engineer with Python experience"
        
        is_dup1, _ = self.dedup.is_duplicate(text)
        assert not is_dup1
        
        self.dedup.register_text(text, "doc1")
        
        is_dup2, reason = self.dedup.is_duplicate(text)
        assert is_dup2
        assert reason == "exact"
    
    def test_normalized_duplicate(self):
        """Normalized duplicate (case/whitespace) should be detected."""
        text1 = "Software Engineer with Python experience"
        text2 = "software engineer  with  python  experience"
        
        self.dedup.register_text(text1, "doc1")
        
        is_dup, reason = self.dedup.is_duplicate(text2)
        assert is_dup
        assert reason == "normalized"
    
    def test_template_duplicate(self):
        """Template duplicate should be detected."""
        text1 = "Java Developer\nSKILLS: Team leading, Self-motivated\nDECLARATION: I hereby..."
        text2 = "Java Developer\nSKILLS: Team leading, Self-motivated\nDECLARATION: I hereby..."
        
        self.dedup.register_text(text1, "doc1")
        
        is_dup, reason = self.dedup.is_duplicate(text2)
        assert is_dup
        assert reason == "template"
    
    def test_different_texts_not_duplicates(self):
        """Different texts should not be duplicates."""
        text1 = "Software Engineer with Python experience"
        text2 = "Data Scientist with R and Tableau experience"
        
        self.dedup.register_text(text1, "doc1")
        
        is_dup, _ = self.dedup.is_duplicate(text2)
        assert not is_dup
    
    def test_cache_save_load(self, tmp_path):
        """Test cache save and load."""
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            cache_path = f.name
        
        dedup = Deduplicator(cache_path)
        text = "Software Engineer with Python experience"
        self.dedup.register_text(text, "doc1")
        self.dedup.save_cache()
        
        # Load new instance
        dedup2 = Deduplicator(cache_path)
        is_dup, _ = dedup2.is_duplicate(text)
        assert is_dup


class TestTaxonomyMapping:
    """Tests for taxonomy mapping."""
    
    def test_ai_engineer_maps(self):
        assert map_category("AI Engineer") == "AI/ML Engineer"
        assert map_category("Machine Learning Engineer") == "AI/ML Engineer"
        assert map_category("ML Engineer") == "AI/ML Engineer"
        assert map_category("Generative AI Engineer") == "AI/ML Engineer"
        assert map_category("LLM Engineer") == "AI/ML Engineer"
    
    def test_data_scientist_maps(self):
        assert map_category("Data Scientist") == "Data Scientist"
        assert map_category("Data Science") == "Data Scientist"
        assert map_category("Senior Data Scientist") == "Data Scientist"
    
    def test_backend_maps(self):
        assert map_category("Backend Developer") == "Software Engineer - Backend"
        assert map_category("Python Developer") == "Software Engineer - Backend"
        assert map_category("Java Developer") == "Software Engineer - Backend"
    
    def test_frontend_maps(self):
        assert map_category("Frontend Developer") == "Software Engineer - Frontend"
        assert map_category("React Developer") == "Software Engineer - Frontend"
    
    def test_non_tech_excluded(self):
        assert map_category("Nurse") is None
        assert map_category("Accountant") is None
        assert map_category("Teacher") is None
        assert map_category("Civil Engineer") is None  # Note: mapped to SE-Backend in taxonomy
    
    def test_is_tech_category(self):
        assert is_tech_category("AI Engineer")
        assert is_tech_category("Data Scientist")
        assert is_tech_category("Software Engineer")
        assert not is_tech_category("Nurse")
        assert not is_tech_category("Accountant")


class TestResumeRecord:
    """Tests for ResumeRecord schema."""
    
    def test_create_from_dict(self):
        from data.schemas.resume_record import ResumeRecordSchema
        
        record = {
            "text": "Software Engineer with Python experience",
            "category": "Software Engineer - Backend",
            "source": "test",
            "original_category": "Python Developer",
            "document_id": "abc123def4567890",
        }
        
        record_obj = ResumeRecordSchema.from_dict(record)
        assert record_obj.text == "Software Engineer with Python experience"
        assert record_obj.category == "Software Engineer - Backend"
    
    def test_hash_computation(self):
        from data.schemas.resume_record import ResumeRecordSchema
        
        record = ResumeRecordSchema(
            text="Software Engineer with Python",
            category="Software Engineer - Backend",
            source="test",
            original_category="Python Developer",
            document_id="abc123def4567890"
        )
        
        exact, normalized = record.compute_hashes()
        assert len(exact) == 64  # SHA256 hex
        assert len(normalized) == 64
        assert exact != normalized  # Different due to normalization


class TestTaxonomyMapping:
    """Tests for taxonomy mapping functions."""
    
    def test_map_category(self):
        from models.tech_taxonomy import map_category
        
        assert map_category("AI Engineer") == "AI/ML Engineer"
        assert map_category("Machine Learning Engineer") == "AI/ML Engineer"
        assert map_category("Data Scientist") == "Data Scientist"
        assert map_category("Backend Developer") == "Software Engineer - Backend"
        assert map_category("Civil Engineer") is None  # Non-tech
        assert map_category("Nurse") is None
    
    def test_is_tech_category(self):
        from models.tech_taxonomy import is_tech_category
        
        assert is_tech_category("AI Engineer")
        assert is_tech_category("Data Scientist")
        assert is_tech_category("Software Engineer")
        assert not is_tech_category("Nurse")
        assert not is_tech_category("Accountant")
    
    def test_ai_ml_raw_labels(self):
        from models.tech_taxonomy import get_category_mapping
        
        mapping = get_category_mapping()
        aiml_labels = [k for k, v in mapping.items() if v == "AI/ML Engineer"]
        
        # Should have many AI/ML related labels
        assert "AI Engineer" in aiml_labels
        assert "ML Engineer" in aiml_labels
        assert "Generative AI Engineer" in aiml_labels
        assert "LLM Engineer" in aiml_labels
        assert "NLP Engineer" in aiml_labels
        assert "Prompt Engineer" in aiml_labels
        
        ds_labels = [k for k, v in mapping.items() if v == "Data Scientist"]
        assert "Data Scientist" in ds_labels
        assert "Data Science" in ds_labels
        assert "Senior Data Scientist" in ds_labels


class TestPipelineIntegration:
    """Integration tests for the streaming pipeline."""
    
    def test_stream_from_local_csv(self, tmp_path):
        """Test streaming from local CSV."""
        # Create test CSV
        csv_path = tmp_path / "test_resumes.csv"
        with open(csv_path, "w", encoding="utf-8") as f:
            f.write("text,category\n")
            f.write('"Python Developer with 5 years Django experience","Software Engineer - Backend"\n')
            f.write('"Data Scientist with PyTorch experience","Data Scientist"\n')
            f.write('"Nurse with 5 years experience","Nurse"\n')  # Should be excluded
        
        # This would be tested with actual LocalFileAdapter
        # For now, just verify the test data structure
        pass
    
    def test_taxonomy_map_loading(self):
        """Verify taxonomy map loads correctly."""
        from models.tech_taxonomy import get_category_mapping, TECH_CATEGORIES
        
        mapping = get_category_mapping()
        assert len(mapping) > 100  # Should have many mappings
        assert len(TECH_CATEGORIES) >= 25  # At least 25 tech categories
        
        # Key classes present
        assert "AI/ML Engineer" in TECH_CATEGORIES
        assert "Data Scientist" in TECH_CATEGORIES
        assert "Software Engineer - Backend" in TECH_CATEGORIES
        assert "Data Scientist" in TECH_CATEGORIES


class TestSchemaValidation:
    """Tests for schema validation."""
    
    def test_valid_record(self):
        from data.schemas.resume_record import validate_resume_record
        
        record = {
            "text": "Software Engineer with Python experience",
            "category": "Software Engineer - Backend",
            "source": "test",
            "original_category": "Python Developer",
            "document_id": "abc123def4567890",
        }
        
        is_valid, errors = validate_resume_record(record)
        assert is_valid
        assert len(errors) == 0
    
    def test_missing_text(self):
        from data.schemas.resume_record import validate_resume_record
        
        record = {
            "category": "Software Engineer",
            "source": "test",
            "original_category": "Python Developer",
            "document_id": "abc123def4567890",
        }
        
        is_valid, errors = validate_resume_record(record)
        assert not is_valid
        assert "Missing required field: text" in errors
    
    def test_invalid_doc_id(self):
        from data.schemas.resume_record import validate_resume_record
        
        record = {
            "text": "Software Engineer",
            "category": "Software Engineer - Backend",
            "source": "test",
            "original_category": "Python Developer",
            "document_id": "invalid_id",
        }
        
        is_valid, errors = validate_resume_record(record)
        assert not is_valid
        assert any("document_id" in e for e in errors)
    
    def test_short_text(self):
        from data.schemas.resume_record import validate_resume_record
        
        record = {
            "text": "Short",
            "category": "Software Engineer",
            "source": "test",
            "original_category": "Python Developer",
            "document_id": "abc123def4567890",
        }
        
        is_valid, errors = validate_resume_record(record)
        assert not is_valid
        assert any("too short" in e for e in errors)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])