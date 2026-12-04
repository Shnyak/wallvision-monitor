# WallVision Monitor migration status

## Source import

The first application source import is available in branch `import/regmon02-sources`:

- `main.py` — monitor UI and touch navigation.
- `boot_log.py` — boot information screen.
- `boot_screen.py` — boot screen helper.
- `preview_viewpie.py` — preview/diagnostic utility.
- `update_navigation.py` — one-off navigation update utility.
- `modules/system_stats.py` — system statistics.

The import excluded backup copies, caches, logs, and bytecode. The six imported Python files passed a syntax compilation check at import time.

## Current review and packaging work

- [PR #1](https://github.com/Shnyak/wallvision-monitor/pull/1) fixes touch routing so Wi-Fi password keyboard handling is limited to the password page.
- [PR #2](https://github.com/Shnyak/wallvision-monitor/pull/2) records the observed systemd service and runtime dependency baseline.
- The service baseline uses the existing account and paths on the device. It is evidence for migration, not yet a portable installation unit.
- The Wi-Fi helper `/usr/local/sbin/regmon02-wifi-connect` is invoked by the UI but its source has not yet been imported or reviewed. Do not replace it with an invented implementation.

## Remaining before an installable release

1. Complete review of the UI, touch handling, background tasks, and error paths.
2. Import/review the Wi-Fi helper without exposing credentials.
3. Confirm the full display/touch boot configuration and required assets.
4. Define a portable installation layout and service account strategy.
5. Build and test a Debian package without Docker.
6. Test installation and rollback separately before touching the live device.

No installation, service restart, or configuration change has been performed on the live Raspberry Pi as part of this repository migration.
