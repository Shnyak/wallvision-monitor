# Hardware and runtime notes

## Confirmed target

- Raspberry Pi OS Bookworm.
- SPI TFT based on ILI9486.
- Display resolution: 480×320.
- Display framebuffer: `/dev/fb1`.
- Kernel framebuffer driver: `fb_ili9486`.
- Display is registered on SPI0.0; a runtime diagnostic observed 16 MHz.
- Touch controller: ADS7846-compatible.
- Touch input device: `/dev/input/event0` (`ADS7846 Touchscreen`).
- HDMI/KMS primary framebuffer remains `/dev/fb0`.

These are observed runtime facts, not a substitute for the exact `/boot/firmware/config.txt` overlay settings. The overlay and calibration configuration must be imported from the device before publishing an installer.

## Startup ordering

The confirmed service behavior is:

1. Wait until `/dev/fb1` and `/dev/input/event0` exist.
2. Run `boot_log.py` as a successful pre-start step.
3. Start `main.py` from `/home/shnyak/regmon02`.
4. Run as user `shnyak`, with access to the `video` and `input` groups.
5. Restart the UI on failure.

The exact installed unit file should be imported rather than reconstructed before packaging.
