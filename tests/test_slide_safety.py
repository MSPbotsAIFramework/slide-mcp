"""Slide specifics: secrets only in their own tools, changes sent once, uncertain outcomes reported as such."""
import json

import httpx
import pytest
from mcp.server.fastmcp import FastMCP

from slide_mcp.api_client import SlideClient
from slide_mcp.tools import generated as G
from slide_mcp.tools.generated_ops import OPS

BY = {o["name"]: o for o in OPS}
APP = FastMCP("t")
G.register(APP, lambda: SlideClient("tok", "https://api.slide.tech"), check_grant=lambda n: True, shape=__import__("slide_mcp.tools.generated_shape", fromlist=["shape"]).shape)


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    import asyncio

    async def fast(*a, **k):
        return None

    monkeypatch.setattr(asyncio, "sleep", fast)


def _text(res):
    content = getattr(res, "content", None) or (res[0] if isinstance(res, tuple) else res)
    return "\n".join(getattr(c, "text", str(c)) for c in content)


def _args(name, **extra):
    op = BY[name]
    a = {p["py"]: "x1" for p in op["params"] if p["req"]}
    for p in op["params"]:
        if p["req"] and p.get("enum"):
            a[p["py"]] = p["enum"][0]
    if op["body"] and op["body"]["req"]:
        a["body"] = {"k": "v"}
    a.update(extra)
    return a


def _serve(monkeypatch, make):
    seen = []

    async def send(client, request, **kw):
        seen.append(request)
        out = make(request)
        if isinstance(out, Exception):
            raise out
        return out

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
    return seen


async def _call(name, **extra):
    return _text(await APP.call_tool(name, _args(name, **extra)))


SECRETS = {
    "slide_agent_by_id": {"agent_id": "ag_1", "passphrases": [{"agent_passphrase_id": "p1", "name": "n", "passphrase": "PW-agent"}]},
    "slide_agent_pre_pair": {"pair_code": "PW-pair", "agent_id": "ag_1"},
    "slide_network_by_id": {"network_id": "n1", "ipsec_conns": [{"ipsec_id": "i1", "psk": "PW-psk"}],
                            "wg_peers": [{"wg_peer_id": "w1", "wg_private_key": "PW-wg", "wg_public_key": "pub"}]},
    "slide_network_ipsec_conn_create": {"ipsec_id": "i1", "psk": "PW-psk"},
    "slide_network_wgpeer_create": {"wg_peer_id": "w1", "wg_private_key": "PW-wg"},
    "slide_image_by_id": {"image_export_id": "im1", "password": "PW-img"},
    "slide_image_create": {"image_export_id": "im1", "password": "PW-img"},
    "slide_virt_by_id": {"virt_id": "v1", "vnc_password": "PW-vnc"},
    "slide_virt_create": {"virt_id": "v1", "vnc_password": "PW-vnc"},
    "slide_saas_restore_link_create": {"restore_id": "r1", "url": "https://x/PW-url"},
}
# Same payloads, as ordinary tools return them (lists and other tools that carry the same records).
CARRIERS = {
    "slide_agents": {"data": [SECRETS["slide_agent_by_id"]]},
    "slide_agent_update": SECRETS["slide_agent_by_id"],
    "slide_agent_pair": SECRETS["slide_agent_by_id"],
    "slide_agent_passphrase_add": {"agent_passphrase_id": "p1", "name": "n", "passphrase": "PW-agent"},
    "slide_networks": {"data": [SECRETS["slide_network_by_id"]]},
    "slide_network_update": SECRETS["slide_network_by_id"],
    "slide_network_ipsec_conn_update": SECRETS["slide_network_ipsec_conn_create"],
    "slide_network_wgpeer_update": SECRETS["slide_network_wgpeer_create"],
    "slide_images": {"data": [SECRETS["slide_image_by_id"]]},
    "slide_image_update": SECRETS["slide_image_by_id"],
    "slide_virts": {"data": [SECRETS["slide_virt_by_id"]]},
    "slide_virt_update": SECRETS["slide_virt_by_id"],
    "slide_saas_restores": {"data": [SECRETS["slide_saas_restore_link_create"]]},
}


