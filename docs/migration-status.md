# WallVision Monitor migration status

## Source import

The first application source import is available on `main`:

- `main.py` — monitor UI and touch navigation.
- `boot_log.py` — boot information screen.
- `boot_screen.py` — boot screen helper.
- `preview_viewpie.py` — preview/diagnostic utility.
- `update_navigation.py` — one-off navigation update utility; not installed by the installer.
- `modules/system_stats.py` — system statistics.

## Installer baseline

The installer now targets Raspberry Pi OS Bookworm on `armhf` and `arm64`. It installs the Python/system dependencies, places runtime files in `/opt/wallvision-monitor`, and configures a systemd service for an existing non-root user with `video` and `input` access.

It intentionally does not alter boot overlays, touchscreen calibration, sudoers, or an existing WallVision installation. It expects the SPI framebuffer at `/dev/fb1` and touchscreen at `/dev/input/event0`.

## Remaining before a production-ready release

1. Import and review the existing Wi-Fi helper `/usr/local/sbin/regmon02-wifi-connect`; the UI still calls this legacy path.
2. Confirm exact display/touch overlay settings and stable input-device identification on the target hardware.
3. Run install, reboot, UI, touch, network, and uninstall/rollback tests on a spare Raspberry Pi.
4. Add a versioned package/release after those hardware checks.

No installer has been run on the live Raspberry Pi as part of this repository change.
