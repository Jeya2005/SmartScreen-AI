"""Regression tests for batch-screening filename/candidate association."""
import io
from pathlib import Path

from fastapi.testclient import TestClient


def _txt(content):
    return content.encode("utf-8")


def _pdf(label):
    stream = f"BT /F1 12 Tf 100 700 Td ({label}) Tj ET".encode()
    return (
        b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792]"
        b" /Contents 4 0 R >>\nendobj\n"
        b"4 0 obj\n<< /Length " + str(len(stream)).encode() + b" >>\n"
        b"stream\n" + stream + b"\nendstream\nendobj\n"
        b"xref\n0 5\n0000000000 65535 f \n0000000009 00000 n \n"
        b"0000000058 00000 n \n0000000115 00000 n \n0000000206 00000 n \n"
        b"trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n299\n%%EOF"
    )


_DEFAULTS = dict(
    email="t@t.com", phone="0000", skills={}, matched_skills=[], missing_skills=[],
    explanation=[], explanation_text="",
    experience={"level": "unknown", "raw_matches": [], "details": []},
    education=[], location=None, top_skills="", error="", experimental_flag="", okf=None,
)


class MockBackend:
    def __init__(self, templates):
        self._templates = templates

    def process_resume_batch(self, filepaths, job_description=""):
        results = []
        for i, fp in enumerate(filepaths):
            result = {**_DEFAULTS, **self._templates[i]}
            result["filename"] = Path(fp).name
            if "jd_match" in result:
                result["jd_match_score"] = result.pop("jd_match")
            result.setdefault("jd_match_score", 0.0)
            results.append(result)
        if job_description.strip():
            results.sort(key=lambda item: (item["jd_match_score"], item["confidence"]), reverse=True)
        else:
            results.sort(key=lambda item: item["confidence"], reverse=True)
        for index, result in enumerate(results, 1):
            result["rank"] = index
        return results

    def as_dep(self):
        return {
            "process_resume_file": None,
            "process_resume_batch": self.process_resume_batch,
            "reload_artifacts": lambda: True,
            "check_health": lambda: (True, "mock"),
            "loaded": True,
            "error": None,
        }


def _get_app_and_dep():
    """Return the production app and exact get_backend function wired to it."""
    from api.main import app

    # Router endpoints retain the exact dependency function in their globals.
    # This avoids importing a potentially stale api.dependencies module after
    # another test has imported an isolated experimental application.
    for route in getattr(app, "routes", []):
        endpoint = getattr(route, "endpoint", None)
        namespace = getattr(endpoint, "__globals__", {})
        dependency = namespace.get("get_backend")
        if callable(dependency) and getattr(dependency, "__name__", "") == "get_backend":
            return app, dependency

    # Compatibility fallback for dependencies nested below another Depends().
    seen = set()
    stack = [
        dependant
        for route in getattr(app, "routes", [])
        if (dependant := getattr(route, "dependant", None)) is not None
    ]
    while stack:
        dependant = stack.pop()
        if id(dependant) in seen:
            continue
        seen.add(id(dependant))
        call = getattr(dependant, "call", None)
        if callable(call) and getattr(call, "__name__", "") == "get_backend":
            return app, call
        stack.extend(getattr(dependant, "dependencies", []) or [])

    raise RuntimeError("The production FastAPI app does not expose its get_backend dependency")


