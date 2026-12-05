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

# Resolve the touchscreen by its kernel-reported name rather than assuming
# that it is always event0. A test root can be injected by CI.
wallvision_monitor_find_touch_device() {
    local sysfs_root="${WALLVISION_MONITOR_SYSFS_ROOT:-/sys/class/input}"
    local dev_root="${WALLVISION_MONITOR_DEV_ROOT:-/dev/input}"
    local name_file name event_name device
    for name_file in "$sysfs_root"/event*/device/name; do
        [[ -r "$name_file" ]] || continue
        name="$(cat "$name_file")"
        case "${name,,}" in
            *touchpad*) continue ;;
            *ads7846*|*touchscreen*|*ft5*|*goodix*|*stmpe*|*ili*)
                event_name="${name_file#"$sysfs_root"/}"
                event_name="${event_name%%/*}"
                device="$dev_root/$event_name"
                if [[ -e "$device" ]]; then
                    printf '%s\n' "$device"
                    return 0
                fi
                ;;
        esac
    done
    return 1
}

# Produce an ID accepted by rollback.sh; PID avoids collisions within one second.
wallvision_monitor_backup_id() {
    printf '%s-%s\n' "$(date +%Y%m%d%H%M%S)" "$$"
}
