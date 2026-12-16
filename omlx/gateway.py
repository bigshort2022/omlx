# SPDX-License-Identifier: Apache-2.0
"""Loopback gateway that gives workers inference-only access to an oMLX server.

The gateway holds the only oMLX API key. Each worker holds its own gateway
token, which reaches nothing but the routes below. Run it for the length of a
pilot and stop it afterwards:

    python -m omlx.gateway --upstream-key-file KEY --tokens-file TOKENS
"""

import argparse
import hmac
import json
import logging
import os
import stat
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx
import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

logger = logging.getLogger("omlx.gateway")

CHAT_PATH = "/v1/chat/completions"
MESSAGES_PATH = "/v1/messages"
STATUS_PATH = "/api/status"
HEALTH_PATH = "/health"

_ALLOWED_METHODS = {
    CHAT_PATH: "POST",
    MESSAGES_PATH: "POST",
    STATUS_PATH: "GET",
    HEALTH_PATH: "GET",
}
_INFERENCE_PATHS = {CHAT_PATH, MESSAGES_PATH}
_LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
_MIN_TOKEN_LENGTH = 32
_CACHE_STORE_HEADER = "X-oMLX-Cache-Store"
_FORWARDED_REQUEST_HEADERS = ("content-type", "accept", "anthropic-version")
_FORWARDED_RESPONSE_HEADERS = ("content-type", "cache-control")
_CONTROL_TIMEOUT = 5.0


@dataclass(frozen=True)
class GatewayConfig:
    upstream_url: str
    upstream_key: str
    tokens: dict[str, str]
    max_body_bytes: int = 262144
    max_reply_tokens: int = 2048
    max_in_flight: int = 2


def _refuse(status: int, message: str, **headers: str) -> JSONResponse:
    return JSONResponse({"error": {"message": message}}, status, headers=headers)


def _presented_token(request: Request) -> str | None:
    authorization = request.headers.get("authorization", "")
    scheme, _, value = authorization.partition(" ")
    if scheme.lower() == "bearer" and value:
        return value.strip()
    return request.headers.get("x-api-key")


def _worker_for(tokens: dict[str, str], presented: str | None) -> str | None:
    if presented is None:
        return None
    found = None
    for name, token in tokens.items():
        if hmac.compare_digest(token.encode(), presented.encode()):
            found = name
    return found


def _check_inference_body(path: str, body: Any, max_reply_tokens: int) -> str | None:
    """Return why a request is refused, or None. Fills in the reply cap."""
    if not isinstance(body, dict):
        return "request body must be a JSON object"
    if "mcp_servers" in body:
        return "mcp_servers is not allowed"
    tools = body.get("tools")
    if tools is not None:
        if not isinstance(tools, list):
            return "tools must be a list"
        allowed_types = {"function"} if path == CHAT_PATH else {None, "custom"}
        for tool in tools:
            if not isinstance(tool, dict) or tool.get("type") not in allowed_types:
                return "server-side tool types are not allowed"
    present = [f for f in ("max_tokens", "max_completion_tokens") if f in body]
    for field in present:
        value = body[field]
        if type(value) is not int or not 1 <= value <= max_reply_tokens:
            return f"{field} must be an integer from 1 to {max_reply_tokens}"
    if not present:
        body["max_tokens"] = max_reply_tokens
    return None


async def _read_capped(request: Request, limit: int) -> bytes | None:
    declared = request.headers.get("content-length")
    if declared is not None and declared.isdigit() and int(declared) > limit:
        return None
    chunks = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            return None
        chunks.append(chunk)
    return b"".join(chunks)


def _upstream_headers(request: Request, config: GatewayConfig) -> dict[str, str]:
    headers = {
        name: request.headers[name]
        for name in _FORWARDED_REQUEST_HEADERS
        if name in request.headers
    }
    cache_store = request.headers.get(_CACHE_STORE_HEADER, "").lower()
    if cache_store in ("on", "off"):
        headers[_CACHE_STORE_HEADER] = cache_store
    headers["authorization"] = f"Bearer {config.upstream_key}"
    return headers


def _response_headers(upstream: httpx.Response) -> dict[str, str]:
    return {
        name: upstream.headers[name]
        for name in _FORWARDED_RESPONSE_HEADERS
        if name in upstream.headers
    }


async def _admission_refusal(
    client: httpx.AsyncClient, config: GatewayConfig
) -> str | None:
    """Return why oMLX cannot take a call right now, from fresh readings."""
    auth = {"authorization": f"Bearer {config.upstream_key}"}
    try:
        health = await client.get(HEALTH_PATH, timeout=_CONTROL_TIMEOUT)
        status = await client.get(STATUS_PATH, headers=auth, timeout=_CONTROL_TIMEOUT)
        health_body = health.json()
        status_body = status.json()
    except (httpx.HTTPError, ValueError):
        return "oMLX did not answer its health and status checks"
    if health.status_code != 200 or health_body.get("status") != "healthy":
        return "oMLX is not healthy"
    if status.status_code != 200 or status_body.get("status") != "ok":
        return "oMLX status is not ok"
    if status_body.get("models_loaded", 0) < 1:
        return "no model is loaded"
    return None


