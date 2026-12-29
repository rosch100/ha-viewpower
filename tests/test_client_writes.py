"""Write and reauth behaviour of the ViewPower client."""

from __future__ import annotations

from pathlib import Path

import aiohttp
import pytest
from aiohttp import web
from custom_components.viewpower.client import ViewPowerAuthError, ViewPowerClient
from custom_components.viewpower.const import (
    DEFAULT_PASSWORD,
    DEFAULT_USERNAME,
    REALTIME_BUZZER_ON,
)

MONITOR = (
    Path(__file__).parent / "fixtures" / "reqMonitorData-live-2026-12-14.json"
).read_text(encoding="utf-8")
SHUTDOWN = (
    Path(__file__).parent / "fixtures" / "shutdown-getDefaultLocal-live-2026-12-14.json"
).read_text(encoding="utf-8")


@pytest.mark.enable_socket
@pytest.mark.asyncio
async def test_update_local_shutdown_and_realtime_ctrl() -> None:
    app = web.Application()
    state = {"logged_in": False, "writes": []}

    async def login(request: web.Request) -> web.Response:
        data = await request.post()
        if data.get("password") == DEFAULT_PASSWORD:
            state["logged_in"] = True
            return web.Response(text="success")
        return web.Response(text="failure")

    async def initialized(_: web.Request) -> web.Response:
        return web.Response(text="data:SYSTEM_INITIALIZED")

    async def monitor(_: web.Request) -> web.Response:
        if not state["logged_in"]:
            return web.Response(text="nologin")
        return web.Response(text=MONITOR, content_type="application/json")

    async def shutdown_get(_: web.Request) -> web.Response:
        if not state["logged_in"]:
            return web.Response(text="nologin")
        return web.Response(text=SHUTDOWN, content_type="application/json")

    async def shutdown_update(request: web.Request) -> web.Response:
        if not state["logged_in"]:
            return web.Response(text="nologin")
        data = await request.post()
        state["writes"].append(("shutdown", dict(data)))
        state["shutdown_query"] = dict(request.query)
        return web.Response(text="success")

    async def realtime(request: web.Request) -> web.Response:
        if not state["logged_in"]:
            return web.Response(text="nologin")
        data = await request.post()
        state["writes"].append(("realtime", dict(data)))
        return web.Response(text="success")

    app.router.add_post("/ViewPower/login/userLogin", login)
    app.router.add_get("/ViewPower/isInitialized", initialized)
    app.router.add_get("/ViewPower/workstatus/reqMonitorData", monitor)
    app.router.add_get("/ViewPower/shutdown/getDefaultLocal", shutdown_get)
    app.router.add_post("/ViewPower/shutdown/updateLocalShutdown", shutdown_update)
    app.router.add_post("/ViewPower/control/realTimeCtrl", realtime)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]  # noqa: SLF001
    base = f"http://127.0.0.1:{port}/ViewPower/"

    try:
        async with aiohttp.ClientSession() as session:
            client = ViewPowerClient(session, base, DEFAULT_USERNAME, DEFAULT_PASSWORD)
            await client.async_login()
            local = await client.async_get_shutdown_local()
            assert local["batCapacity"] == 30
            await client.async_update_local_shutdown(
                {
                    "batModeShutdownTime": "6",
                    "modeShutdown": "0",
                    "remoteAddrs": "10.0.0.1,10.0.0.2",
                }
            )
            await client.async_realtime_ctrl("USB2616F549", REALTIME_BUZZER_ON)
            assert state["writes"][0][0] == "shutdown"
            assert state["writes"][0][1] == {
                "batModeShutdownTime": "6",
                "modeShutdown": "0",
                "remoteAddrs": "10.0.0.1,10.0.0.2",
            }
            # Query string carries the same remoteAddrs as the form body.
            assert state["shutdown_query"]["remoteAddrs"] == "10.0.0.1,10.0.0.2"
            assert state["writes"][1][1]["type"] == REALTIME_BUZZER_ON
    finally:
        await runner.cleanup()


@pytest.mark.enable_socket
@pytest.mark.asyncio
async def test_nologin_triggers_reauth_then_succeeds() -> None:
    app = web.Application()
    state = {"force_nologin_once": True, "logins": 0}

    async def login(_: web.Request) -> web.Response:
        state["logins"] += 1
        return web.Response(text="success")

    async def monitor(_: web.Request) -> web.Response:
        if state["force_nologin_once"]:
            state["force_nologin_once"] = False
            return web.Response(text="nologin")
        return web.Response(text=MONITOR, content_type="application/json")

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
            client = ViewPowerClient(session, base, DEFAULT_USERNAME, DEFAULT_PASSWORD)
            await client.async_login()
            assert state["logins"] == 1
            payload = await client.async_get_monitor()
            assert "workInfo" in payload
            assert state["logins"] == 2
    finally:
        await runner.cleanup()


@pytest.mark.enable_socket
@pytest.mark.asyncio
async def test_persistent_nologin_raises_auth() -> None:
    app = web.Application()

    async def login(_: web.Request) -> web.Response:
        return web.Response(text="success")

    async def monitor(_: web.Request) -> web.Response:
        return web.Response(text="nologin")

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
            client = ViewPowerClient(session, base, DEFAULT_USERNAME, DEFAULT_PASSWORD)
            await client.async_login()
            with pytest.raises(ViewPowerAuthError):
                await client.async_get_monitor()
    finally:
        await runner.cleanup()
