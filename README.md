# WallVision Monitor

Raspberry Pi companion display and touch UI for the WallVision ecosystem.

This repository contains the monitor-side application and the platform integration needed to bring up its SPI display, touchscreen, boot screen, and local UI. It is separate from:

- [wallvision](https://github.com/Shnyak/wallvision) — camera wall / video rendering.
- [wallvision-home-assistant-integration](https://github.com/Shnyak/wallvision-home-assistant-integration) — Home Assistant integration.
- [wallvision-camera](https://github.com/Shnyak/wallvision-camera) — camera-network configuration.

## Supported target

- Raspberry Pi OS Bookworm (Debian 12).
- Raspberry Pi architecture: `armhf` or `arm64`.
- ILI9486 SPI display, 480×320, exposed as `/dev/fb1`.
- ADS7846-compatible touchscreen, currently expected as `/dev/input/event0`.
- Display framebuffer driver `fb_ili9486`; observed on SPI0.0.
- HDMI/KMS remains the primary display.

## Install from a checkout

Clone the repository, then run:

```bash
git clone https://github.com/Shnyak/wallvision-monitor.git
cd wallvision-monitor
sudo bash ./packaging/install.sh
```

By default, the installer configures the service to run as the invoking sudo user; when invoked from a root shell it falls back to the existing `shnyak` account. Override this with:

```bash
sudo WALLVISION_MONITOR_USER=your_user bash ./packaging/install.sh
```

The selected user must already exist. The installer installs the Debian Python/system dependencies, copies the runtime into `/opt/wallvision-monitor`, adds the user to the `video` and `input` groups, installs the systemd unit, enables it, and starts it.

Useful commands:

```bash
systemctl status wallvision-monitor
journalctl -u wallvision-monitor -f
sudo systemctl restart wallvision-monitor
```

To skip `apt-get update` when package indexes are already current:

```bash
sudo WALLVISION_MONITOR_SKIP_APT_UPDATE=1 bash ./packaging/install.sh
```

## Important installation boundaries

The installer deliberately does **not**:

- edit `/boot/firmware/config.txt`, enable SPI, or install display/touch kernel overlays;
- change touchscreen calibration or assume that `event0` is a permanent device identifier;
- install or replace `/usr/local/sbin/regmon02-wifi-connect`;
- add or broaden sudoers permissions;
- change the existing WallVision camera-wall installation.

The Wi-Fi screen calls the legacy helper `/usr/local/sbin/regmon02-wifi-connect`. Its source has not yet been imported and reviewed. If it is absent, or its existing sudo permission is missing for the selected service user, Wi-Fi configuration from the UI will not work. The installer reports this and leaves sudoers untouched.

The current service expects `/dev/fb1` and `/dev/input/event0`. Display overlay setup and stable touchscreen identification must be verified for the target device before first boot. Missing devices are reported in the service logs; the installer does not guess boot configuration.

## Development validation

```bash
python3 -m compileall -q .
bash -n packaging/install.sh
```

See [hardware notes](docs/hardware.md), [runtime dependencies](docs/runtime-dependencies.md), and [migration status](docs/migration-status.md).
