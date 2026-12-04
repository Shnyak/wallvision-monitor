# WallVision Monitor

Raspberry Pi companion display and touch UI for the WallVision ecosystem.

This repository contains the monitor-side application and the platform integration needed to bring up its SPI display, touchscreen, boot screen, and local UI. It is separate from:

- [wallvision](https://github.com/Shnyak/wallvision) — camera wall / video rendering.
- [wallvision-home-assistant-integration](https://github.com/Shnyak/wallvision-home-assistant-integration) — Home Assistant integration.
- [wallvision-camera](https://github.com/Shnyak/wallvision-camera) — camera-network configuration.

## Current target

The active target is a Raspberry Pi running Raspberry Pi OS Bookworm. The confirmed runtime hardware is:

- ILI9486 SPI display, 480×320, exposed as `/dev/fb1` (HDMI/KMS remains on the primary display).
- ADS7846-compatible touchscreen, exposed as `/dev/input/event0`.
- Display framebuffer driver `fb_ili9486`; observed on SPI0.0.
- UI source: `main.py`; boot information screen: `boot_log.py`.

The imported application sources are in the `import/regmon02-sources` branch. The current service and dependency baseline is being documented separately; it is not yet a portable installer.

## Planned repository contents

- Monitor UI and touch navigation.
- Display and touchscreen setup for Raspberry Pi OS Bookworm.
- Boot information screen and network status.
- WallVision Monitor systemd service and installation/update scripts.
- Documentation and checks for supported hardware.

## Migration status

The initial source import is complete. Six Python files were copied from the device into the import branch and passed a Python syntax check at import time. A Wi-Fi touch-routing bug was identified and its correction is tracked in [PR #1](https://github.com/Shnyak/wallvision-monitor/pull/1).

The current packaging work records the observed systemd unit and runtime dependencies. The Wi-Fi helper itself has not yet been imported or reviewed, and the installer is not ready. No package has been installed on the live device.

See [Migration status](docs/migration-status.md) for the remaining work.
