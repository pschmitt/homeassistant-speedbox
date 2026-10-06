from datetime import timedelta

from pytest_homeassistant_custom_component.common import async_fire_time_changed


async def test_dbg(hass, device, mock_entry, freezer):
    mock_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_entry.entry_id)
    await hass.async_block_till_done()
    c = mock_entry.runtime_data
    print(
        "DBG interval",
        c.update_interval,
        c._update_interval_seconds,
        "listeners",
        len(c._listeners),
        "unsub",
        c._unsub_refresh,
        "disable",
        mock_entry.pref_disable_polling,
    )
    n = len(device.get_requests)
    freezer.tick(timedelta(seconds=70))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    print("DBG reqs", n, len(device.get_requests), c.last_update_success)
