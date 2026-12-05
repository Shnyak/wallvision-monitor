#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=../lib/platform.sh
source "$ROOT/packaging/lib/platform.sh"

backup_id="$(wallvision_monitor_backup_id)"
[[ "$backup_id" =~ ^[0-9]{14}-[0-9]+$ ]] || { printf "Invalid backup ID: %s\n" "$backup_id" >&2; exit 1; }

for os in bookworm trixie; do
    for arch in armhf arm64; do
        wallvision_monitor_validate_platform "$os" "$arch"
    done
done

for pair in "bullseye armhf" "sid arm64" "trixie amd64" "bookworm i386" "unknown unknown"; do
    read -r os arch <<< "$pair"
    if wallvision_monitor_validate_platform "$os" "$arch"; then
        printf 'Unexpectedly accepted %s/%s\n' "$os" "$arch" >&2
        exit 1
    fi
done

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
mkdir -p "$tmp/sys/event3/device" "$tmp/dev"
printf 'ADS7846 Touchscreen\n' > "$tmp/sys/event3/device/name"
: > "$tmp/dev/event3"
WALLVISION_MONITOR_SYSFS_ROOT="$tmp/sys" WALLVISION_MONITOR_DEV_ROOT="$tmp/dev" \
    wallvision_monitor_find_touch_device | grep -Fx "$tmp/dev/event3" >/dev/null
printf 'Platform and touchscreen detection tests passed.\n'