class _UpstreamStream(StreamingResponse):
    """Relay an upstream stream and give the slot back however the call ends.

    A generator's own finally block never runs when the client disconnects
    before the first chunk is sent, so the release sits around the response.
    """

    def __init__(self, upstream: httpx.Response, release) -> None:
        super().__init__(
            upstream.aiter_raw(), upstream.status_code, _response_headers(upstream)
        )
        self._upstream = upstream
        self._release = release

    async def __call__(self, scope, receive, send) -> None:
        try:
            await super().__call__(scope, receive, send)
        finally:
            await self._upstream.aclose()
            self._release()


def build_app(config: GatewayConfig, client: httpx.AsyncClient) -> Starlette:
    slots = {"free": config.max_in_flight}

    def release_slot() -> None:
        slots["free"] += 1

    async def handle(request: Request) -> Response:
        path = request.scope["path"]
        raw_path = request.scope.get("raw_path")
        if raw_path is not None and raw_path.decode("latin-1") != path:
            return _refuse(404, "route not allowed")
        method = _ALLOWED_METHODS.get(path)
        if method is None or request.method != method:
            return _refuse(404, "route not allowed")

        worker = _worker_for(config.tokens, _presented_token(request))
        if worker is None:
            return _refuse(401, "a gateway token is required")

        if path not in _INFERENCE_PATHS:
            try:
                upstream = await client.get(
                    path,
                    headers=_upstream_headers(request, config),
                    timeout=_CONTROL_TIMEOUT,
                )
            except httpx.HTTPError:
                return _refuse(502, "oMLX is unreachable")
            return Response(
                upstream.content, upstream.status_code, _response_headers(upstream)
            )

        raw = await _read_capped(request, config.max_body_bytes)
        if raw is None:
            return _refuse(413, f"request is over {config.max_body_bytes} bytes")
        try:
            body = json.loads(raw)
        except (ValueError, RecursionError):
            return _refuse(400, "request body must be JSON")
        refusal = _check_inference_body(path, body, config.max_reply_tokens)
        if refusal is not None:
            return _refuse(400, refusal)

        if slots["free"] < 1:
            return _refuse(429, "too many calls in flight", **{"Retry-After": "1"})
        slots["free"] -= 1
        released = False
        try:
            unavailable = await _admission_refusal(client, config)
            if unavailable is not None:
                return _refuse(503, unavailable, **{"Retry-After": "5"})
            upstream = await client.send(
                client.build_request(
                    "POST",
                    path,
                    headers=_upstream_headers(request, config),
                    content=json.dumps(body).encode(),
                    timeout=None,
                ),
                stream=True,
            )
            logger.info(
                "worker=%s path=%s status=%s", worker, path, upstream.status_code
            )
            released = True
            return _UpstreamStream(upstream, release_slot)
        except httpx.HTTPError:
            return _refuse(502, "oMLX is unreachable")
        finally:
            if not released:
                slots["free"] += 1

    @asynccontextmanager
    async def lifespan(_app):
        yield
        await client.aclose()

    routes = [
        Route(
            "/{path:path}",
            handle,
            methods=["GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS"],
        )
    ]
    return Starlette(routes=routes, lifespan=lifespan)


def _read_private_file(path: str) -> str:
    if os.stat(path).st_mode & (stat.S_IRWXG | stat.S_IRWXO):
        raise SystemExit(f"{path} must not be readable by group or others (chmod 600)")
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def load_tokens(path: str) -> dict[str, str]:
    """Read a JSON object of worker name to token."""
    tokens = json.loads(_read_private_file(path))
    if not isinstance(tokens, dict) or not tokens:
        raise SystemExit("tokens file must be a non-empty JSON object")
    for name, token in tokens.items():
        if not isinstance(token, str) or len(token) < _MIN_TOKEN_LENGTH:
            raise SystemExit(
                f"token for {name!r} must be a string of at least "
                f"{_MIN_TOKEN_LENGTH} characters"
            )
    if len(set(tokens.values())) != len(tokens):
        raise SystemExit("each worker needs its own token")
    return tokens


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Loopback inference-only gateway for an oMLX server"
    )
    parser.add_argument("--port", type=int, default=18080)
    parser.add_argument("--upstream-url", default="http://127.0.0.1:8080")
    parser.add_argument("--upstream-key-file", required=True)
    parser.add_argument("--tokens-file", required=True)
    parser.add_argument("--max-body-bytes", type=int, default=262144)
    parser.add_argument("--max-reply-tokens", type=int, default=2048)
    parser.add_argument("--max-in-flight", type=int, default=2)
    args = parser.parse_args(argv)

    if urlsplit(args.upstream_url).hostname not in _LOOPBACK_HOSTS:
        parser.error("--upstream-url must be a loopback address")
    upstream_key = _read_private_file(args.upstream_key_file).strip()
    if not upstream_key:
        parser.error("--upstream-key-file is empty")
    config = GatewayConfig(
        upstream_url=args.upstream_url,
        upstream_key=upstream_key,
        tokens=load_tokens(args.tokens_file),
        max_body_bytes=args.max_body_bytes,
        max_reply_tokens=args.max_reply_tokens,
        max_in_flight=args.max_in_flight,
    )
    logging.basicConfig(level=logging.INFO)
    client = httpx.AsyncClient(base_url=config.upstream_url)
    uvicorn.run(
        build_app(config, client),
        host="127.0.0.1",
        port=args.port,
        access_log=False,
    )


if __name__ == "__main__":
    main()
