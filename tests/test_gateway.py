# SPDX-License-Identifier: Apache-2.0
"""Tests for the inference-only gateway, against an in-process fake oMLX."""

import asyncio
import contextlib
import json
import os

import httpx
import pytest
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Route

from omlx.gateway import GatewayConfig, build_app, load_tokens

UPSTREAM_KEY = "fake-upstream-key-not-a-secret"
TOKENS = {
    "pmqu": "fake-token-pmqu-0123456789abcdef0123456789",
    "agent": "fake-token-agent-0123456789abcdef0123456789",
}


class FakeOmlx:
    """Stands in for the oMLX server and records what reaches it."""

    def __init__(self):
        self.calls = []
        self.healthy = True
        self.models_loaded = 1
        self.hold = None
        self.app = Starlette(
            routes=[
                Route("/health", self.health),
                Route("/api/status", self.status),
                Route("/v1/chat/completions", self.chat, methods=["POST"]),
                Route("/v1/messages", self.chat, methods=["POST"]),
                Route("/admin/api/settings", self.chat, methods=["POST"]),
                Route("/v1/mcp/execute", self.chat, methods=["POST"]),
            ]
        )

    async def health(self, request: Request):
        self.calls.append(("health", request.url.path))
        return JSONResponse({"status": "healthy" if self.healthy else "loading"})

    async def status(self, request: Request):
        self.calls.append(("status", request.url.path))
        if request.headers.get("authorization") != f"Bearer {UPSTREAM_KEY}":
            return JSONResponse({"detail": "API key required"}, 401)
        return JSONResponse({"status": "ok", "models_loaded": self.models_loaded})

    async def chat(self, request: Request):
        body = await request.json()
        self.calls.append(("chat", request.url.path, dict(request.headers), body))
        if self.hold is not None:
            await self.hold.wait()

        async def stream():
            yield b"data: one\n\n"
            yield b"data: [DONE]\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream")


@pytest.fixture
def omlx():
    return FakeOmlx()


def make_gateway(omlx: FakeOmlx, **overrides) -> httpx.AsyncClient:
    config = GatewayConfig(
        upstream_url="http://omlx.test",
        upstream_key=UPSTREAM_KEY,
        tokens=TOKENS,
        **overrides,
    )
    upstream = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=omlx.app), base_url="http://omlx.test"
    )
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=build_app(config, upstream)),
        base_url="http://gateway.test",
    )


def auth(worker="pmqu"):
    return {"Authorization": f"Bearer {TOKENS[worker]}"}


CHAT = {"model": "m", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 16}


async def test_chat_is_forwarded_with_the_gateway_key_not_the_worker_token(omlx):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post("/v1/chat/completions", json=CHAT, headers=auth())
    assert response.status_code == 200
    assert response.text == "data: one\n\ndata: [DONE]\n\n"
    chat = next(c for c in omlx.calls if c[0] == "chat")
    assert chat[2]["authorization"] == f"Bearer {UPSTREAM_KEY}"
    assert TOKENS["pmqu"] not in json.dumps(chat[2])


async def test_status_and_health_are_forwarded(omlx):
    async with make_gateway(omlx) as gateway:
        status = await gateway.get("/api/status", headers=auth())
        health = await gateway.get("/health", headers=auth("agent"))
    assert status.json() == {"status": "ok", "models_loaded": 1}
    assert health.json() == {"status": "healthy"}


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/admin/api/settings"),
        ("POST", "/admin/api/models/m/load"),
        ("POST", "/v1/mcp/execute"),
        ("GET", "/v1/models"),
        ("GET", "/v1/chat/completions"),
        ("POST", "/health"),
        ("POST", "/v1/chat/completions/"),
        ("POST", "/v1/chat/%63ompletions"),
        ("POST", "/v1/chat/completions/../../admin/api/settings"),
    ],
)
async def test_routes_outside_the_allowlist_are_refused(omlx, method, path):
    async with make_gateway(omlx) as gateway:
        response = await gateway.request(method, path, json=CHAT, headers=auth())
    assert response.status_code == 404
    assert omlx.calls == []


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": "Bearer wrong"},
        {"Authorization": f"Bearer {UPSTREAM_KEY}"},
        {"x-api-key": "wrong"},
    ],
)
async def test_calls_without_a_worker_token_are_refused(omlx, headers):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post(
            "/v1/chat/completions", json=CHAT, headers=headers
        )
    assert response.status_code == 401
    assert omlx.calls == []


