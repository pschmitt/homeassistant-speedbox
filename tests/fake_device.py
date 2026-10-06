"""A fake Speedbox that speaks the real goform protocol over HTTP.

Implements the parts of the firmware the integration touches: the login nonce
and double-hash login, a quoted ``zwsd`` session cookie, auth-gated fields,
the ``AD`` action token and the LED/reboot commands. Only one session is valid
at a time, exactly like the real device.
"""

from __future__ import annotations

from typing import Any

from aiohttp import web

from custom_components.speedbox.client import action_token, login_secret

PASSWORD = "s3cret-pässwörd"
LOGIN_NONCE = "0A1B2C3D"
AD_NONCE = "rd-nonce-1"
WA_INNER_VERSION = "WA_1.2.3"
CR_VERSION = "CR_4.5.6"
SESSION = "c600aea1897fcb081c97668b8c067f49"

# Served to everybody.
PUBLIC_STATE: dict[str, str] = {
    "monthly_tx_bytes": "1073741824",
    "monthly_rx_bytes": "2147483648",
    "signalbar": "4",
    "network_type": "LTE",
    "network_provider": "Test Telecom",
    "ppp_status": "ppp_connected",
    "battery_exist": "1",
    "battery_vol_percent": "87",
    "battery_charging": "0",
    "wifi_access_sta_num": "3",
    "realtime_rx_thrpt": "125000",
    "realtime_tx_thrpt": "25000",
    "wa_inner_version": WA_INNER_VERSION,
    "cr_version": CR_VERSION,
}


class FakeSpeedbox:
    """Stateful fake device; ``url_host`` is what the client should connect to."""

    def __init__(self) -> None:
        self.host = ""
        self.password = PASSWORD
        self.state: dict[str, str] = dict(PUBLIC_STATE)
        self.led = "1"
        self.session: str | None = None
        self.logins = 0
        self.rebooted = 0
        self.fail_commands = False
        self.garbage = False
        self.get_requests: list[dict[str, str]] = []
        self.app = web.Application()
        self.app.router.add_get("/goform/goform_get_cmd_process", self._get)
        self.app.router.add_post("/goform/goform_set_cmd_process", self._set)

    def drop_session(self) -> None:
        """Simulate someone else logging in to the web UI."""
        self.session = None

    def _authed(self, request: web.Request) -> bool:
        cookie = request.headers.get("Cookie", "")
        return self.session is not None and cookie == f'zwsd="{self.session}"'

    async def _get(self, request: web.Request) -> web.Response:
        if self.garbage:
            return web.Response(text="<html>not json</html>")
        query = dict(request.query)
        self.get_requests.append(query)
        payload: dict[str, Any] = {}
        for field in query["cmd"].split(","):
            if field == "LD":
                payload[field] = LOGIN_NONCE
            elif field == "RD":
                payload[field] = AD_NONCE
            elif field == "LED_SWITCHS_ALL":
                payload[field] = self.led if self._authed(request) else ""
            else:
                payload[field] = self.state.get(field, "")
        return web.json_response(payload)

    async def _set(self, request: web.Request) -> web.Response:
        form = await request.post()
        goform = form.get("goformId")
        if goform == "LOGIN":
            expected = login_secret(self.password, LOGIN_NONCE)
            if form.get("password") != expected:
                return web.json_response({"result": "1"})
            self.logins += 1
            self.session = f"{SESSION}{self.logins}"
            response = web.json_response({"result": "0"})
            response.headers["Set-Cookie"] = f'zwsd="{self.session}"; path=/'
            return response

        ad = action_token(AD_NONCE, WA_INNER_VERSION, CR_VERSION)
        if self.fail_commands or not self._authed(request) or form.get("AD") != ad:
            return web.json_response({"result": "failure"})
        if goform == "LED_STATUS_SET":
            self.led = str(form["LED_SWITCHS_ALL"])
        elif goform == "REBOOT_DEVICE":
            self.rebooted += 1
        else:
            return web.json_response({"result": "failure"})
        return web.json_response({"result": "success"})
