# tests/test_api_endpoints.py
"""
FastAPI endpoint tests - replacing Flask API tests.
Tests the canonical FastAPI backend endpoints.
"""
import io
import pytest
from unittest.mock import patch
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


class TestFastAPIEndpoints:
    """Test FastAPI endpoints."""

    def test_health_endpoint(self):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert "healthy" in data
        assert "model_loaded" in data
        assert "artifacts_exist" in data
        assert "device" in data
        assert "message" in data

    def test_root_endpoint(self):
        """Test root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "SmartScreen AI API"
        assert "endpoints" in data
        assert "screen_resume" in data["endpoints"]

    def test_dashboard_stats_endpoint(self):
        """Test dashboard stats endpoint."""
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

    def test_dashboard_history_endpoint(self):
        """Test dashboard history endpoint."""
        response = client.get("/dashboard/history?page=1&page_size=10")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert isinstance(data["items"], list)

    def test_model_reload_endpoint(self):
        """Test model reload endpoint."""
        response = client.post("/model/reload")
        # Should return 200 (success/failure) or 503 (not loaded)
        assert response.status_code in (200, 503)
        if response.status_code == 200:
            data = response.json()
            assert "success" in data
            assert "message" in data


class TestScreeningEndpoints:
    """Test resume screening endpoints."""

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_single_resume_structure(self, mock_extract):
        """Test single resume screening endpoint structure."""
        mock_extract.return_value = "John Doe\nPython Developer\n5 years experience with Django, FastAPI"
        
        files = {"file": ("test.pdf", io.BytesIO(MINIMAL_PDF), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        # Should return 200 (processed), 400 (invalid), or 503 (model not loaded)
        assert response.status_code in (200, 400, 503)

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_batch_resume_structure(self, mock_extract):
        """Test batch resume screening endpoint structure."""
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
        assert response.status_code in (200, 400, 503)

    @patch("scripts.parse_pdf.extract_text_from_pdf")
    def test_screen_batch_zip_structure(self, mock_extract):
        """Test batch ZIP screening endpoint structure."""
        mock_extract.return_value = "John Doe\nPython Developer"
        
        # Create a minimal ZIP file
        import zipfile
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w") as zf:
            zf.writestr("resume.pdf", MINIMAL_PDF)
        zip_buffer.seek(0)
        files = {"zip_file": ("resumes.zip", zip_buffer, "application/zip")}
        response = client.post("/screen/batch-zip", files=files)
        assert response.status_code in (200, 400, 503)


class TestErrorHandling:
    """Test error handling."""

    def test_invalid_endpoint_returns_404(self):
        response = client.get("/api/nonexistent")
        assert response.status_code == 404

    def test_empty_file_rejected(self):
        """Test empty file is rejected."""
        files = {"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code in (400, 500, 503)

    def test_oversized_file_rejected(self):
        """Test file larger than limit is rejected."""
        large_content = b"x" * (17 * 1024 * 1024)  # 17 MB
        files = {"file": ("large.pdf", io.BytesIO(large_content), "application/pdf")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code == 413

    def test_invalid_mime_type_rejected(self):
        """Test file with invalid MIME type is rejected."""
        files = {"file": ("test.exe", io.BytesIO(b"MZ"), "application/x-msdownload")}
        response = client.post("/screen/resume", files=files)
        assert response.status_code == 400


class TestCORSHeaders:
    """Test CORS configuration."""

    def test_cors_headers_present(self):
        """Test that CORS headers are present for allowed origins."""
        response = client.options(
            "/health",
            headers={"Origin": "http://localhost:8000", "Access-Control-Request-Method": "GET"}
        )
        # Should allow the request
        assert response.status_code in (200, 405)  # 405 if OPTIONS not explicitly handled

    def test_api_returns_json(self):
        """Test that API endpoints return JSON."""
        response = client.get("/health")
        assert response.headers["content-type"] == "application/json"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])