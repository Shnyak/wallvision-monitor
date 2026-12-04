# WallVision Monitor

Raspberry Pi companion display and touch UI for the WallVision ecosystem.

This repository contains the monitor-side application and the platform integration needed to bring up its SPI display, touchscreen, boot screen, and local UI. It is separate from:

- [wallvision](https://github.com/Shnyak/wallvision) — camera wall / video rendering.
- [wallvision-home-assistant-integration](https://github.com/Shnyak/wallvision-home-assistant-integration) — Home Assistant integration.
- [wallvision-camera](https://github.com/Shnyak/wallvision-camera) — camera-network configuration.

## Current target

The active device is a Raspberry Pi running Raspberry Pi OS Bookworm. The confirmed runtime hardware is:

- ILI9486 SPI display, 480×320, exposed as `/dev/fb1` (HDMI/KMS remains on the primary display).
- ADS7846-compatible touchscreen, exposed as `/dev/input/event0`.
- Display framebuffer driver `fb_ili9486`; observed on SPI0.0.
- UI runs from `/home/shnyak/regmon02/main.py`; boot information screen is `boot_log.py`.

The existing systemd service waits for the display and input devices, runs the boot information screen, then starts the UI. The currently running UI has the pages `viewpie`, `ha`, `system`, and `home`.

## Planned repository contents

- Monitor UI and touch navigation.
- Display and touchscreen setup for Raspberry Pi OS Bookworm.
- Boot information screen and network status.
- systemd service and installation/update scripts.
- Documentation and checks for supported hardware.

## Migration status

The repository has been created and its project scope documented. The live application source has **not** yet been copied: the latest confirmed source location is the Raspberry Pi at `/home/shnyak/regmon02/`, and this GitHub connection cannot read that device's filesystem. No replacement implementation is being fabricated from partial logs or snippets.

See [Migration status](docs/migration-status.md) for the exact source files needed to complete the first import.
