"""Learner tests for the observability layer."""

import json
import logging
import re

from fastapi.testclient import TestClient

from api.main import app


client = TestClient(app)


def _counter_value(path: str, status: str) -> float:
    body = client.get("/metrics").text
    pattern = re.compile(
        r'^requests_total\{(?=[^}]*path="'
        + re.escape(path)
        + r'")(?=[^}]*status="'
        + re.escape(status)
        + r'")[^}]*\}\s+([0-9.eE+-]+)',
        re.MULTILINE,
    )
    match = pattern.search(body)
    return float(match.group(1)) if match else 0.0


def test_request_id_header_is_set():
    response = client.get("/healthz")

    request_id = response.headers.get("x-request-id")
    assert request_id is not None and len(request_id) > 0


def test_requests_total_counter_increments_for_request():
    before = _counter_value("/healthz", "200")
    response = client.get("/healthz")
    after = _counter_value("/healthz", "200")

    assert response.status_code == 200
    assert after >= before + 1


def test_structured_log_uses_response_request_id(caplog):
    with caplog.at_level(logging.INFO, logger="m11.api"):
        response = client.get("/healthz")

    request_id = response.headers.get("x-request-id")
    log_payloads = []
    for record in caplog.records:
        try:
            log_payloads.append(json.loads(record.getMessage()))
        except ValueError:
            continue

    assert any(payload.get("request_id") == request_id for payload in log_payloads)
