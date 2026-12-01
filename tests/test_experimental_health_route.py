"""Validate the experimental health route without mutating the pytest process.

The prior version removed every loaded ``api.*`` module and monkey-patched
``sys.modules['api.dependencies']`` at module-import time. That leaked global
import state into unrelated tests. Run the experimental app in a child Python
process instead, preserving the original regression assertions.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_RESULT_PREFIX = "SMARTSCREEN_EXPERIMENTAL_HEALTH_JSON="
_CHILD_SCRIPT = r'''
import json
import sys
from pathlib import Path

root = Path.cwd()
if str(root) not in sys.path:
    sys.path.insert(0, str(root))

import api.dependencies_experimental as deps_exp
sys.modules["api.dependencies"] = deps_exp

from fastapi.testclient import TestClient
from api.main_experimental import app

with TestClient(app) as client:
    health_response = client.get("/health")
    root_response = client.get("/")
    result = {
        "health_status": health_response.status_code,
        "health": health_response.json(),
        "root_status": root_response.status_code,
        "root": root_response.json(),
    }
print("SMARTSCREEN_EXPERIMENTAL_HEALTH_JSON=" + json.dumps(result, default=str))
'''


@pytest.fixture(scope="module")
def experimental_api_snapshot():
    completed = subprocess.run(
        [sys.executable, "-c", _CHILD_SCRIPT],
        cwd=PROJECT_ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if completed.returncode != 0:
        pytest.fail(
            "Experimental API subprocess failed.\n"
            f"stdout:\n{completed.stdout[-6000:]}\n"
            f"stderr:\n{completed.stderr[-6000:]}"
        )

    for line in reversed(completed.stdout.splitlines()):
        if line.startswith(_RESULT_PREFIX):
            return json.loads(line[len(_RESULT_PREFIX):])
    pytest.fail(
        "Experimental API subprocess did not emit a health snapshot.\n"
        f"stdout:\n{completed.stdout[-6000:]}\n"
        f"stderr:\n{completed.stderr[-6000:]}"
    )


class TestExperimentalHealthRoute:
    def test_health_returns_200(self, experimental_api_snapshot):
        assert experimental_api_snapshot["health_status"] == 200

    def test_model_loaded(self, experimental_api_snapshot):
        data = experimental_api_snapshot["health"]
        assert data["model_loaded"] is True, f"Experimental model was not loaded: {data}"

    def test_artifacts_exist_reflects_experimental_path(self, experimental_api_snapshot):
        data = experimental_api_snapshot["health"]
        assert data["artifacts_exist"] is True, f"Experimental artifacts were not found: {data}"

    def test_message_identifies_experimental_backend(self, experimental_api_snapshot):
        message = experimental_api_snapshot["health"].get("message", "")
        assert "experimental" in message.lower(), f"Unexpected health message: {message!r}"

    def test_healthy_flag_is_true(self, experimental_api_snapshot):
        data = experimental_api_snapshot["health"]
        assert data["healthy"] is True, f"Experimental health check failed: {data}"

    def test_root_identifies_experimental_model(self, experimental_api_snapshot):
        snapshot = experimental_api_snapshot
        assert snapshot["root_status"] == 200
        root = snapshot["root"]
        assert "Experimental" in root.get("name", "") or "exp" in root.get("version", "").lower(), root
