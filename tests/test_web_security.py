"""Tests for web control bind, CORS, and mutating-route authentication."""
from pathlib import Path

import pytest
from flask import Flask, jsonify

from web_security import (
    DEFAULT_BIND_HOST,
    DEFAULT_CORS_ORIGINS,
    advertised_url,
    configure_cors,
    extract_api_token,
    get_api_token,
    install_control_auth,
    is_loopback_host,
    parse_cors_origins,
    parse_server_args,
    resolve_bind_host,
    resolve_bind_port,
    tokens_match,
    validate_bind_policy,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_default_bind_host_is_loopback():
    assert DEFAULT_BIND_HOST == "127.0.0.1"
    assert resolve_bind_host(env={}) == "127.0.0.1"
    assert not is_loopback_host("0.0.0.0")


def test_bind_host_env_and_cli_override():
    env = {"AI_SDR_BIND": "0.0.0.0"}
    assert resolve_bind_host(env=env) == "0.0.0.0"
    assert resolve_bind_host(cli_host="192.168.1.10", env=env) == "192.168.1.10"
    assert resolve_bind_host(env={"AI_SDR_HOST": "10.0.0.2"}) == "10.0.0.2"


def test_bind_port_defaults_and_override():
    assert resolve_bind_port(env={}, default=5000) == 5000
    assert resolve_bind_port(env={"AI_SDR_PORT": "8080"}, default=5000) == 8080
    assert resolve_bind_port(cli_port=9000, env={"AI_SDR_PORT": "8080"}) == 9000


def test_parse_server_args_host_and_port():
    args = parse_server_args(["--host", "0.0.0.0", "--port", "5001"], default_port=5000)
    assert args.host == "0.0.0.0"
    assert args.port == 5001


def test_cors_defaults_are_localhost_allowlist():
    origins = parse_cors_origins(env={})
    assert origins == list(DEFAULT_CORS_ORIGINS)
    assert "*" not in origins
    assert "http://127.0.0.1:5000" in origins
    assert "http://localhost:5000" in origins


def test_cors_origins_from_env_allowlist():
    env = {"AI_SDR_CORS_ORIGINS": "http://192.168.1.10:5000, https://sdr.example.test"}
    assert parse_cors_origins(env=env) == [
        "http://192.168.1.10:5000",
        "https://sdr.example.test",
    ]


def test_empty_cors_env_falls_back_to_localhost():
    assert parse_cors_origins(env={"AI_SDR_CORS_ORIGINS": "  "}) == list(DEFAULT_CORS_ORIGINS)


def test_api_token_from_env(monkeypatch):
    monkeypatch.delenv("AI_SDR_API_TOKEN", raising=False)
    assert get_api_token(env={}) is None
    assert get_api_token(env={"AI_SDR_API_TOKEN": "  secret-token  "}) == "secret-token"


def test_extract_bearer_and_x_api_token():
    assert extract_api_token({"Authorization": "Bearer abc123"}) == "abc123"
    assert extract_api_token({"X-API-Token": "xyz"}) == "xyz"
    assert extract_api_token({"X-API-Key": "xyz"}) == "xyz"
    assert extract_api_token({}) is None


def test_tokens_match_is_constant_time_and_rejects_wrong_values():
    assert tokens_match("abc", "abc") is True
    assert tokens_match("abc", "abd") is False
    assert tokens_match("abc", None) is False
    assert tokens_match(None, "abc") is False


def test_validate_bind_policy_fails_closed_off_loopback_without_token():
    with pytest.raises(SystemExit) as exc:
        validate_bind_policy("0.0.0.0", token=None)
    assert "AI_SDR_API_TOKEN" in str(exc.value)


def test_validate_bind_policy_allows_loopback_without_token():
    validate_bind_policy("127.0.0.1", token=None)
    validate_bind_policy("localhost", token=None)


def test_validate_bind_policy_allows_lan_bind_with_token():
    validate_bind_policy("0.0.0.0", token="set-me")


def test_advertised_url_uses_placeholder_not_lan_ip():
    assert advertised_url("0.0.0.0", 8000, env={}) == "http://127.0.0.1:8000"
    assert advertised_url("127.0.0.1", 8000, env={}) == "http://127.0.0.1:8000"
    assert advertised_url(
        "0.0.0.0", 8000, env={"AI_SDR_PUBLIC_HOST": "sdr.local"}
    ) == "http://sdr.local:8000"


def test_repo_does_not_hardcode_lan_stream_ip():
    for relative in ("stream_server.py", "network_audio.sh"):
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        assert "10.69.7.100" not in text, f"{relative} still contains a hardcoded LAN IP"


def test_servers_do_not_hardcode_unspecified_bind():
    for relative in ("app.py", "stream_server.py"):
        text = (REPO_ROOT / relative).read_text(encoding="utf-8")
        assert "host='0.0.0.0'" not in text
        assert 'host="0.0.0.0"' not in text


def _control_app(monkeypatch, token=None):
    if token is None:
        monkeypatch.delenv("AI_SDR_API_TOKEN", raising=False)
    else:
        monkeypatch.setenv("AI_SDR_API_TOKEN", token)

    app = Flask(__name__)
    configure_cors(app, origins=parse_cors_origins(env={}))
    install_control_auth(app)

    @app.route("/api/health")
    def health():
        return jsonify({"status": "ok", "auth_required": bool(get_api_token())})

    @app.route("/api/status")
    def status():
        return jsonify({"connected": False})

    @app.route("/api/connect", methods=["POST"])
    def connect():
        return jsonify({"success": True, "message": "ok"})

    return app


def test_health_and_status_remain_unauthenticated(monkeypatch):
    client = _control_app(monkeypatch, token="secret").test_client()
    health = client.get("/api/health")
    status = client.get("/api/status")
    assert health.status_code == 200
    assert health.get_json()["status"] == "ok"
    assert health.get_json()["auth_required"] is True
    assert status.status_code == 200


def test_mutating_post_requires_token_when_configured(monkeypatch):
    client = _control_app(monkeypatch, token="secret").test_client()
    denied = client.post("/api/connect")
    assert denied.status_code == 401
    assert denied.get_json()["error"] == "Unauthorized"

    allowed = client.post("/api/connect", headers={"Authorization": "Bearer secret"})
    assert allowed.status_code == 200
    assert allowed.get_json()["success"] is True

    allowed_header = client.post("/api/connect", headers={"X-API-Token": "secret"})
    assert allowed_header.status_code == 200

    wrong = client.post("/api/connect", headers={"Authorization": "Bearer wrong"})
    assert wrong.status_code == 401


def test_mutating_post_allowed_from_loopback_without_token(monkeypatch):
    client = _control_app(monkeypatch, token=None).test_client()
    response = client.post("/api/connect")
    assert response.status_code == 200


def test_mutating_post_denied_from_non_loopback_without_token(monkeypatch):
    client = _control_app(monkeypatch, token=None).test_client()
    response = client.post("/api/connect", environ_base={"REMOTE_ADDR": "10.0.0.50"})
    assert response.status_code == 401
    body = response.get_json()
    assert body["error"] == "Unauthorized"
    assert "AI_SDR_API_TOKEN" in body["message"]


def test_cors_allows_configured_localhost_origin(monkeypatch):
    client = _control_app(monkeypatch, token=None).test_client()
    response = client.get(
        "/api/status",
        headers={"Origin": "http://127.0.0.1:5000"},
    )
    assert response.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:5000"


def test_cors_rejects_unlisted_origin(monkeypatch):
    client = _control_app(monkeypatch, token=None).test_client()
    response = client.get(
        "/api/status",
        headers={"Origin": "https://evil.example"},
    )
    assert response.headers.get("Access-Control-Allow-Origin") != "https://evil.example"


def test_cors_preflight_allows_authorization_header(monkeypatch):
    client = _control_app(monkeypatch, token="secret").test_client()
    response = client.options(
        "/api/connect",
        headers={
            "Origin": "http://127.0.0.1:5000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert response.status_code in (200, 204)
    assert response.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:5000"
    allowed_headers = (response.headers.get("Access-Control-Allow-Headers") or "").lower()
    assert "authorization" in allowed_headers or "*" in allowed_headers
