"""Constants for the Speedbox integration."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "speedbox"

CONF_HOST_DEFAULT = "speedbox.lan"

UPDATE_INTERVAL = timedelta(seconds=60)
REQUEST_TIMEOUT = 10

CMD_LOGIN_NONCE = "LD"
CMD_AD_RD = "RD"
CMD_AD_WA_INNER_VERSION = "wa_inner_version"
CMD_AD_CR_VERSION = "cr_version"
CMD_LED_STATE = "LED_SWITCHS_ALL"
CMD_MONTHLY_TX_BYTES = "monthly_tx_bytes"
CMD_MONTHLY_RX_BYTES = "monthly_rx_bytes"

POLL_FIELDS = (
    CMD_LED_STATE,
    CMD_MONTHLY_TX_BYTES,
    CMD_MONTHLY_RX_BYTES,
)

GOFORM_LOGIN = "LOGIN"
GOFORM_LED_STATUS_SET = "LED_STATUS_SET"
GOFORM_REBOOT_DEVICE = "REBOOT_DEVICE"
