"""Login and validate behaviour of the ViewPower client."""

from __future__ import annotations

import json
from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from custom_components.viewpower.client import (
    ViewPowerAuthError,
    ViewPowerClient,
    ViewPowerNotInitializedError,
    base_url,
    host_unique_id,
    normalize_host,
)
from custom_components.viewpower.const import DEFAULT_PASSWORD, DEFAULT_USERNAME

FIXTURES = Path(__file__).parent / "fixtures"
MONITOR = (FIXTURES / "reqMonitorData-live-2026-12-14.json").read_text(encoding="utf-8")


@pytest.mark.enable_socket
@pytest.mark.asyncio
async def test_login_success_and_failure() -> None:
    app = web.Application()

    async def login(request: web.Request) -> web.Response:
        data = await request.post()
        assert data.get("username") == DEFAULT_USERNAME
        assert "password" in data
        assert data.get("loginType") == "local"
        if data.get("password") == DEFAULT_PASSWORD:
            return web.Response(text="success")
        return web.Response(text="failure")

    async def login_value(_: web.Request) -> web.Response:
        return web.Response(text="1")

    async def initialized(_: web.Request) -> web.Response:
        return web.Response(text="data:SYSTEM_INITIALIZED")

    async def monitor(_: web.Request) -> web.Response:
        return web.Response(text=MONITOR, content_type="application/json")

    app.router.add_post("/ViewPower/login/userLogin", login)
    app.router.add_get("/ViewPower/login/getLoginValue", login_value)
    app.router.add_get("/ViewPower/isInitialized", initialized)
    app.router.add_get("/ViewPower/workstatus/reqMonitorData", monitor)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # noqa: SLF001
    base = f"http://127.0.0.1:{port}/ViewPower/"

    try:
        async with aiohttp.ClientSession() as session:
            client = ViewPowerClient(
                session, base, DEFAULT_USERNAME, DEFAULT_PASSWORD
            )
            await client.async_login()
            assert await client.async_get_login_value() == "1"
            payload = await client.async_get_monitor()
            assert "workInfo" in payload
            assert json.loads(MONITOR)["portName"] == payload["portName"]

            bad = ViewPowerClient(session, base, DEFAULT_USERNAME, "wrongpass")
            with pytest.raises(ViewPowerAuthError):
                await bad.async_login()
    finally:
        await runner.cleanup()


@pytest.mark.enable_socket
@pytest.mark.asyncio
async def test_validate_requires_initialized_and_login() -> None:
    app = web.Application()
    state = {"init": "data:SYSTEM_INITIALIZED_FAILED"}

    async def initialized(_: web.Request) -> web.Response:
        return web.Response(text=state["init"])

    async def login(_: web.Request) -> web.Response:
        return web.Response(text="success")

    async def monitor(_: web.Request) -> web.Response:
        return web.Response(text=MONITOR, content_type="application/json")

    app.router.add_get("/ViewPower/isInitialized", initialized)
    app.router.add_post("/ViewPower/login/userLogin", login)
    app.router.add_get("/ViewPower/workstatus/reqMonitorData", monitor)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # noqa: SLF001
    base = f"http://127.0.0.1:{port}/ViewPower/"

    try:
        async with aiohttp.ClientSession() as session:
            client = ViewPowerClient(
                session, base, DEFAULT_USERNAME, DEFAULT_PASSWORD
            )
            with pytest.raises(ViewPowerNotInitializedError):
                await client.async_validate()
            state["init"] = "data:SYSTEM_INITIALIZED"
            await client.async_validate()
    finally:
        await runner.cleanup()


def test_normalize_host() -> None:
    assert normalize_host("http://hyperv-muc2025.altanis.de") == (
        "hyperv-muc2025.altanis.de"
    )
    assert normalize_host("https://host.example/ViewPower") == "host.example"
    assert normalize_host("host.example:15178") == "host.example"
    assert normalize_host("http://192.168.1.10:15178/ViewPower/") == "192.168.1.10"
    assert normalize_host("fd00::20") == "[fd00::20]"
    assert normalize_host("[fd00::20]") == "[fd00::20]"
    assert normalize_host("[2001:db8::1]:15178") == "[2001:db8::1]"
    assert normalize_host("http://[2001:db8::1]:15178/ViewPower/") == "[2001:db8::1]"
    assert host_unique_id("[2001:0db8::1]") == "[2001:db8::1]"
    assert host_unique_id("[2001:0db8::1]") == host_unique_id("[2001:db8::1]")


def test_base_url() -> None:
    assert base_url("host", 15178) == "http://host:15178/ViewPower/"
    assert base_url("host", 15178, "ViewPower") == "http://host:15178/ViewPower/"
    assert base_url("fd00::20", 15178) == "http://[fd00::20]:15178/ViewPower/"
    assert base_url("192.168.1.10", 15178) == "http://192.168.1.10:15178/ViewPower/"
    assert (
        base_url("http://hyperv-muc2025.altanis.de", 15178)
        == "http://hyperv-muc2025.altanis.de:15178/ViewPower/"
    )


def test_factory_defaults() -> None:
    assert DEFAULT_USERNAME == "Administrator"
    assert DEFAULT_PASSWORD == "administrator"
