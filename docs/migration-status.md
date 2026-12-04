# Initial source migration

## Destination

This repository is the home for the RegMon02 monitor application and its display/touchscreen integration. It does not replace the separate camera-network repository or the WallVision video-wall application.

## Confirmed source on the device

The latest confirmed running installation is:

- `/home/shnyak/regmon02/main.py` — monitor UI.
- `/home/shnyak/regmon02/boot_log.py` — boot information screen.
- `/etc/systemd/system/regmon02.service` — startup unit.

The service is enabled and active. Its startup sequence waits for `/dev/fb1` and `/dev/input/event0`, runs `boot_log.py`, then starts `main.py`. The UI log confirms that touch input initializes successfully.

## Required first import

Before creating an installable release, import and review:

- the complete `main.py` and `boot_log.py`;
- the exact `regmon02.service` unit;
- display/touch overlay lines and related settings from `/boot/firmware/config.txt`;
- any local assets, fonts, configuration files, and Python dependency list used by the application.

Do not commit passwords, Wi-Fi credentials, API tokens, private camera URLs, or other device-specific secrets.

## Important limitation

The GitHub repository connection can write repository content, but it has no SSH or filesystem access to the Raspberry Pi. The full current application source was not present in the accessible GitHub repositories or the available project files when this migration began. Therefore this initial commit documents the verified target and migration boundary; it does not claim that the application has already been migrated.
