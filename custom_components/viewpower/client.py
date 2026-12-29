"""ViewPower HTTP client: login, JSON reads, and documented writes."""

from __future__ import annotations

import asyncio
import ipaddress
import json
from collections.abc import Awaitable, Callable, Mapping
from functools import wraps
from typing import Any, Concatenate
from urllib.parse import urlencode, urlparse

import aiohttp

from .const import DEFAULT_PATH, LOGIN_TYPE_LOCAL

LOGIN_PATH = "login/userLogin"
LOGIN_VALUE_PATH = "login/getLoginValue"
LOGOUT_PATH = "login/userLogout"
INITIALIZED_PATH = "isInitialized"
DEVICE_TREE_PATH = "initDeviceTree"
MONITOR_PATH = "workstatus/reqMonitorData"
UPS_INFO_PATH = "queryUpsInfo"
SHUTDOWN_LOCAL_PATH = "shutdown/getDefaultLocal"
SHUTDOWN_REMOTE_PATH = "shutdown/getRemoteShutdown"
SHUTDOWN_DEFAULT_REMOTE_PATH = "shutdown/getDefaultRemote"
SHUTDOWN_UPDATE_LOCAL_PATH = "shutdown/updateLocalShutdown"
REALTIME_CTRL_PATH = "control/realTimeCtrl"


class ViewPowerError(Exception):
    """ViewPower could not be reached or returned an unexpected response."""


class ViewPowerAuthError(ViewPowerError):
    """ViewPower rejected the login or returned nologin."""


class ViewPowerNotInitializedError(ViewPowerError):
    """ViewPower is reachable but not initialized (no UPS / failed init)."""


def normalize_host(host: str) -> str:
    """Strip scheme/path/port from user input; bracket IPv6 for URLs."""
    value = host.strip()
    if not value:
        return value
    if "://" in value:
        parsed = urlparse(value)
        if parsed.hostname:
            value = parsed.hostname
        else:
            value = value.split("://", 1)[1]
    if "/" in value.split("]")[-1]:
        value = value.split("/")[0]
    if value.startswith("["):
        close = value.find("]")
        if close != -1:
            rest = value[close + 1 :]
            if not rest or (rest.startswith(":") and rest[1:].isdigit()):
                value = value[1:close]
    elif value.count(":") == 1:
        host_part, _, port_part = value.rpartition(":")
        if port_part.isdigit():
            value = host_part
    candidate = value.strip().strip("[]")
    try:
        parsed_ip = ipaddress.ip_address(candidate)
    except ValueError:
        return candidate
    if parsed_ip.version == 6:
        return f"[{parsed_ip.compressed}]"
    return str(parsed_ip)


def host_unique_id(host: str) -> str:
    """Config-entry unique_id for a host after normalization."""
    return normalize_host(host).lower()


def base_url(host: str, port: int, path: str = DEFAULT_PATH) -> str:
    """Base URL of the ViewPower web app (trailing slash)."""
    normalized = path if path.startswith("/") else f"/{path}"
    normalized = normalized.rstrip("/")
    return f"http://{normalize_host(host)}:{port}{normalized}/"


def _text_body(path: str, text: str) -> str:
    return text.strip().strip('"')


def _json_body(path: str, text: str) -> Any:
    try:
        return json.loads(text)
    except ValueError as err:
        raise ViewPowerError(f"{path} returned no valid JSON") from err


def _serialized[**P, T](
    method: Callable[Concatenate[ViewPowerClient, P], Awaitable[T]],
) -> Callable[Concatenate[ViewPowerClient, P], Awaitable[T]]:
    """Serialize client calls and map transport errors."""

    @wraps(method)
    async def wrapper(self: ViewPowerClient, *args: P.args, **kwargs: P.kwargs) -> T:
        async with self._lock:
            try:
                return await method(self, *args, **kwargs)
            except (aiohttp.ClientError, TimeoutError) as err:
                raise ViewPowerError(f"ViewPower not reachable: {err}") from err

    return wrapper