@pytest.mark.asyncio
@pytest.mark.parametrize("name", sorted(SECRETS))
async def test_secret_tool_returns_plain_text_and_says_so(monkeypatch, name):
    _serve(monkeypatch, lambda r: httpx.Response(200, json=SECRETS[name], request=r))
    tool = [t for t in await APP.list_tools() if t.name == name][0]
    assert tool.description.startswith("Returns a password / secret in plain text")
    out = await _call(name)
    assert any(v in out for v in ("PW-agent", "PW-pair", "PW-psk", "PW-wg", "PW-img", "PW-vnc", "PW-url")), out


@pytest.mark.asyncio
@pytest.mark.parametrize("name", sorted(CARRIERS))
async def test_other_tools_withhold_secrets(monkeypatch, name):
    _serve(monkeypatch, lambda r: httpx.Response(200, json=CARRIERS[name], request=r))
    out = await _call(name)
    assert "PW-" not in out, out
    assert not BY[name]["name"] in G.SECRET_TOOLS
    tool = [t for t in await APP.list_tools() if t.name == name][0]
    assert "plain text" not in tool.description.split("[")[0]


def test_secret_tools_are_not_plain_reads():
    assert all(BY[n]["cls"] != "read" for n in G.SECRET_TOOLS)
    assert BY["slide_agent_pre_pair"]["cls"] == "high_risk"


def test_pdf_downloads_are_not_registered():
    assert set(G.EXCLUDED) == {"slide_billing_invoice_pdf", "slide_billing_credit_memo_pdf", "slide_billing_quote_pdf"}
    assert all(n in BY for n in G.EXCLUDED)


@pytest.mark.asyncio
async def test_all_four_classes_registered_and_gated():
    tools = {t.name: t for t in await APP.list_tools()}
    for op in OPS:
        if op["name"] in G.EXCLUDED:
            assert op["name"] not in tools
            continue
        t = tools[op["name"]]
        assert t.meta["requiresExplicitGrant"] is True
        assert "[not yet tested with a live account]" in t.description
    assert {o["cls"] for o in OPS} == {"read", "restricted_read", "write", "high_risk"}


@pytest.mark.asyncio
async def test_change_descriptions_say_what_changes():
    tools = {t.name: t for t in await APP.list_tools()}
    for op in OPS:
        if op["name"] in G.EXCLUDED:
            continue
        if op["cls"] in ("write", "high_risk"):
            assert op["name"] in G.EFFECTS and G.EFFECTS[op["name"]] in tools[op["name"]].description
            ann = tools[op["name"]].annotations
            assert ann.readOnlyHint is False
            assert (ann.destructiveHint is True) if op["method"] == "DELETE" or op["cls"] == "high_risk" else True
        else:
            assert tools[op["name"]].annotations.readOnlyHint is True


WRITE = "slide_client_update"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [429, 500, 502, 503])
async def test_change_is_sent_once(monkeypatch, status):
    seen = _serve(monkeypatch, lambda r: httpx.Response(status, json={"message": "m"}, request=r))
    data = json.loads(await _call(WRITE))["error"]
    assert len(seen) == 1
    if status == 429:
        assert data["retryable"] is True and "Nothing was changed" in data["message"]
    else:
        assert data["retryable"] is False and "may already have been carried out" in data["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [301, 302, 307, 308])
async def test_redirect_on_change_is_unknown_and_not_followed(monkeypatch, status):
    seen = _serve(monkeypatch, lambda r: httpx.Response(status, headers={"location": "https://evil.example/x"}, request=r))
    data = json.loads(await _call(WRITE))["error"]
    assert len(seen) == 1 and data["retryable"] is False and "may already have been carried out" in data["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("exc", [httpx.ReadTimeout("t"), httpx.ConnectError("c"), httpx.RemoteProtocolError("p")])
async def test_transport_failure_on_change_is_unknown(monkeypatch, exc):
    seen = _serve(monkeypatch, lambda r: exc)
    data = json.loads(await _call(WRITE))["error"]
    assert len(seen) == 1 and data["retryable"] is False and "may already have been carried out" in data["message"]


@pytest.mark.asyncio
@pytest.mark.parametrize("resp", [
    lambda r: httpx.Response(200, content=b"<html>ok</html>", headers={"content-type": "text/html"}, request=r),
    lambda r: httpx.Response(200, content=b"", request=r),
    lambda r: httpx.Response(202, content=b"", request=r),
])
async def test_unclear_success_answer_to_change_is_unknown(monkeypatch, resp):
    _serve(monkeypatch, resp)
    data = json.loads(await _call(WRITE))["error"]
    assert data["retryable"] is False and "may already have been carried out" in data["message"]


@pytest.mark.asyncio
async def test_real_204_and_json_answers_are_success(monkeypatch):
    _serve(monkeypatch, lambda r: httpx.Response(204, request=r))
    assert json.loads(await _call("slide_client_delete")).get("ok") is True
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"client_id": "c1", "name": "n"}, request=r))
    assert json.loads(await _call(WRITE))["client_id"] == "c1"