async def test_x_api_key_header_carries_a_worker_token(omlx):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post(
            "/v1/messages", json=CHAT, headers={"x-api-key": TOKENS["agent"]}
        )
    assert response.status_code == 200


@pytest.mark.parametrize(
    "extra",
    [
        {"tools": [{"type": "web_search_20250305", "name": "web_search"}]},
        {"tools": [{"type": "bash_20250124", "name": "bash"}]},
        {"mcp_servers": [{"type": "url", "url": "http://x"}]},
    ],
)
async def test_messages_with_server_side_tools_are_refused(omlx, extra):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post(
            "/v1/messages", json={**CHAT, **extra}, headers=auth()
        )
    assert response.status_code == 400
    assert omlx.calls == []


async def test_client_function_tools_pass(omlx):
    custom = {"name": "lookup", "input_schema": {"type": "object"}}
    function = {"type": "function", "function": {"name": "lookup"}}
    async with make_gateway(omlx) as gateway:
        messages = await gateway.post(
            "/v1/messages", json={**CHAT, "tools": [custom]}, headers=auth()
        )
        chat = await gateway.post(
            "/v1/chat/completions", json={**CHAT, "tools": [function]}, headers=auth()
        )
    assert (messages.status_code, chat.status_code) == (200, 200)


async def test_chat_with_a_non_function_tool_is_refused(omlx):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post(
            "/v1/chat/completions",
            json={**CHAT, "tools": [{"type": "web_search"}]},
            headers=auth(),
        )
    assert response.status_code == 400


async def test_oversize_body_is_refused_before_reaching_omlx(omlx):
    big = {**CHAT, "messages": [{"role": "user", "content": "x" * 600}]}
    async with make_gateway(omlx, max_body_bytes=500) as gateway:
        response = await gateway.post("/v1/chat/completions", json=big, headers=auth())
    assert response.status_code == 413
    assert omlx.calls == []


@pytest.mark.parametrize("value", [0, 2049, "9", True, None])
async def test_reply_cap_rejects_out_of_range_max_tokens(omlx, value):
    async with make_gateway(omlx, max_reply_tokens=2048) as gateway:
        response = await gateway.post(
            "/v1/chat/completions", json={**CHAT, "max_tokens": value}, headers=auth()
        )
    assert response.status_code == 400
    assert omlx.calls == []


async def test_missing_reply_limit_is_filled_with_the_cap(omlx):
    body = {k: v for k, v in CHAT.items() if k != "max_tokens"}
    async with make_gateway(omlx, max_reply_tokens=300) as gateway:
        await gateway.post("/v1/chat/completions", json=body, headers=auth())
    chat = next(c for c in omlx.calls if c[0] == "chat")
    assert chat[3]["max_tokens"] == 300


async def test_third_concurrent_call_is_refused_and_a_finished_call_frees_its_slot(
    omlx,
):
    omlx.hold = asyncio.Event()
    async with make_gateway(omlx, max_in_flight=2) as gateway:
        first = asyncio.create_task(
            gateway.post("/v1/chat/completions", json=CHAT, headers=auth("pmqu"))
        )
        second = asyncio.create_task(
            gateway.post("/v1/chat/completions", json=CHAT, headers=auth("agent"))
        )
        while sum(c[0] == "chat" for c in omlx.calls) < 2:
            await asyncio.sleep(0)
        third = await asyncio.wait_for(
            gateway.post("/v1/chat/completions", json=CHAT, headers=auth("pmqu")), 2
        )
        omlx.hold.set()
        done = await asyncio.gather(first, second)
        fourth = await gateway.post(
            "/v1/chat/completions", json=CHAT, headers=auth("pmqu")
        )
    assert third.status_code == 429
    assert third.headers["retry-after"] == "1"
    assert [r.status_code for r in done] == [200, 200]
    assert fourth.status_code == 200