class ViewPowerClient:
    """Cookie-session client for ViewPowerHTML."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        base: str,
        username: str,
        password: str,
    ) -> None:
        self._session = session
        self._base = base if base.endswith("/") else f"{base}/"
        self._username = username
        self._password = password
        self._logged_in = False
        self._lock = asyncio.Lock()

    @property
    def username(self) -> str:
        """Configured username."""
        return self._username

    async def _request_text(
        self,
        method: str,
        path: str,
        *,
        data: Mapping[str, str] | str | None = None,
        params: dict[str, str] | None = None,
    ) -> str:
        url = f"{self._base}{path.lstrip('/')}"
        headers = None
        body: Any = data
        if isinstance(data, Mapping):
            body = urlencode(dict(data))
            headers = {"Content-Type": "application/x-www-form-urlencoded"}
        async with self._session.request(
            method, url, data=body, params=params, headers=headers
        ) as resp:
            text = await resp.text()
            if resp.status != 200:
                raise ViewPowerError(f"{path} failed: HTTP {resp.status}")
            return text

    async def _login(self) -> None:
        body = await self._request_text(
            "POST",
            LOGIN_PATH,
            data={
                "username": self._username,
                "password": self._password,
                "loginType": LOGIN_TYPE_LOCAL,
            },
        )
        result = _text_body(LOGIN_PATH, body)
        if result != "success":
            raise ViewPowerAuthError(f"login failed: {result or 'empty response'}")
        self._logged_in = True

    async def _ensure_login(self) -> None:
        if not self._logged_in:
            await self._login()

    async def _check_initialized(self) -> None:
        body = _text_body(
            INITIALIZED_PATH, await self._request_text("GET", INITIALIZED_PATH)
        )
        if "SYSTEM_INITIALIZED" not in body or "FAILED" in body:
            raise ViewPowerNotInitializedError(
                f"ViewPower not initialized: {body or 'empty'}"
            )

    async def _request_authenticated(
        self,
        method: str,
        path: str,
        *,
        data: Mapping[str, str] | str | None = None,
        params: dict[str, str] | None = None,
    ) -> str:
        """Request with login; one reauth attempt on plain nologin body."""
        await self._ensure_login()
        text = await self._request_text(method, path, data=data, params=params)
        if _text_body(path, text) == "nologin":
            self._logged_in = False
            await self._login()
            text = await self._request_text(method, path, data=data, params=params)
        if _text_body(path, text) == "nologin":
            raise ViewPowerAuthError("session rejected: nologin")
        return text

    async def _get_monitor(self) -> dict[str, Any]:
        payload = _json_body(
            MONITOR_PATH, await self._request_authenticated("GET", MONITOR_PATH)
        )
        if not isinstance(payload, dict) or "workInfo" not in payload:
            raise ViewPowerError(f"{MONITOR_PATH} missing workInfo")
        return payload

    async def _get_json(
        self, path: str, *, params: dict[str, str] | None = None
    ) -> dict[str, Any]:
        payload = _json_body(
            path, await self._request_authenticated("GET", path, params=params)
        )
        if not isinstance(payload, dict):
            raise ViewPowerError(f"{path} returned unexpected format")
        return payload

    async def _write_expect_success(
        self,
        path: str,
        data: Mapping[str, str],
        *,
        params: dict[str, str] | None = None,
    ) -> None:
        body = _text_body(
            path,
            await self._request_authenticated("POST", path, data=data, params=params),
        )
        if body != "success":
            raise ViewPowerError(f"{path} failed: {body or 'empty response'}")

    @_serialized
    async def async_login(self) -> None:
        """Log in and keep the session cookie."""
        await self._login()

    @_serialized
    async def async_get_login_value(self) -> str:
        """Return the raw login-status value from ViewPower."""
        return _text_body(
            LOGIN_VALUE_PATH, await self._request_text("GET", LOGIN_VALUE_PATH)
        )

    @_serialized
    async def async_logout(self) -> None:
        """End the ViewPower session."""
        await self._request_text("GET", LOGOUT_PATH)
        self._logged_in = False

    @_serialized
    async def async_check_initialized(self) -> None:
        """Require SYSTEM_INITIALIZED before monitor reads."""
        await self._check_initialized()

    @_serialized
    async def async_get_monitor(self) -> dict[str, Any]:
        """Return the monitor JSON including workInfo."""
        return await self._get_monitor()

    @_serialized
    async def async_get_ups_info(self, port_name: str) -> dict[str, Any]:
        """Return identity/rating JSON for one USB/LAN port."""
        return await self._get_json(UPS_INFO_PATH, params={"portName": port_name})

    @_serialized
    async def async_get_device_tree(self) -> list[Any]:
        """Return the UPS device-tree nodes (CURRENT/LAN/INTERNET)."""
        payload = _json_body(
            DEVICE_TREE_PATH,
            await self._request_authenticated("GET", DEVICE_TREE_PATH),
        )
        if not isinstance(payload, list):
            raise ViewPowerError(f"{DEVICE_TREE_PATH} returned unexpected format")
        return payload

    @_serialized
    async def async_get_shutdown_local(self) -> dict[str, Any]:
        """Return local shutdown defaults JSON."""
        return await self._get_json(SHUTDOWN_LOCAL_PATH)

    @_serialized
    async def async_get_shutdown_remote(self) -> dict[str, Any]:
        """Return remote shutdown settings JSON."""
        return await self._get_json(SHUTDOWN_REMOTE_PATH)

    @_serialized
    async def async_get_shutdown_default_remote(self) -> dict[str, Any]:
        """Return remote shutdown defaults JSON."""
        return await self._get_json(SHUTDOWN_DEFAULT_REMOTE_PATH)

    @_serialized
    async def async_update_local_shutdown(self, fields: Mapping[str, str]) -> None:
        """Write local shutdown settings (UI form POST).

        ``remoteAddrs`` travels in both the query string and the form
        body (as read from getDefaultLocal); derive the query value
        from the body so the two can never conflict.
        """
        await self._write_expect_success(
            SHUTDOWN_UPDATE_LOCAL_PATH,
            fields,
            params={"remoteAddrs": fields.get("remoteAddrs", "")},
        )

    @_serialized
    async def async_realtime_ctrl(
        self, port_name: str, ctrl_type: str, *, minute: str = "0"
    ) -> None:
        """Send a realTimeCtrl command (buzzer, battery test, …)."""
        await self._write_expect_success(
            REALTIME_CTRL_PATH,
            {"portName": port_name, "type": ctrl_type, "minute": minute},
        )

    @_serialized
    async def async_validate(self) -> None:
        """Config-flow check: initialized + login + monitor readable."""
        await self._check_initialized()
        await self._login()
        await self._get_monitor()
