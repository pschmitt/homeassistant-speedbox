"""Async client for the Speedbox 4G/LTE modem-router's goform API.

Reverse-engineered from the device's own ``service.js``: login exchanges an
uppercase-hex SHA256 double-hash for a ``zwsd`` session cookie, and
state-changing actions (LED toggle, reboot) are authorized with an ``AD``
value derived from two MD5 hashes of device-reported nonces.

The device only tracks a single active session, so the client keeps one
session alive, serialises all traffic, and only logs in again when the device
has dropped it (for example because someone opened the web UI).
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import time
from typing import Any

import aiohttp

from .const import (
    FIELD_AD_NONCE,
    FIELD_CR_VERSION,
    FIELD_LED_STATE,
    FIELD_LOGIN_NONCE,
    FIELD_WA_INNER_VERSION,
    GOFORM_LED_STATUS_SET,
    GOFORM_LOGIN,
    GOFORM_REBOOT_DEVICE,
    LOGIN_OK,
    POLL_FIELDS,
    REQUEST_TIMEOUT,
    SESSION_COOKIE,
)
from .models import SpeedboxData

_LOGGER = logging.getLogger(__name__)

_COOKIE_RE = re.compile(rf"(?:^|[\s,]){SESSION_COOKIE}=([^;]*)")
_FAILURE_RESULTS = frozenset({"failure", "fail", "error"})


class SpeedboxError(Exception):
    """Base class for all client errors."""


class SpeedboxConnectionError(SpeedboxError):
    """The device could not be reached or returned something unusable."""


class SpeedboxAuthError(SpeedboxError):
    """The device rejected the login."""


class SpeedboxCommandError(SpeedboxError):
    """The device refused a state-changing command."""


def hash_password(value: str) -> str:
    """Return the device's password hash: uppercase-hex SHA256."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest().upper()


def login_secret(password: str, login_nonce: str) -> str:
    """Return the value the device expects in the ``password`` login field."""
    return hash_password(f"{hash_password(password)}{login_nonce}")


def _md5(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()  # noqa: S324 - device protocol


def action_token(rd: str, wa_inner_version: str, cr_version: str) -> str:
    """Return the ``AD`` authorization token for state-changing commands."""
    return _md5(f"{_md5(f'{wa_inner_version}{cr_version}')}{rd}")


class SpeedboxClient:
    """Talk to one Speedbox device over its goform HTTP API."""

    def __init__(
        self, session: aiohttp.ClientSession, host: str, password: str
    ) -> None:
        self._session = session
        self._host = host
        self._password = password
        self._cookie: str | None = None
        self._lock = asyncio.Lock()
        self._led_readable = True

    @property
    def host(self) -> str:
        """Return the configured host."""
        return self._host

    async def async_login(self) -> None:
        """Authenticate (used to validate credentials)."""
        async with self._lock:
            await self._login()

    async def async_get_data(self) -> SpeedboxData:
        """Fetch the current device state, logging in only when needed."""
        async with self._lock:
            if self._cookie is None:
                await self._login()
            raw = await self._get(POLL_FIELDS)
            if self._led_readable and not raw.get(FIELD_LED_STATE):
                # The LED state is only served to authenticated sessions, so
                # a missing value means the device dropped our session.
                _LOGGER.debug("LED state missing, session probably expired")
                await self._login()
                raw = await self._get(POLL_FIELDS)
                self._led_readable = bool(raw.get(FIELD_LED_STATE))
            return SpeedboxData.from_raw(raw)

    async def async_set_led(self, on: bool) -> None:
        """Turn the status LEDs on or off."""
        await self._authorized_set(
            GOFORM_LED_STATUS_SET, {"LED_SWITCHS_ALL": "1" if on else "0"}
        )

    async def async_reboot(self) -> None:
        """Reboot the device."""
        await self._authorized_set(GOFORM_REBOOT_DEVICE, {})

    async def _authorized_set(self, goform_id: str, params: dict[str, str]) -> None:
        async with self._lock:
            for attempt in (1, 2):
                if self._cookie is None:
                    await self._login()
                ad = await self._get_ad()
                result = await self._set(
                    {"isTest": "false", "goformId": goform_id, **params, "AD": ad}
                )
                if str(result.get("result", "")).lower() not in _FAILURE_RESULTS:
                    return
                if attempt == 2:
                    raise SpeedboxCommandError(f"{goform_id} refused: {result}")
                _LOGGER.debug("%s refused, retrying with a fresh session", goform_id)
                self._cookie = None

    async def _login(self) -> None:
        self._cookie = None
        nonce = (await self._get((FIELD_LOGIN_NONCE,))).get(FIELD_LOGIN_NONCE)
        if not nonce:
            raise SpeedboxConnectionError("Device did not return a login nonce")

        result, cookie = await self._request_set(
            {
                "isTest": "false",
                "goformId": GOFORM_LOGIN,
                "password": login_secret(self._password, str(nonce)),
            }
        )
        if str(result.get("result")) != LOGIN_OK:
            raise SpeedboxAuthError(f"Login rejected: {result}")
        if cookie is None:
            raise SpeedboxConnectionError("Device did not issue a session cookie")
        self._cookie = cookie

    async def _get_ad(self) -> str:
        raw = await self._get(
            (FIELD_AD_NONCE, FIELD_WA_INNER_VERSION, FIELD_CR_VERSION)
        )
        return action_token(
            str(raw.get(FIELD_AD_NONCE, "")),
            str(raw.get(FIELD_WA_INNER_VERSION, "")),
            str(raw.get(FIELD_CR_VERSION, "")),
        )

    def _headers(self) -> dict[str, str]:
        origin = f"http://{self._host}"
        headers = {"Origin": origin, "Referer": f"{origin}/index.html"}
        if self._cookie is not None:
            # Sent verbatim: the device quotes its cookie value and the shared
            # Home Assistant session discards cookies, so no jar is involved.
            headers["Cookie"] = f"{SESSION_COOKIE}={self._cookie}"
        return headers

    async def _get(self, fields: tuple[str, ...]) -> dict[str, Any]:
        params = {
            "isTest": "false",
            "_": str(int(time.time() * 1000)),
            "cmd": ",".join(fields),
            "multi_data": "1" if len(fields) > 1 else "0",
        }
        url = f"http://{self._host}/goform/goform_get_cmd_process"
        try:
            async with self._session.get(
                url,
                params=params,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise SpeedboxConnectionError(f"GET {params['cmd']} failed: {err}") from err
        if not isinstance(payload, dict):
            raise SpeedboxConnectionError(f"Unexpected response: {payload!r}")
        return payload

    async def _set(self, form: dict[str, str]) -> dict[str, Any]:
        result, _ = await self._request_set(form)
        return result

    async def _request_set(
        self, form: dict[str, str]
    ) -> tuple[dict[str, Any], str | None]:
        url = f"http://{self._host}/goform/goform_set_cmd_process"
        try:
            async with self._session.post(
                url,
                data=form,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                response.raise_for_status()
                payload = await response.json(content_type=None)
                cookie = _extract_cookie(response.headers.getall("Set-Cookie", []))
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise SpeedboxConnectionError(
                f"POST {form.get('goformId')} failed: {err}"
            ) from err
        if not isinstance(payload, dict):
            raise SpeedboxConnectionError(f"Unexpected response: {payload!r}")
        return payload, cookie


def _extract_cookie(set_cookie_headers: list[str]) -> str | None:
    """Return the raw ``zwsd`` value (quotes included) from Set-Cookie headers."""
    for header in set_cookie_headers:
        if match := _COOKIE_RE.search(header):
            return match.group(1)
    return None
