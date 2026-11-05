# Migrating from speedbox.sh

This integration replaces `speedbox.sh` and the former `command_line`,
`shell_command` and template-light YAML. With a config entry named
**Speedbox**, the sensor, binary sensor and light retain their previous
entity IDs:

| Previous | Integration |
|----------|-------------|
| `sensor.speedbox_lte_data_consumption` | Same ID |
| `binary_sensor.speedbox_admin_interface` | Same ID |
| `light.speedbox_leds` | Same ID |
| `shell_command.speedbox_reboot` | `button.press` on `button.speedbox_reboot` |

Remove the old YAML first and delete orphaned entities with the same names in
**Settings → Devices & services → Entities**. Otherwise Home Assistant may
assign the integration's entities a `_2` suffix.
