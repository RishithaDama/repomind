import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import configure_logging


def test_healthz(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_request_id_is_generated(client: TestClient) -> None:
    first = client.get("/healthz").headers["X-Request-ID"]
    second = client.get("/healthz").headers["X-Request-ID"]
    assert first != second


def test_valid_request_id_is_kept(client: TestClient) -> None:
    response = client.get("/healthz", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


def test_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/healthz", headers={"X-Request-ID": "bad id {}"})
    assert response.headers["X-Request-ID"] != "bad id {}"


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/_test/missing", 404, "not_found"),
        ("/no-such-route", 404, "http_error"),
        ("/_test/number/abc", 422, "validation_error"),
        ("/_test/crash", 500, "internal_error"),
    ],
)
def test_errors_share_one_format(client: TestClient, path: str, status: int, code: str) -> None:
    response = client.get(path)
    body = response.json()
    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert body["code"] == code
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_crash_does_not_leak_details(client: TestClient) -> None:
    assert "secret internal detail" not in client.get("/_test/crash").text


def test_request_log_is_json(
    app: FastAPI, settings: Settings, capsys: pytest.CaptureFixture[str]
) -> None:
    configure_logging(settings)  # Re-attach the handler to the output capsys is recording.
    TestClient(app).get("/healthz", headers={"X-Request-ID": "log-test"})

    lines = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    entry = next(line for line in lines if line["event"] == "request")
    assert entry["request_id"] == "log-test"
    assert entry["status"] == 200


def test_readyz_reports_a_missing_database(client: TestClient) -> None:
    response = client.get("/readyz")
    assert response.status_code == 503
    assert response.json()["code"] == "service_unavailable"
    assert client.get("/healthz").status_code == 200
