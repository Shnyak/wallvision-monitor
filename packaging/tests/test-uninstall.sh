#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)"

if sudo bash "$ROOT/packaging/uninstall.sh" >/dev/null 2>&1; then
    printf 'Uninstaller unexpectedly accepted missing confirmation.\n' >&2
    exit 1
fi
if sudo bash "$ROOT/packaging/uninstall.sh" --yes extra >/dev/null 2>&1; then
    printf 'Uninstaller unexpectedly accepted extra arguments.\n' >&2
    exit 1
fi
printf 'Uninstaller confirmation guard tests passed.\n'
