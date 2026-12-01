# tests/test_integration.py
"""
Integration tests for the complete resume screening pipeline.
Tests: upload → parse → extract → predict/match → explain
"""
import io
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


# Minimal valid PDF content for testing
MINIMAL_PDF = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [3 0 R] /Count 1 >>
endobj
3 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >>
endobj
4 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td (Test Resume) Tj ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000206 00000 n
trailer
<< /Size 5 /Root 1 0 R >>
startxref
299
%%EOF"""


class TestHealthEndpoints:
    """Test health and model endpoints."""

    def test_health_endpoint(self):
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "healthy" in data
        assert "model_loaded" in data
        assert "artifacts_exist" in data
        assert "device" in data
        assert "message" in data

    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "SmartScreen AI API"
        assert "endpoints" in data
        assert "screen_resume" in data["endpoints"]


class TestSingleResumeScreening:
    """Test single resume screening pipeline."""

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_resume_pdf(self, mock_extract):
        """Test screening a PDF resume."""
        mock_extract.return_value = "John Doe\nPython Developer\n5 years experience with Django, FastAPI, PostgreSQL\nEmail: john@example.com\nPhone: 123-456-7890"
        
        files = {"file": ("resume.pdf", io.BytesIO(MINIMAL_PDF), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        # Should process (200) or return model not loaded (503)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            data = response.json()
            assert "predicted_category" in data
            assert "confidence" in data
            assert "skills" in data
            assert "experience" in data
            assert "education" in data

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_resume_with_jd(self, mock_extract):
        """Test screening with job description."""
        mock_extract.return_value = "Jane Smith\nPython Developer\n3 years experience with Django, FastAPI, PostgreSQL\nEmail: jane@example.com"
        
        jd = "We are looking for a Python developer with Django, FastAPI, and PostgreSQL experience."
        files = {"file": ("resume.pdf", io.BytesIO(MINIMAL_PDF), "application/pdf")}
        data = {"jd": jd}
        response = client.post("/screen/resume", files=files, data=data)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            result = response.json()
            assert "jd_match_score" in result
            assert "matched_skills" in result
            assert "missing_skills" in result
            assert "explanation_text" in result


class TestBatchResumeScreening:
    """Test batch resume screening pipeline."""

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_batch_multiple_files(self, mock_extract):
        """Test screening multiple resumes at once."""
        mock_extract.side_effect = [
            "John Doe\nPython Developer\n3 years experience with Django, FastAPI",
            "Jane Smith\nJava Developer\n5 years experience with Spring Boot",
        ]
        
        file1 = MINIMAL_PDF
        file2 = MINIMAL_PDF
        files = [
            ("files", ("resume1.pdf", io.BytesIO(file1), "application/pdf")),
            ("files", ("resume2.pdf", io.BytesIO(file2), "application/pdf")),
        ]
        response = client.post("/screen/batch", files=files)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            data = response.json()
            assert "results" in data
            assert "total" in data
            assert "successful" in data
            assert "ranked_by" in data
            assert len(data["results"]) == 2

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_batch_with_jd(self, mock_extract):
        """Test batch screening with job description."""
        mock_extract.side_effect = [
            "John Doe\nPython Developer\n3 years experience with Django, FastAPI",
            "Jane Smith\nJava Developer\n5 years experience with Spring Boot",
        ]
        
        jd = "Python developer needed with Django, FastAPI, and AWS skills."
        file1 = MINIMAL_PDF
        file2 = MINIMAL_PDF
        files = [
            ("files", ("resume1.pdf", io.BytesIO(file1), "application/pdf")),
            ("files", ("resume2.pdf", io.BytesIO(file2), "application/pdf")),
        ]
        data = {"jd": jd}
        response = client.post("/screen/batch", files=files, data=data)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            data = response.json()
            assert data["ranked_by"] == "JD Match"
            # Results should be sorted by jd_match_score
            if len(data["results"]) > 1:
                scores = [r["jd_match_score"] for r in data["results"]]
                assert scores == sorted(scores, reverse=True)


class TestDashboardEndpoints:
    """Test dashboard statistics and history endpoints."""

    def test_dashboard_stats(self):
        response = client.get("/dashboard/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_screened" in data
        assert "avg_confidence" in data
        assert "top_category" in data
        assert "successful_matches" in data
        assert "category_distribution" in data
        assert "top_skills" in data
        assert "confidence_distribution" in data
        assert "daily_volume" in data

    def test_dashboard_history(self):
        response = client.get("/dashboard/history?page=1&page_size=10")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert isinstance(data["items"], list)


class TestModelReload:
    """Test model reload endpoint."""

    def test_reload_model(self):
        response = client.post("/model/reload")
        # Should succeed (200) or fail if not loaded (503)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            data = response.json()
            assert "success" in data
            assert "message" in data


class TestErrorHandling:
    """Test error handling for various edge cases."""

    def test_empty_file(self):
        """Test handling of empty file."""
        files = {"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code in (400, 500, 503)

    def test_file_too_large(self):
        """Test handling of oversized file."""
        # Create a file larger than 16MB
        large_content = b"x" * (17 * 1024 * 1024)
        files = {"file": ("large.pdf", io.BytesIO(large_content), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code == 413

    def test_invalid_mime_type(self):
        """Test handling of file with invalid content type."""
        files = {"file": ("test.exe", io.BytesIO(b"MZ executable"), "application/x-msdownload")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code == 400


class TestSchemaValidation:
    """Test response schema validation."""

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screening_response_schema(self, mock_extract):
        """Test that single screening response matches schema."""
        mock_extract.return_value = "John Doe\nPython Developer\n5 years experience with Django, FastAPI\nEmail: john@example.com"
        
        files = {"file": ("resume.pdf", io.BytesIO(MINIMAL_PDF), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        if response.status_code == 200:
            data = response.json()
            # Check required fields
            required_fields = [
                "candidate_id", "screening_id",
                "predicted_category", "confidence", "jd_match_score",
                "skills", "matched_skills", "missing_skills",
                "explanation", "experience", "name", "email", "phone",
                "education", "filename"
            ]
            for field in required_fields:
                assert field in data, f"Missing field: {field}"

            # Phase 2 privacy contract: raw resume text must never be returned
            # in API responses, even though it may be used internally.
            assert "full_text" not in data
            
            # Check experience structure
            exp = data["experience"]
            assert "total_years" in exp
            assert "level" in exp
            assert "details" in exp
            
            # Check education structure
            if data["education"]:
                edu = data["education"][0]
                assert "degree" in edu
                assert "institution" in edu
                assert "year" in edu

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_batch_response_schema(self, mock_extract):
        """Test that batch screening response matches schema."""
        mock_extract.side_effect = [
            "John Doe\nPython Developer",
            "Jane Smith\nJava Developer",
        ]
        
        file1 = MINIMAL_PDF
        file2 = MINIMAL_PDF
        files = [
            ("files", ("r1.pdf", io.BytesIO(file1), "application/pdf")),
            ("files", ("r2.pdf", io.BytesIO(file2), "application/pdf")),
        ]
        response = client.post("/screen/batch", files=files)
        if response.status_code == 200:
            data = response.json()
            assert "results" in data
            assert "total" in data
            assert "successful" in data
            assert "ranked_by" in data
            for result in data["results"]:
                assert "predicted_category" in result
                assert "confidence" in result
                assert "rank" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])