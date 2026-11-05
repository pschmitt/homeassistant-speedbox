# Local protocol

Speedbox-style routers expose `goform_get_cmd_process` and
`goform_set_cmd_process`. The client obtains a login nonce (`LD`), submits a
SHA-256 double-hash of the password and nonce, and retains the `zwsd` session
cookie returned in `Set-Cookie`. The shared Home Assistant HTTP session
discards cookies, so the client sends this cookie explicitly on later polls.
State-changing LED and reboot commands require an `AD` token derived from
`RD`, `wa_inner_version` and `cr_version`.

The router's single-admin-session restriction means the integration reuses a
session until the device drops it. Tests use a local fake device that exercises
hashing, cookies, session expiry and command authorization over HTTP. The
password hashing is checked against vectors from the device JavaScript.
