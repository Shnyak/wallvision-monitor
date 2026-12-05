# WallVision Monitor

Raspberry Pi companion display and touch UI for the WallVision ecosystem.

This repository contains the optional monitor-side touchscreen application and its platform integration. The browser-based WallVision Web Manager and Matter Bridge belong to the WallVision core repository and do not require this display service.

Related projects:
- [wallvision](https://github.com/Shnyak/wallvision) — camera wall, HTTP API, Web Manager and Matter Bridge.
- [wallvision-home-assistant-integration](https://github.com/Shnyak/wallvision-home-assistant-integration) — legacy/native Home Assistant integration.
- [wallvision-camera](https://github.com/Shnyak/wallvision-camera) — camera-network configuration.

## Supported platform matrix

| Raspberry Pi OS | Debian | Architectures |
|---|---:|---|
| Bookworm | 12 | `armhf`, `arm64` |
| Trixie | 13 | `armhf`, `arm64` |

RegMon02's approved target is Raspberry Pi OS Lite Trixie 64-bit (`arm64`). Bookworm remains supported for existing installations. The display is optional: the package can be installed in headless mode, and the Waveshare UI can be enabled later.

## Install from a checkout

```bash
git clone https://github.com/Shnyak/wallvision-monitor.git
cd wallvision-monitor
sudo bash ./packaging/install.sh
```

By default, the installer configures the display service only when `/dev/fb1` and a touchscreen identified by its kernel-reported device name are present. It no longer assumes the touchscreen is `/dev/input/event0`; an explicit stable path can be set in `/etc/default/wallvision-monitor` as `WALLVISION_MONITOR_TOUCH_DEVICE=/dev/input/by-path/...`. Otherwise it installs the monitor files and dependencies in headless mode without enabling the display service.

To explicitly skip the Waveshare display:

```bash
sudo WALLVISION_MONITOR_DISPLAY=0 bash ./packaging/install.sh
```

To explicitly enable the display service (requires the framebuffer and touchscreen devices to be configured first):

```bash
sudo WALLVISION_MONITOR_DISPLAY=1 bash ./packaging/install.sh
```

The service runs as the invoking sudo user; when invoked from a root shell it falls back to the existing `shnyak` account. Override this with `WALLVISION_MONITOR_USER=your_user`. The selected user must already exist.

Useful commands when display mode is enabled:

```bash
systemctl status wallvision-monitor
journalctl -u wallvision-monitor -f
sudo systemctl restart wallvision-monitor
```

To skip `apt-get update` when package indexes are already current, set `WALLVISION_MONITOR_SKIP_APT_UPDATE=1`.

## Important installation boundaries

Before changing the installed application or systemd unit, the installer creates a root-only snapshot under `/var/backups/wallvision-monitor/<id>`. If installation fails after file changes begin, it restores the previous application and service automatically. A successful install prints the backup ID and a manual rollback command:

```bash
sudo bash ./packaging/rollback.sh <backup-id>
```

Rollback restores only the Monitor application directory and its systemd unit. It deliberately leaves apt packages and supplementary group membership in place.\n\nTo remove the application and its service without deleting backups, packages, user groups, Wi-Fi helpers or configuration outside the application directory:\n\n```bash\nsudo bash ./packaging/uninstall.sh --yes\n```

The installer deliberately does **not**:
- edit `/boot/firmware/config.txt`, enable SPI, or install display/touch kernel overlays;
- change touchscreen calibration or assume that Linux assigns the touchscreen to a fixed `eventN` number;
- install or replace `/usr/local/sbin/regmon02-wifi-connect`;
- add or broaden sudoers permissions;
- change the existing WallVision camera-wall installation.

The Wi-Fi screen calls the legacy helper `/usr/local/sbin/regmon02-wifi-connect`. Its source has not yet been imported and reviewed. If it is absent, or its existing sudo permission is missing for the selected service user, Wi-Fi configuration from the UI will not work. The installer reports this and leaves sudoers untouched.

## Development validation

```bash
python3 -m compileall -q .
bash -n packaging/install.sh packaging/rollback.sh packaging/uninstall.sh
bash packaging/tests/test-platform.sh
```

See [hardware notes](docs/hardware.md), [runtime dependencies](docs/runtime-dependencies.md), and [migration status](docs/migration-status.md).
