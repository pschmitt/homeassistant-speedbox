"""Async client for the Speedbox 4G/LTE modem-router's goform API.

Reverse-engineered from the device's own service.js: login exchanges an
uppercase-hex SHA256 double-hash for a `zwsd` session cookie, and
state-changing actions (LED toggle, reboot) are authorized with an "AD"
value derived from two MD5 hashes of device-reported nonces.
"""

from __future__ import annotations

import hashlib
import logging
import time
from typing import Any

import aiohttp

from .const import (
    CMD_AD_CR_VERSION,
    CMD_AD_RD,
    CMD_AD_WA_INNER_VERSION,
    CMD_LOGIN_NONCE,
    GOFORM_LED_STATUS_SET,
    GOFORM_LOGIN,
    GOFORM_REBOOT_DEVICE,
    REQUEST_TIMEOUT,
)

_LOGGER = logging.getLogger(__name__)


class SpeedboxError(Exception):
    """Raised when a request to the device fails."""


class SpeedboxAuthError(SpeedboxError):
    """Raised when login is rejected."""


def _sha256_upper(value: str) -> str:
    """Return the device's password hash: uppercase-hex SHA256."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest().upper()


def _md5_lower(value: str) -> str:
    """Return a lowercase-hex MD5 digest, matching the device's own `AD` scheme."""
    return hashlib.md5(value.encode("utf-8")).hexdigest()


class SpeedboxClient:
    """Talk to one Speedbox device over its goform HTTP API."""

    def __init__(
        self, session: aiohttp.ClientSession, host: str, password: str
    ) -> None:
        self._session = session
        self._host = host
        self._password = password

    @property
    def _base_headers(self) -> dict[str, str]:
        origin = f"http://{self._host}"
        return {"Origin": origin, "Referer": f"{origin}/index.html"}

    async def _get_cmd_process(
        self, cmd: str | tuple[str, ...]
    ) -> dict[str, Any]:
        """Call goform_get_cmd_process for one or more fields."""
        if isinstance(cmd, tuple):
            cmd_param = ",".join(cmd)
            multi_data = "1"
        else:
            cmd_param = cmd
            multi_data = "0"

        params = {
            "isTest": "false",
            "_": str(int(time.time() * 1000)),
            "cmd": cmd_param,
            "multi_data": multi_data,
        }
        url = f"http://{self._host}/goform/goform_get_cmd_process"
        try:
            async with self._session.get(
                url,
                params=params,
                headers=self._base_headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                response.raise_for_status()
                return await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SpeedboxError(f"GET {cmd_param} failed: {err}") from err

    async def _set_cmd_process(self, data: str) -> dict[str, Any]:
        """Call goform_set_cmd_process with a pre-encoded form body."""
        url = f"http://{self._host}/goform/goform_set_cmd_process"
        headers = {
            **self._base_headers,
            "Content-Type": "application/x-www-form-urlencoded",
        }
        try:
            async with self._session.post(
                url,
                data=data,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
            ) as response:
                response.raise_for_status()
                return await response.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise SpeedboxError(f"POST {data.split('&', 1)[0]} failed: {err}") from err

    async def _get_ad_value(self) -> str:
        """Compute the action-authorization token required for state changes."""
        result = await self._get_cmd_process(
            (CMD_AD_RD, CMD_AD_WA_INNER_VERSION, CMD_AD_CR_VERSION)
        )
        rd = str(result.get(CMD_AD_RD, ""))
        wa_inner_version = str(result.get(CMD_AD_WA_INNER_VERSION, ""))
        cr_version = str(result.get(CMD_AD_CR_VERSION, ""))
        rd_hash = _md5_lower(f"{wa_inner_version}{cr_version}")
        return _md5_lower(f"{rd_hash}{rd}")

    async def login(self) -> None:
        """Authenticate and let the session cookie jar keep the resulting cookie.

        The device only tracks one active session; every poll cycle logs in
        fresh rather than trying to detect/reuse an existing session, mirroring
        the original CLI script (which never persisted a session between
        invocations either).
        """
        nonce_result = await self._get_cmd_process(CMD_LOGIN_NONCE)
        ld = str(nonce_result.get(CMD_LOGIN_NONCE, ""))
        if not ld:
            raise SpeedboxAuthError("Device did not return a login nonce (LD)")

        password_hash = _sha256_upper(self._password)
        login_password = _sha256_upper(f"{password_hash}{ld}")

        result = await self._set_cmd_process(
            f"isTest=false&goformId={GOFORM_LOGIN}&password={login_password}"
        )
        if str(result.get("result")) != "0":
            raise SpeedboxAuthError(f"Login rejected: {result}")

    async def get_data(self, fields: tuple[str, ...]) -> dict[str, Any]:
        """Log in, then fetch the given goform fields in one request."""
        await self.login()
        return await self._get_cmd_process(fields)

    async def set_led(self, on: bool) -> None:
        """Turn the device's status LEDs on or off."""
        await self.login()
        ad = await self._get_ad_value()
        state = "1" if on else "0"
        await self._set_cmd_process(
            "isTest=false&goformId="
            f"{GOFORM_LED_STATUS_SET}&LED_SWITCHS_ALL={state}&AD={ad}"
        )

    async def reboot(self) -> None:
        """Reboot the device."""
        await self.login()
        ad = await self._get_ad_value()
        await self._set_cmd_process(
            f"isTest=false&goformId={GOFORM_REBOOT_DEVICE}&AD={ad}"
        )
