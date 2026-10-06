"""Constants for the Speedbox integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "speedbox"

DEFAULT_HOST: Final = "speedbox.lan"

CONF_SCAN_INTERVAL: Final = "scan_interval"
DEFAULT_SCAN_INTERVAL: Final = 60
MIN_SCAN_INTERVAL: Final = 15
MAX_SCAN_INTERVAL: Final = 3600

REQUEST_TIMEOUT: Final = 10
SESSION_COOKIE: Final = "zwsd"

MANUFACTURER: Final = "Speedbox"
DEFAULT_TITLE: Final = "Speedbox"

# goform_get_cmd_process fields
FIELD_LOGIN_NONCE: Final = "LD"
FIELD_AD_NONCE: Final = "RD"
FIELD_WA_INNER_VERSION: Final = "wa_inner_version"
FIELD_CR_VERSION: Final = "cr_version"
FIELD_LED_STATE: Final = "LED_SWITCHS_ALL"
FIELD_MONTHLY_TX_BYTES: Final = "monthly_tx_bytes"
FIELD_MONTHLY_RX_BYTES: Final = "monthly_rx_bytes"
FIELD_SIGNAL_BARS: Final = "signalbar"
FIELD_NETWORK_TYPE: Final = "network_type"
FIELD_NETWORK_PROVIDER: Final = "network_provider"
FIELD_PPP_STATUS: Final = "ppp_status"
FIELD_BATTERY_EXISTS: Final = "battery_exist"
FIELD_BATTERY_PERCENT: Final = "battery_vol_percent"
FIELD_BATTERY_CHARGING: Final = "battery_charging"
FIELD_CLIENTS: Final = "wifi_access_sta_num"
FIELD_RX_RATE: Final = "realtime_rx_thrpt"
FIELD_TX_RATE: Final = "realtime_tx_thrpt"

POLL_FIELDS: Final = (
    FIELD_LED_STATE,
    FIELD_MONTHLY_TX_BYTES,
    FIELD_MONTHLY_RX_BYTES,
    FIELD_SIGNAL_BARS,
    FIELD_NETWORK_TYPE,
    FIELD_NETWORK_PROVIDER,
    FIELD_PPP_STATUS,
    FIELD_BATTERY_EXISTS,
    FIELD_BATTERY_PERCENT,
    FIELD_BATTERY_CHARGING,
    FIELD_CLIENTS,
    FIELD_RX_RATE,
    FIELD_TX_RATE,
    FIELD_WA_INNER_VERSION,
)

# goform_set_cmd_process actions
GOFORM_LOGIN: Final = "LOGIN"
GOFORM_LED_STATUS_SET: Final = "LED_STATUS_SET"
GOFORM_REBOOT_DEVICE: Final = "REBOOT_DEVICE"

LOGIN_OK: Final = "0"
PPP_CONNECTED: Final = "ppp_connected"
