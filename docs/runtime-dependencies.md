# Runtime dependencies and service baseline

This document records the packages and service configuration observed on the
RegMon02 device. It is a migration baseline, not an installer specification.

## Confirmed Python modules

| Module | Debian package | Observed version |
| --- | --- | --- |
| NumPy | `python3-numpy` | 1.24.2 |
| Pillow | `python3-pil` | 9.4.0 |
| PyGObject / `gi` | `python3-gi` | 3.42.2 |

## Confirmed system packages and commands

- `network-manager` — `nmcli` and NetworkManager integration
- `sudo` — the UI invokes the Wi-Fi helper through sudo
- `iw` — provides `iwgetid`, used to display the current SSID
- `iproute2` — provides `ip`, used for interface addresses and routing
- DejaVu Sans fonts — used by boot and UI screens

Only the first three package versions above were explicitly captured in the
device inventory. The remaining package names are runtime requirements inferred
from commands in the imported sources and should be verified before packaging.

## Wi-Fi helper contract

The UI calls:

```text
sudo /usr/local/sbin/regmon02-wifi-connect
```

It sends three newline-separated values on stdin: selected SSID, security type,
and password. It expects exit status 0 and exactly `OK` on stdout for success.
The helper source has not yet been imported or reviewed, so it must not be
replaced by an unverified implementation.

The device currently has a dedicated sudoers allowance for this helper. The
observed account also has broader passwordless sudo privileges; the installer
must not silently modify sudoers or claim that the helper allowance is the
only privilege available.

## Service

The observed unit is preserved in
`packaging/systemd/regmon02.service`. It is intentionally device-specific:
it uses account `shnyak`, the existing working directory
`/home/shnyak/regmon02`, framebuffer `/dev/fb1`, and touchscreen
`/dev/input/event0`.

Before turning this baseline into a package unit, make the installation path
and service account configurable and verify device-node stability. Do not
install or enable this unit on the live device as part of source migration.
