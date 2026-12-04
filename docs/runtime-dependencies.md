# Runtime dependencies and service baseline

This document records the packages and service configuration observed on the active monitor device. It is a migration baseline, not an installer specification.

## Confirmed Python modules

| Module | Debian package | Observed version |
| --- | --- | --- |
| NumPy | `python3-numpy` | 1.24.2 |
| Pillow | `python3-pil` | 9.4.0 |
| PyGObject / `gi` | `python3-gi` | 3.42.2 |

## Confirmed system packages and commands

- `network-manager` — NetworkManager integration
- `sudo` — the UI invokes the Wi-Fi helper through sudo
- `iw` — provides `iwgetid`, used to display the current SSID
- `iproute2` — provides `ip`, used for interface addresses and routing
- DejaVu Sans fonts — used by boot and UI screens

Only the first three package versions above were explicitly captured in the device inventory. The remaining package names are runtime requirements inferred from the imported sources and should be verified before packaging.

## Wi-Fi helper contract

The UI calls the existing device helper:

```text
sudo /usr/local/sbin/regmon02-wifi-connect
```

It sends three newline-separated values on stdin: selected SSID, security type, and password. It expects exit status 0 and exactly `OK` on stdout for success.

The helper source has not yet been imported or reviewed, so it must not be replaced by an unverified implementation. The observed device has a dedicated sudoers allowance for this helper. The installer must not silently modify sudoers or broaden privileges.

## Service baseline

The observed unit is preserved as `packaging/systemd/wallvision-monitor.service`. It currently references the existing device installation path `/home/shnyak/regmon02`, account `shnyak`, framebuffer `/dev/fb1`, and touchscreen `/dev/input/event0`.

These values are retained to document the working installation. Before creating a portable package, define the final application path and service account, then verify stable device identification rather than assuming that `event0` is permanent.

Do not install or enable this unit on the live device as part of source migration.
