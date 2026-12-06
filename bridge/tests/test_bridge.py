import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bridge"))
import server


def test_health_endpoint_is_local_service_health():
    client = TestClient(server.app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["bind"] == "127.0.0.1"


def test_status_never_exposes_credentials():
    client = TestClient(server.app)
    response = client.get("/api/status")
    assert response.status_code == 200
    body = response.json()
    assert "GROWW_TOTP_TOKEN" not in str(body)
    assert "GROWW_TOTP_SECRET" not in str(body)


def test_market_route_rejects_unknown_symbol():
    client = TestClient(server.app)
    response = client.get("/api/market/overview?symbol=UNKNOWN")
    assert response.status_code in (400, 503)


def test_cors_allows_only_the_published_dashboard_origin():
    client = TestClient(server.app)
    allowed = client.options(
        "/api/health",
        headers={
            "Origin": "https://pinakbakshi.github.io",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Private-Network": "true",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "https://pinakbakshi.github.io"
    assert allowed.headers.get("access-control-allow-private-network") == "true"
