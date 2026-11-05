# Speedbox setup

Enter the router's admin-interface hostname (for example
`router.example.com`) and its web-interface password when adding the
integration. Credentials are checked before creating an entry. If the router
is offline, choose **Save anyway (device is offline)** to create an entry and
retry until it returns; an incorrect password triggers reauthentication then.
Use **Reconfigure** to change the host or password later.

The update interval defaults to 60 seconds, with a range of 15–3600 seconds.
The router allows only one admin session: signing into its web interface can
log out the integration, and the next integration poll can log out the browser
session. Increase the update interval if this disrupts manual administration.

Each router has a device with monthly data usage, Internet and admin-interface
status, signal strength and network type, an LED light and a reboot button.
Provider, client count and live throughput sensors are disabled by default.
Battery and charging entities appear only when the router reports a battery.
The admin-interface status sensor remains available during an outage.
Diagnostics redact the host and password.
