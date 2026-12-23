# Copyright 2026 MSPbots.ai
# SPDX-License-Identifier: Apache-2.0
"""Generated tools ship switched off: listed and run only for requests that carry the explicit header.

Everything is offline: httpx.AsyncClient.send is replaced, nothing reaches the vendor.
"""
import json

import httpx
import pytest
from starlette.testclient import TestClient

from slide_mcp import __main__ as entry
from slide_mcp.server import create_app
from slide_mcp.tools import explicit
from slide_mcp.tools.generated_ops import OPS

OPEN = {explicit.HEADER: "1"}
CREDS = {"X-Slide-Api-Key": "tok"}
OK_BODY = {"data": [], "pagination": {"total": 0}}


def _result(response):
    if response.headers["content-type"].startswith("text/event-stream"):  # the transport answers as one SSE message
        data = [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]
        return json.loads(data[-1])["result"]
    return response.json()["result"]


def _server(**kw):
    return create_app(**kw)


def build_http_app(app):
    return app  # create_app already returns the production ASGI app (health + MCP + credential middleware)


@pytest.fixture
def rpc(monkeypatch):
    sent = []

    async def send(client, request, **kw):
        sent.append(request)
        return httpx.Response(200, json=OK_BODY, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    with TestClient(build_http_app(_server(check_grant=explicit.opened))) as client:

        def call(method, params=None, headers=None):
            r = client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
                headers={"Accept": "application/json, text/event-stream", **CREDS, **(headers or {})},
            )
            assert r.status_code == 200, r.text
            return _result(r)

        call.sent = sent
        yield call


@pytest.fixture
def before(monkeypatch):
    """The same server as it was before the switch: built without check_grant."""

    async def send(client, request, **kw):
        return httpx.Response(200, json=OK_BODY, request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    with TestClient(build_http_app(_server())) as client:
        r = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={"Accept": "application/json, text/event-stream", **CREDS},
        )
        assert r.status_code == 200, r.text
        yield {t["name"]: t for t in _result(r)["tools"]}


def tools(result):
    return {t["name"]: t for t in result["tools"]}


def _served(cls=None):
    from slide_mcp.tools import generated as G
    return [op["name"] for op in OPS if (cls is None or op["cls"] == cls) and op["name"] not in G.EXCLUDED]


def _args(op):
    vals = {"string": "v1", "integer": 7, "number": 1.5, "boolean": True, "object": {}}
    args = {p["py"]: ([vals.get(p["item"], "v1")] if p["type"] == "array" else p["enum"][0] if p.get("enum") else vals.get(p["type"], "v1"))
            for p in op["params"] if p["req"]}
    if op.get("body") and op["body"].get("req"):
        args["body"] = {}
    return args


def _vendor_requests(rpc):
    return list(rpc.sent)


def test_listed_only_with_the_header(rpc, before):
    plain = tools(rpc("tools/list"))
    opened = tools(rpc("tools/list", headers=OPEN))
    assert plain == before  # without the header: exactly the tools there were before, listed identically
    new = set(opened) - set(plain)
    assert new == set(_served()) and new  # all four classes, one gate
    assert all(opened[n]["_meta"][explicit.MARK] is True for n in new)
    assert {n: opened[n] for n in plain} == plain
    assert set(tools(rpc("tools/list"))) == set(plain)


def test_a_new_tool_is_refused_without_the_header(rpc):
    op = next(o for o in OPS if o["cls"] == "read")
    refused = rpc("tools/call", {"name": op["name"], "arguments": _args(op)})
    assert refused["isError"] and "Unknown tool" in refused["content"][0]["text"]
    assert not rpc.sent  # nothing went to the vendor


def test_a_new_tool_runs_with_the_header(rpc):
    op = next(o for o in OPS if o["cls"] == "read")
    result = rpc("tools/call", {"name": op["name"], "arguments": _args(op)}, OPEN)
    assert not result.get("isError"), result
    assert len(_vendor_requests(rpc)) == 1


@pytest.mark.parametrize("cls", ["read", "write", "high_risk", "restricted_read"])
def test_no_class_runs_or_is_listed_without_the_header(rpc, cls):
    names = _served(cls)
    listed = tools(rpc("tools/list"))
    for name in names:
        assert name not in listed
        res = rpc("tools/call", {"name": name, "arguments": {}})
        assert res["isError"] and "Unknown tool" in res["content"][0]["text"]
    assert not rpc.sent


@pytest.mark.parametrize("cls", ["write", "high_risk", "restricted_read"])
def test_the_header_opens_every_class(rpc, cls):
    listed = tools(rpc("tools/list", headers=OPEN))
    assert set(_served(cls)) <= set(listed)


def test_production_entry_passes_the_gate(monkeypatch):
    import importlib

    import slide_mcp.server as server

    seen = {}

    def fake(check_grant=None):
        seen["check_grant"] = check_grant
        return object()

    monkeypatch.setattr(server, "create_app", fake)
    try:
        importlib.reload(entry)  # the module-level `app` is what uvicorn serves
        assert seen["check_grant"] is explicit.opened
    finally:
        monkeypatch.undo()
        importlib.reload(entry)