class TestBatchFilenameAssociation:
    def _run(self, mock, files, jd=None):
        app, get_backend_fn = _get_app_and_dep()
        dep_dict = mock.as_dep()
        previous = app.dependency_overrides.get(get_backend_fn)
        app.dependency_overrides[get_backend_fn] = lambda: dep_dict
        client = TestClient(app)
        try:
            file_tuples = [("files", (name, io.BytesIO(content), mime)) for name, content, mime in files]
            data = {"jd": jd} if jd else {}
            return client.post("/screen/batch", files=file_tuples, data=data)
        finally:
            if previous is None:
                app.dependency_overrides.pop(get_backend_fn, None)
            else:
                app.dependency_overrides[get_backend_fn] = previous

    def _run_zip(self, mock, files, jd=None):
        import zipfile
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        buffer.seek(0)
        app, get_backend_fn = _get_app_and_dep()
        dep_dict = mock.as_dep()
        previous = app.dependency_overrides.get(get_backend_fn)
        app.dependency_overrides[get_backend_fn] = lambda: dep_dict
        client = TestClient(app)
        try:
            data = {"jd": jd} if jd else {}
            return client.post("/screen/batch-zip", files={"zip_file": ("resumes.zip", buffer, "application/zip")}, data=data)
        finally:
            if previous is None:
                app.dependency_overrides.pop(get_backend_fn, None)
            else:
                app.dependency_overrides[get_backend_fn] = previous

    def test_filenames_survive_confidence_sort(self):
        mock = MockBackend([
            {"name": "Rohan Mehta", "predicted_category": "Data Analyst", "confidence": 60.0},
            {"name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 95.0},
            {"name": "Vansh Dhule", "predicted_category": "AI Engineer", "confidence": 75.0},
        ])
        response = self._run(mock, [
            ("Data_Analyst_Resume.pdf", _pdf("DA"), "application/pdf"),
            ("Python_Dev_Resume.txt", _txt("Python Developer 5 years Django FastAPI Docker AWS."), "text/plain"),
            ("AI_Engineer_Resume.pdf", _pdf("AI"), "application/pdf"),
        ])
        assert response.status_code == 200, response.text
        by_name = {item["filename"]: item for item in response.json()["results"]}
        assert by_name["Python_Dev_Resume.txt"]["name"] == "Priya Sharma"
        assert by_name["AI_Engineer_Resume.pdf"]["name"] == "Vansh Dhule"
        assert by_name["Data_Analyst_Resume.pdf"]["name"] == "Rohan Mehta"
        assert [by_name[name]["rank"] for name in ("Python_Dev_Resume.txt", "AI_Engineer_Resume.pdf", "Data_Analyst_Resume.pdf")] == [1, 2, 3]

    def test_filenames_survive_jd_match_sort(self):
        mock = MockBackend([
            {"name": "Rohan Mehta", "predicted_category": "Data Analyst", "confidence": 80.0, "jd_match": 40.0},
            {"name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 70.0, "jd_match": 90.0},
            {"name": "Vansh Dhule", "predicted_category": "AI Engineer", "confidence": 90.0, "jd_match": 60.0},
        ])
        response = self._run(mock, [
            ("Data_Analyst_Resume.pdf", _pdf("DA"), "application/pdf"),
            ("Python_Dev_Resume.txt", _txt("Python Developer FastAPI Docker Kubernetes AWS."), "text/plain"),
            ("AI_Engineer_Resume.pdf", _pdf("AI"), "application/pdf"),
        ], jd="Python developer FastAPI cloud.")
        assert response.status_code == 200, response.text
        by_name = {item["filename"]: item for item in response.json()["results"]}
        assert by_name["Python_Dev_Resume.txt"]["name"] == "Priya Sharma"
        assert by_name["AI_Engineer_Resume.pdf"]["name"] == "Vansh Dhule"
        assert by_name["Data_Analyst_Resume.pdf"]["name"] == "Rohan Mehta"
        assert [by_name[name]["rank"] for name in ("Python_Dev_Resume.txt", "AI_Engineer_Resume.pdf", "Data_Analyst_Resume.pdf")] == [1, 2, 3]

    def test_error_result_keeps_its_own_filename(self):
        class ErrBackend:
            def process_resume_batch(self, filepaths, job_description=""):
                results = [
                    {**_DEFAULTS, "filename": Path(filepaths[0]).name, "name": "N/A", "predicted_category": "Parse Error", "confidence": 0.0, "jd_match_score": 0.0, "error": "Text too short"},
                    {**_DEFAULTS, "filename": Path(filepaths[1]).name, "name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 95.0, "jd_match_score": 0.0},
                ]
                results.sort(key=lambda item: item["confidence"], reverse=True)
                return results
        app, get_backend_fn = _get_app_and_dep()
        backend = {"process_resume_file": None, "process_resume_batch": ErrBackend().process_resume_batch, "reload_artifacts": lambda: True, "check_health": lambda: (True, "mock"), "loaded": True, "error": None}
        previous = app.dependency_overrides.get(get_backend_fn)
        app.dependency_overrides[get_backend_fn] = lambda: backend
        client = TestClient(app)
        try:
            response = client.post("/screen/batch", files=[
                ("files", ("Bad_Resume.txt", io.BytesIO(_txt("x")), "text/plain")),
                ("files", ("Python_Dev_Resume.txt", io.BytesIO(_txt("Python Developer 5 years Django FastAPI Docker AWS.")), "text/plain")),
            ])
        finally:
            if previous is None:
                app.dependency_overrides.pop(get_backend_fn, None)
            else:
                app.dependency_overrides[get_backend_fn] = previous
        assert response.status_code == 200, response.text
        by_name = {item["filename"]: item for item in response.json()["results"]}
        assert set(by_name) == {"Bad_Resume.txt", "Python_Dev_Resume.txt"}
        assert by_name["Python_Dev_Resume.txt"]["name"] == "Priya Sharma"
        assert by_name["Python_Dev_Resume.txt"]["rank"] == 1
        assert by_name["Bad_Resume.txt"]["error"] or by_name["Bad_Resume.txt"]["predicted_category"] == "Parse Error"

    def test_upload_order_preserved_when_scores_equal(self):
        mock = MockBackend([
            {"name": "Alice", "predicted_category": "Data Analyst", "confidence": 70.0},
            {"name": "Bob", "predicted_category": "Python Developer", "confidence": 70.0},
            {"name": "Carol", "predicted_category": "AI Engineer", "confidence": 70.0},
        ])
        response = self._run(mock, [
            ("alice.txt", _txt("Alice data analyst Python SQL Tableau Looker Power BI."), "text/plain"),
            ("bob.txt", _txt("Bob python developer Django FastAPI REST microservices Docker."), "text/plain"),
            ("carol.txt", _txt("Carol AI engineer TensorFlow PyTorch deep learning vision."), "text/plain"),
        ])
        assert response.status_code == 200, response.text
        assert [item["filename"] for item in response.json()["results"]] == ["alice.txt", "bob.txt", "carol.txt"]

    def test_no_duplicate_filename_assignment(self):
        mock = MockBackend([
            {"name": "Rohan Mehta", "predicted_category": "Data Analyst", "confidence": 60.0},
            {"name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 95.0},
            {"name": "Vansh Dhule", "predicted_category": "AI Engineer", "confidence": 75.0},
        ])
        response = self._run(mock, [
            ("Data_Analyst_Resume.pdf", _pdf("DA"), "application/pdf"),
            ("Python_Dev_Resume.txt", _txt("Python Developer 5 years Django FastAPI Docker Kubernetes AWS Redis."), "text/plain"),
            ("AI_Engineer_Resume.pdf", _pdf("AI"), "application/pdf"),
        ])
        assert response.status_code == 200, response.text
        names = [item["filename"] for item in response.json()["results"]]
        assert len(names) == len(set(names)) == 3

    def test_zip_filenames_survive_confidence_sort(self):
        mock = MockBackend([
            {"name": "Rohan Mehta", "predicted_category": "Data Analyst", "confidence": 60.0},
            {"name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 95.0},
            {"name": "Vansh Dhule", "predicted_category": "AI Engineer", "confidence": 75.0},
        ])
        response = self._run_zip(mock, {
            "Data_Analyst_Resume.pdf": _pdf("DA"),
            "Python_Dev_Resume.txt": _txt("Python Developer 5 years Django FastAPI Docker AWS."),
            "AI_Engineer_Resume.pdf": _pdf("AI"),
        })
        assert response.status_code == 200, response.text
        by_name = {item["filename"]: item for item in response.json()["results"]}
        assert by_name["Python_Dev_Resume.txt"]["name"] == "Priya Sharma"
        assert by_name["AI_Engineer_Resume.pdf"]["name"] == "Vansh Dhule"
        assert by_name["Data_Analyst_Resume.pdf"]["name"] == "Rohan Mehta"

    def test_zip_filenames_survive_jd_match_sort(self):
        mock = MockBackend([
            {"name": "Rohan Mehta", "predicted_category": "Data Analyst", "confidence": 80.0, "jd_match": 40.0},
            {"name": "Priya Sharma", "predicted_category": "Python Developer", "confidence": 70.0, "jd_match": 90.0},
            {"name": "Vansh Dhule", "predicted_category": "AI Engineer", "confidence": 90.0, "jd_match": 60.0},
        ])
        response = self._run_zip(mock, {
            "Data_Analyst_Resume.pdf": _pdf("DA"),
            "Python_Dev_Resume.txt": _txt("Python Developer FastAPI Docker Kubernetes AWS."),
            "AI_Engineer_Resume.pdf": _pdf("AI"),
        }, jd="Python developer FastAPI cloud.")
        assert response.status_code == 200, response.text
        by_name = {item["filename"]: item for item in response.json()["results"]}
        assert by_name["Python_Dev_Resume.txt"]["name"] == "Priya Sharma"
        assert by_name["AI_Engineer_Resume.pdf"]["name"] == "Vansh Dhule"
        assert by_name["Data_Analyst_Resume.pdf"]["name"] == "Rohan Mehta"

    def test_zip_upload_order_preserved_when_scores_equal(self):
        mock = MockBackend([
            {"name": "Alice", "predicted_category": "Data Analyst", "confidence": 70.0},
            {"name": "Bob", "predicted_category": "Python Developer", "confidence": 70.0},
            {"name": "Carol", "predicted_category": "AI Engineer", "confidence": 70.0},
        ])
        response = self._run_zip(mock, {
            "alice.txt": _txt("Alice data analyst Python SQL Tableau Looker Power BI."),
            "bob.txt": _txt("Bob python developer Django FastAPI REST microservices Docker."),
            "carol.txt": _txt("Carol AI engineer TensorFlow PyTorch deep learning vision."),
        })
        assert response.status_code == 200, response.text
        assert [item["filename"] for item in response.json()["results"]] == ["alice.txt", "bob.txt", "carol.txt"]