async def test_call_is_refused_while_omlx_is_loading(omlx):
    omlx.healthy = False
    async with make_gateway(omlx) as gateway:
        response = await gateway.post("/v1/chat/completions", json=CHAT, headers=auth())
    assert response.status_code == 503
    assert not any(c[0] == "chat" for c in omlx.calls)


async def test_call_is_refused_when_no_model_is_loaded(omlx):
    omlx.models_loaded = 0
    async with make_gateway(omlx) as gateway:
        response = await gateway.post("/v1/chat/completions", json=CHAT, headers=auth())
    assert response.status_code == 503
    assert not any(c[0] == "chat" for c in omlx.calls)


async def test_admission_reads_status_afresh_for_every_call(omlx):
    async with make_gateway(omlx) as gateway:
        for _ in range(2):
            await gateway.post("/v1/chat/completions", json=CHAT, headers=auth())
    assert [c[0] for c in omlx.calls].count("status") == 2


def test_tokens_file_must_be_private_distinct_and_long(tmp_path):
    path = tmp_path / "tokens.json"
    path.write_text(json.dumps(TOKENS))
    os.chmod(path, 0o644)
    with pytest.raises(SystemExit, match="chmod 600"):
        load_tokens(str(path))
    os.chmod(path, 0o600)
    assert load_tokens(str(path)) == TOKENS

    path.write_text(json.dumps({"a": TOKENS["pmqu"], "b": TOKENS["pmqu"]}))
    with pytest.raises(SystemExit, match="own token"):
        load_tokens(str(path))
    path.write_text(json.dumps({"a": "short"}))
    with pytest.raises(SystemExit, match="at least 32"):
        load_tokens(str(path))


def _chat_scope(worker="pmqu"):
    return {
        "type": "http",
        "method": "POST",
        "path": "/v1/chat/completions",
        "raw_path": b"/v1/chat/completions",
        "query_string": b"",
        "headers": [
            (b"authorization", b"Bearer " + TOKENS[worker].encode()),
            (b"content-type", b"application/json"),
        ],
        "http_version": "1.1",
        "scheme": "http",
        "server": ("gateway.test", 80),
        "client": ("127.0.0.1", 1),
        "root_path": "",
    }


async def _call_with_vanishing_client(app, block_response_start):
    sent = []
    requested = False

    async def receive():
        nonlocal requested
        if not requested:
            requested = True
            return {
                "type": "http.request",
                "body": json.dumps(CHAT).encode(),
                "more_body": False,
            }
        await asyncio.sleep(0.05)
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)
        if block_response_start:
            await asyncio.sleep(10)

    with contextlib.suppress(asyncio.TimeoutError):
        await asyncio.wait_for(app(_chat_scope(), receive, send), 2)
    return sent


async def test_slot_is_freed_when_the_client_leaves_before_the_response_starts(omlx):
    config = GatewayConfig(
        upstream_url="http://omlx.test",
        upstream_key=UPSTREAM_KEY,
        tokens=TOKENS,
        max_in_flight=1,
    )
    upstream = httpx.AsyncClient(
        transport=httpx.ASGITransport(app=omlx.app), base_url="http://omlx.test"
    )
    app = build_app(config, upstream)

    await _call_with_vanishing_client(app, block_response_start=True)
    sent = await _call_with_vanishing_client(app, block_response_start=False)

    assert sent[0]["status"] == 200


async def test_deeply_nested_json_is_a_400_not_a_crash(omlx):
    async with make_gateway(omlx) as gateway:
        response = await gateway.post(
            "/v1/chat/completions", content=b"[" * 100000, headers=auth()
        )
    assert response.status_code == 400
