"""Bind, CORS, and API-token helpers for the AI-SDR web control surface."""
from __future__ import annotations

import argparse
import hmac
import os
from typing import Mapping, Optional, Sequence

from flask import Flask, jsonify, request
from flask_cors import CORS

DEFAULT_BIND_HOST = "127.0.0.1"
DEFAULT_CORS_ORIGINS = (
    "http://127.0.0.1:5000",
    "http://localhost:5000",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
)
TOKEN_ENV = "AI_SDR_API_TOKEN"
BIND_ENV = "AI_SDR_BIND"
BIND_HOST_ALIAS_ENV = "AI_SDR_HOST"
PORT_ENV = "AI_SDR_PORT"
CORS_ENV = "AI_SDR_CORS_ORIGINS"
PUBLIC_HOST_ENV = "AI_SDR_PUBLIC_HOST"

_UNSPECIFIED_HOSTS = {"0.0.0.0", "::", "[::]"}


def _env_get(env: Optional[Mapping[str, str]], key: str) -> str:
    source = os.environ if env is None else env
    return str(source.get(key, "")).strip()


def is_loopback_host(host: Optional[str]) -> bool:
    if not host:
        return False
    normalized = host.strip().lower().strip("[]")
    if normalized in {"127.0.0.1", "::1", "localhost", "ip6-localhost"}:
        return True
    if normalized.startswith("127."):
        return True
    return False


def is_unspecified_host(host: Optional[str]) -> bool:
    if not host:
        return False
    return host.strip().lower() in _UNSPECIFIED_HOSTS


def resolve_bind_host(
    *,
    cli_host: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    if cli_host and str(cli_host).strip():
        return str(cli_host).strip()
    return (
        _env_get(env, BIND_ENV)
        or _env_get(env, BIND_HOST_ALIAS_ENV)
        or DEFAULT_BIND_HOST
    )


def resolve_bind_port(
    *,
    cli_port: Optional[int] = None,
    env: Optional[Mapping[str, str]] = None,
    default: int = 5000,
) -> int:
    if cli_port is not None:
        return int(cli_port)
    raw = _env_get(env, PORT_ENV)
    if raw:
        return int(raw)
    return int(default)


def parse_server_args(
    argv: Optional[Sequence[str]] = None,
    *,
    default_port: int = 5000,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI-SDR web server")
    parser.add_argument(
        "--host",
        default=None,
        help=f"Bind address (default: {DEFAULT_BIND_HOST}; override with {BIND_ENV})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help=f"Bind port (default: {default_port}; override with {PORT_ENV})",
    )
    return parser.parse_args(list(argv) if argv is not None else None)


def parse_cors_origins(env: Optional[Mapping[str, str]] = None) -> list[str]:
    raw = _env_get(env, CORS_ENV)
    if not raw:
        return list(DEFAULT_CORS_ORIGINS)
    origins = [part.strip() for part in raw.split(",") if part.strip()]
    return origins or list(DEFAULT_CORS_ORIGINS)


def get_api_token(env: Optional[Mapping[str, str]] = None) -> Optional[str]:
    token = _env_get(env, TOKEN_ENV)
    return token or None


def extract_api_token(headers: Mapping[str, str]) -> Optional[str]:
    authorization = headers.get("Authorization") or headers.get("authorization")
    if authorization:
        scheme, _, remainder = authorization.partition(" ")
        if scheme.lower() == "bearer" and remainder.strip():
            return remainder.strip()
    for key in (
        "X-API-Token",
        "X-Api-Token",
        "X-API-Key",
        "X-Api-Key",
        "x-api-token",
        "x-api-key",
    ):
        value = headers.get(key)
        if value and str(value).strip():
            return str(value).strip()
    return None


def tokens_match(provided: Optional[str], expected: Optional[str]) -> bool:
    if not provided or not expected:
        return False
    return hmac.compare_digest(provided.encode("utf-8"), expected.encode("utf-8"))


def validate_bind_policy(host: str, token: Optional[str]) -> None:
    if is_loopback_host(host):
        return
    if token:
        return
    raise SystemExit(
        f"Refusing to bind {host!r} without {TOKEN_ENV}. "
        "Set a non-empty token, or bind to 127.0.0.1 / localhost."
    )


def advertised_url(
    bind_host: str,
    port: int,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    public_host = _env_get(env, PUBLIC_HOST_ENV)
    if public_host:
        host = public_host
    elif is_unspecified_host(bind_host) or not bind_host:
        host = DEFAULT_BIND_HOST
    else:
        host = bind_host
    return f"http://{host}:{int(port)}"


def configure_cors(app: Flask, origins: Optional[Sequence[str]] = None) -> None:
    allowed = list(origins) if origins is not None else parse_cors_origins()
    CORS(
        app,
        origins=allowed,
        supports_credentials=False,
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-API-Token",
            "X-API-Key",
        ],
        send_wildcard=False,
    )


def _unauthorized(message: str, status: int = 401):
    return jsonify({"error": "Unauthorized", "message": message}), status


def _remote_addr_is_loopback() -> bool:
    return is_loopback_host(request.remote_addr or "")


def install_control_auth(app: Flask) -> None:
    """Require a token on mutating methods; keep GET/HEAD/OPTIONS readable."""

    @app.before_request
    def _protect_mutating_routes():
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None

        expected = get_api_token()
        provided = extract_api_token(request.headers)

        if expected:
            if tokens_match(provided, expected):
                return None
            return _unauthorized(
                f"Valid {TOKEN_ENV} required. Send Authorization: Bearer <token> "
                "or X-API-Token."
            )

        if _remote_addr_is_loopback():
            return None

        return _unauthorized(
            f"Mutating requests from {request.remote_addr} require {TOKEN_ENV}. "
            "Set the token and send it as Authorization: Bearer <token> or X-API-Token."
        )
