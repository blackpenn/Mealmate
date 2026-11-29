"""Keeps the Swagger/OpenAPI documentation honest.

If someone adds an API route without documenting it, or documents a route
that does not exist, these tests fail in CI.
"""
import re

import pytest
import yaml

from app.api.routes import SPEC_PATH

HTTP_METHODS = {"get", "post", "put", "patch", "delete"}
NOT_DOCUMENTED = {"/api/docs", "/api/openapi.yaml"}  # the docs themselves


@pytest.fixture(scope="module")
def spec():
    return yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))


def flask_api_operations(app):
    """{('/api/members/{member_id}', 'get'), ...} from Flask's URL map."""
    ops = set()
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api") or rule.rule in NOT_DOCUMENTED:
            continue
        path = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule)  # <int:id> -> {id}
        ops |= {(path, m.lower()) for m in rule.methods if m.lower() in HTTP_METHODS}
    return ops


def spec_operations(spec):
    return {(path, method) for path, item in spec["paths"].items()
            for method in item if method in HTTP_METHODS}


def test_spec_is_openapi_3(spec):
    assert spec["openapi"].startswith("3.")
    assert spec["info"]["title"] == "MealMate API"


def test_every_route_is_documented(app, spec):
    missing = flask_api_operations(app) - spec_operations(spec)
    assert not missing, f"Routes missing from openapi.yaml: {sorted(missing)}"


def test_every_documented_route_exists(app, spec):
    extra = spec_operations(spec) - flask_api_operations(app)
    assert not extra, f"openapi.yaml documents routes that do not exist: {sorted(extra)}"


def test_every_operation_documents_a_success_response(spec):
    for path, method in spec_operations(spec):
        codes = spec["paths"][path][method]["responses"]
        assert any(c.startswith("2") for c in codes), f"{method.upper()} {path}"


def test_all_schema_refs_resolve(spec):
    text = SPEC_PATH.read_text(encoding="utf-8")
    for kind, name in re.findall(r"#/components/(\w+)/(\w+)", text):
        assert name in spec["components"][kind], f"Broken $ref: {kind}/{name}"


def test_docs_pages_are_served(client):
    assert client.get("/api/docs").status_code == 200
    r = client.get("/api/openapi.yaml")
    assert r.status_code == 200 and b"openapi: 3.0.3" in r.data
