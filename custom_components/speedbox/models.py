"""Typed view of the raw goform payload."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .const import (
    FIELD_BATTERY_CHARGING,
    FIELD_BATTERY_EXISTS,
    FIELD_BATTERY_PERCENT,
    FIELD_CLIENTS,
    FIELD_LED_STATE,
    FIELD_MONTHLY_RX_BYTES,
    FIELD_MONTHLY_TX_BYTES,
    FIELD_NETWORK_PROVIDER,
    FIELD_NETWORK_TYPE,
    FIELD_PPP_STATUS,
    FIELD_RX_RATE,
    FIELD_SIGNAL_BARS,
    FIELD_TX_RATE,
    FIELD_WA_INNER_VERSION,
    PPP_CONNECTED,
)


def _text(raw: dict[str, Any], key: str) -> str | None:
    """Return a stripped string field, or None when absent/empty."""
    value = raw.get(key)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _integer(raw: dict[str, Any], key: str) -> int | None:
    """Return an integer field, or None when absent/empty/malformed."""
    text = _text(raw, key)
    if text is None:
        return None
    try:
        return int(float(text))
    except ValueError:
        return None


def _flag(raw: dict[str, Any], key: str) -> bool | None:
    """Return a 0/1 style flag, or None when absent/empty."""
    text = _text(raw, key)
    if text is None:
        return None
    return text != "0"


@dataclass(frozen=True, slots=True)
class SpeedboxData:
    """One poll's worth of device state. Unknown values are None."""

    led_on: bool | None
    data_used_bytes: int | None
    signal_bars: int | None
    network_type: str | None
    network_provider: str | None
    connected: bool | None
    has_battery: bool
    battery_percent: int | None
    battery_charging: bool | None
    clients: int | None
    rx_rate: int | None
    tx_rate: int | None
    firmware: str | None

    @classmethod
    def from_raw(cls, raw: dict[str, Any]) -> SpeedboxData:
        """Build from a goform_get_cmd_process payload."""
        tx_bytes = _integer(raw, FIELD_MONTHLY_TX_BYTES)
        rx_bytes = _integer(raw, FIELD_MONTHLY_RX_BYTES)
        ppp_status = _text(raw, FIELD_PPP_STATUS)
        return cls(
            led_on=_flag(raw, FIELD_LED_STATE),
            data_used_bytes=(
                tx_bytes + rx_bytes
                if tx_bytes is not None and rx_bytes is not None
                else None
            ),
            signal_bars=_integer(raw, FIELD_SIGNAL_BARS),
            network_type=_text(raw, FIELD_NETWORK_TYPE),
            network_provider=_text(raw, FIELD_NETWORK_PROVIDER),
            connected=None if ppp_status is None else ppp_status == PPP_CONNECTED,
            has_battery=_flag(raw, FIELD_BATTERY_EXISTS) is True,
            battery_percent=_integer(raw, FIELD_BATTERY_PERCENT),
            battery_charging=_flag(raw, FIELD_BATTERY_CHARGING),
            clients=_integer(raw, FIELD_CLIENTS),
            rx_rate=_integer(raw, FIELD_RX_RATE),
            tx_rate=_integer(raw, FIELD_TX_RATE),
            firmware=_text(raw, FIELD_WA_INNER_VERSION),
        )
