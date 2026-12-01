"""Test-only authentication compatibility for pre-authentication API tests.

Only the explicitly listed legacy endpoint suites receive a synthetic admin
principal. Production authentication and all security-focused tests stay real.
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterable

import pytest

_LEGACY_API_TEST_MODULES = {
    "test_api_endpoints.py",
    "test_api_screening.py",
    "test_batch_filename_association.py",
    "test_integration.py",
}


def _get_test_app(request: pytest.FixtureRequest) -> Any | None:
    module = request.module

    # The module-level app is the same instance used by its TestClient.
    app = getattr(module, "app", None)
    if app is not None and hasattr(app, "dependency_overrides"):
        return app

    # The batch regression module creates/obtains its app lazily.
    app_factory = getattr(module, "_get_app_and_dep", None)
    if callable(app_factory):
        app, _ = app_factory()
        return app

    client = getattr(module, "client", None)
    app = getattr(client, "app", None)
    if app is not None and hasattr(app, "dependency_overrides"):
        return app
    return None


def _iter_route_calls(app: Any) -> Iterable[Any]:
    """Find dependency callables from both endpoint globals and FastAPI graph.

    Endpoint globals are the reliable source for router-level Depends() entries:
    they hold the exact function object passed when each router was declared.
    The dependant graph is retained as a fallback for nested dependencies.
    """
    seen_calls: set[int] = set()
    for route in getattr(app, "routes", []):
        endpoint = getattr(route, "endpoint", None)
        namespace = getattr(endpoint, "__globals__", {})
        for name in ("require_authenticated", "require_admin"):
            call = namespace.get(name)
            if callable(call) and id(call) not in seen_calls:
                seen_calls.add(id(call))
                yield call

    seen_dependants: set[int] = set()
    stack = [
        dependant
        for route in getattr(app, "routes", [])
        if (dependant := getattr(route, "dependant", None)) is not None
    ]
    while stack:
        dependant = stack.pop()
        if id(dependant) in seen_dependants:
            continue
        seen_dependants.add(id(dependant))
        call = getattr(dependant, "call", None)
        if (
            callable(call)
            and getattr(call, "__name__", "") in {"require_authenticated", "require_admin"}
            and id(call) not in seen_calls
        ):
            seen_calls.add(id(call))
            yield call
        stack.extend(getattr(dependant, "dependencies", []) or [])


@pytest.fixture(autouse=True)
def authenticated_principal_for_legacy_api_tests(request: pytest.FixtureRequest):
    module_name = Path(str(request.node.path)).name
    if module_name not in _LEGACY_API_TEST_MODULES:
        yield
        return

    app = _get_test_app(request)
    if app is None or not hasattr(app, "dependency_overrides"):
        pytest.fail(f"Could not identify the FastAPI app for legacy test module {module_name}")

    auth_dependencies = list(_iter_route_calls(app))
    if not auth_dependencies:
        route_details = []
        for route in getattr(app, "routes", []):
            endpoint = getattr(route, "endpoint", None)
            namespace = getattr(endpoint, "__globals__", {})
            route_details.append({
                "path": getattr(route, "path", repr(route)),
                "endpoint": getattr(endpoint, "__qualname__", None),
                "auth_globals": [
                    name for name in ("require_authenticated", "require_admin")
                    if callable(namespace.get(name))
                ],
            })
        pytest.fail(
            f"Could not locate auth dependency callables for {module_name}; "
            f"route details={route_details}"
        )

    principal = SimpleNamespace(
        username="pytest-recruiter",
        role="admin",
        subject="pytest-local",
    )

    async def _test_principal_override():
        return principal

    previous = {dep: app.dependency_overrides.get(dep) for dep in auth_dependencies}
    for dep in auth_dependencies:
        app.dependency_overrides[dep] = _test_principal_override
    try:
        yield
    finally:
        for dep, old_override in previous.items():
            if old_override is None:
                app.dependency_overrides.pop(dep, None)
            else:
                app.dependency_overrides[dep] = old_override
