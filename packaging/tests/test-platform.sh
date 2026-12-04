#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=../lib/platform.sh
source "$ROOT/packaging/lib/platform.sh"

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

printf 'Platform compatibility tests passed.\n'
