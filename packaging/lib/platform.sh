#!/usr/bin/env bash
# Shared platform policy; kept separate so CI can test it without touching a host.
wallvision_monitor_validate_platform() {
    local codename="${1:-}"
    local arch="${2:-}"

    case "$codename" in
        bookworm|trixie) ;;
        *) return 1 ;;
    esac

    case "$arch" in
        armhf|arm64) ;;
        *) return 1 ;;
    esac
}