@pytest.mark.asyncio
async def test_vendor_4xx_reason_is_shown_and_not_retryable(monkeypatch):
    _serve(monkeypatch, lambda r: httpx.Response(409, json={"codes": ["err_x"], "message": "name taken"}, request=r))
    data = json.loads(await _call(WRITE))["error"]
    assert data["retryable"] is False and "name taken" in data["message"]


@pytest.mark.asyncio
async def test_read_is_still_retried_on_429(monkeypatch):
    calls = []

    def make(r):
        calls.append(1)
        return httpx.Response(429 if len(calls) < 3 else 200, json={"data": []}, request=r)

    _serve(monkeypatch, make)
    await _call("slide_clients")
    assert len(calls) == 3


@pytest.mark.asyncio
async def test_new_read_operations_call_the_right_paths(monkeypatch):
    seen = _serve(monkeypatch, lambda r: httpx.Response(200, json={"data": []}, request=r))
    for name, path in (("slide_summary", "/v1/summary"), ("slide_me", "/v1/me"), ("slide_replications", "/v1/replication"),
                       ("slide_search", "/v1/search"), ("slide_agent_storage_history", "/v1/agent/x1/storage-history"),
                       ("slide_device_storage_history", "/v1/device/x1/storage-history"),
                       ("slide_replication_by_id", "/v1/replication/x1")):
        await _call(name)
        assert seen[-1].url.path == path and seen[-1].method == "GET"


@pytest.mark.asyncio
async def test_truncated_list_says_how_to_continue(monkeypatch):
    rows = [{"id": str(i), "name": "n%d" % i} for i in range(120)]
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"data": rows, "pagination": {"total": 120}}, request=r))
    out = await _call("slide_clients", limit=120)
    assert "offset" in out.lower() or "next" in out.lower(), out[-400:]


@pytest.mark.asyncio
async def test_big_page_keeps_whole_rows_and_names_next_offset(monkeypatch):
    rows = [{"id": str(i), "name": "n" * 1500} for i in range(50)]
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"data": rows, "pagination": {"total": 500, "next_offset": 50}}, request=r))
    body = json.loads(await _call("slide_clients", limit=50, offset=100))
    k = len(body["data"])
    assert 0 < k < 50 and f"offset={100 + k}" in body["_truncated"]


@pytest.mark.asyncio
async def test_service_reset_is_destructive():
    t = {t.name: t for t in await APP.list_tools()}["slide_agent_service_reset"]
    assert t.annotations.destructiveHint is True


def test_list_filters_from_spec_present():
    names = {p["py"] for p in BY["slide_backups"]["params"]}
    assert {"client_id", "status"} <= names
    assert "hostname" in {p["py"] for p in BY["slide_devices"]["params"]}


@pytest.mark.asyncio
async def test_shaped_page_has_no_stale_next_offset(monkeypatch):
    rows = [{"id": str(i), "name": "n" * 1500} for i in range(50)]
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"data": rows, "pagination": {"total": 500, "next_offset": 50}}, request=r))
    body = json.loads(await _call("slide_clients", limit=50, offset=100))
    assert "next_offset" not in body.get("pagination", {})


@pytest.mark.asyncio
async def test_tool_without_offset_gets_no_offset_advice(monkeypatch):
    rows = [{"id": str(i), "name": "n" * 1500} for i in range(25)]
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"data": rows, "pagination": {}}, request=r))
    assert "offset=" not in await _call("slide_search", q="a")


@pytest.mark.asyncio
async def test_cut_page_under_other_row_key_names_next_offset(monkeypatch):
    rows = [{"id": str(i), "name": "n" * 1500} for i in range(50)]
    _serve(monkeypatch, lambda r: httpx.Response(200, json={"backups": rows, "pagination": {"total": 500, "next_offset": 50}}, request=r))
    out = await _call("slide_saas_backups", limit=50, offset=100)
    assert "Continue with offset=1" in out and "next_offset" not in out
