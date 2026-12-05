#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="wallvision-monitor"
APP_DIR="/opt/wallvision-monitor"
SERVICE_NAME="wallvision-monitor.service"
SERVICE_TEMPLATE="packaging/systemd/wallvision-monitor.service.in"
WIFI_HELPER="/usr/local/sbin/regmon02-wifi-connect"
BACKUP_ROOT="/var/backups/wallvision-monitor"
CHANGES_STARTED=0
TMP_UNIT=""

log() { printf '[%s] %s\n' "$APP_NAME" "$*"; }
die() { printf '[%s] ERROR: %s\n' "$APP_NAME" "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Запусти установщик через sudo: sudo ./packaging/install.sh"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

for file in main.py boot_log.py boot_screen.py modules/system_stats.py "$SERVICE_TEMPLATE" packaging/lib/platform.sh; do
    [[ -f "$SOURCE_DIR/$file" ]] || die "Не найден файл проекта: $file"
done

[[ -r /etc/os-release ]] || die "Не удалось определить ОС."
# shellcheck disable=SC1091
. /etc/os-release
# shellcheck disable=SC1091
. "$SOURCE_DIR/packaging/lib/platform.sh"
BACKUP_ID="$(wallvision_monitor_backup_id)"
BACKUP_DIR="$BACKUP_ROOT/$BACKUP_ID"
ARCH="$(dpkg --print-architecture)"
wallvision_monitor_validate_platform "${VERSION_CODENAME:-unknown}" "$ARCH" || die "Поддерживаются Raspberry Pi OS / Debian Bookworm или Trixie на armhf/arm64; обнаружено: ${VERSION_CODENAME:-unknown}/$ARCH."

APP_USER="${WALLVISION_MONITOR_USER:-${SUDO_USER:-shnyak}}"
[[ "$APP_USER" =~ ^[a-z_][a-z0-9_-]*\$?$ ]] || die "Некорректное имя пользователя: $APP_USER"
id "$APP_USER" >/dev/null 2>&1 || die "Пользователь '$APP_USER' не существует. Создай обычного пользователя или задай WALLVISION_MONITOR_USER."
[[ "$APP_USER" != "root" ]] || die "Служба не должна работать от root. Укажи обычного пользователя через WALLVISION_MONITOR_USER."
APP_GROUP="$(id -gn "$APP_USER")"

command -v apt-get >/dev/null 2>&1 || die "Не найден apt-get."
command -v systemctl >/dev/null 2>&1 || die "Не найден systemctl."

# Keep a root-only snapshot of the previous app and unit. The rollback script
# restores only files owned by this installer; it never touches user data,
# camera configuration or the legacy Wi-Fi helper.
install -d -m 0700 "$BACKUP_DIR"
if [[ -d "$APP_DIR" ]]; then
    touch "$BACKUP_DIR/had_app"
    cp -a "$APP_DIR" "$BACKUP_DIR/app"
fi
if [[ -e "/etc/systemd/system/$SERVICE_NAME" ]]; then
    touch "$BACKUP_DIR/had_service"
    cp -a "/etc/systemd/system/$SERVICE_NAME" "$BACKUP_DIR/service"
fi
systemctl is-enabled "$SERVICE_NAME" > "$BACKUP_DIR/service-enabled" 2>/dev/null || printf 'disabled\n' > "$BACKUP_DIR/service-enabled"
systemctl is-active "$SERVICE_NAME" > "$BACKUP_DIR/service-active" 2>/dev/null || printf 'inactive\n' > "$BACKUP_DIR/service-active"

cleanup() {
    [[ -z "$TMP_UNIT" ]] || rm -f "$TMP_UNIT"
}
on_exit() {
    local status=$?
    trap - EXIT ERR
    if [[ "$status" -ne 0 && "$CHANGES_STARTED" -eq 1 ]]; then
        log "Ошибка установки; восстанавливаю предыдущую версию из $BACKUP_DIR."
        bash "$SOURCE_DIR/packaging/rollback.sh" "$BACKUP_ID" || log "ОШИБКА: автоматический откат не завершился. Запусти packaging/rollback.sh $BACKUP_ID вручную."
    fi
    cleanup
    exit "$status"
}
trap on_exit EXIT

log "Устанавливаю системные и Python-зависимости."
if [[ "${WALLVISION_MONITOR_SKIP_APT_UPDATE:-0}" != "1" ]]; then
    apt-get update
fi
DEBIAN_FRONTEND=noninteractive apt-get install -y \
    python3 \
    python3-numpy \
    python3-pil \
    python3-gi \
    network-manager \
    sudo \
    iw \
    iproute2 \
    fonts-dejavu-core

for group in video input; do
    getent group "$group" >/dev/null 2>&1 || die "В системе отсутствует группа '$group'."
    usermod -aG "$group" "$APP_USER"
done

log "Размещаю приложение в $APP_DIR."
CHANGES_STARTED=1
install -d -m 0755 "$APP_DIR/modules"
install -m 0644 "$SOURCE_DIR/main.py" "$APP_DIR/main.py"
install -m 0644 "$SOURCE_DIR/boot_log.py" "$APP_DIR/boot_log.py"
install -m 0644 "$SOURCE_DIR/boot_screen.py" "$APP_DIR/boot_screen.py"
install -m 0644 "$SOURCE_DIR/modules/system_stats.py" "$APP_DIR/modules/system_stats.py"
chown -R "$APP_USER:$APP_GROUP" "$APP_DIR"

DISPLAY_MODE="${WALLVISION_MONITOR_DISPLAY:-auto}"
case "$DISPLAY_MODE" in
    auto)
        if [[ -e /dev/fb1 ]] && wallvision_monitor_find_touch_device >/dev/null; then
            ENABLE_DISPLAY=1
        else
            ENABLE_DISPLAY=0
        fi
        ;;
    1|yes|true)
        ENABLE_DISPLAY=1
        ;;
    0|no|false)
        ENABLE_DISPLAY=0
        ;;
    *)
        die "WALLVISION_MONITOR_DISPLAY должен быть auto, 1 или 0."
        ;;
esac

if [[ "$ENABLE_DISPLAY" -eq 1 ]]; then
    [[ -e /dev/fb1 ]] || die "Режим дисплея включён, но /dev/fb1 отсутствует."
    wallvision_monitor_find_touch_device >/dev/null || die "Режим дисплея включён, но совместимый touchscreen input device не найден."
    log "Настраиваю дисплейную службу от имени '$APP_USER'."
    TMP_UNIT="$(mktemp)"
    sed \
        -e "s|@APP_USER@|$APP_USER|g" \
        -e "s|@APP_GROUP@|$APP_GROUP|g" \
        -e "s|@APP_DIR@|$APP_DIR|g" \
        "$SOURCE_DIR/$SERVICE_TEMPLATE" > "$TMP_UNIT"
    install -m 0644 "$TMP_UNIT" "/etc/systemd/system/$SERVICE_NAME"
    systemctl daemon-reload
    systemctl enable "$SERVICE_NAME"
    systemctl restart "$SERVICE_NAME"
    log "Дисплейный интерфейс включён."
else
    log "Дисплейный интерфейс пропущен: установка работает в headless-режиме."
    log "Подключить Waveshare позже можно повторным запуском с WALLVISION_MONITOR_DISPLAY=1."
fi

CHANGES_STARTED=0
log "Установка файлов WallVision Monitor завершена."
log "Резервная копия предыдущего состояния: $BACKUP_DIR"
log "Для ручного отката: sudo bash $SOURCE_DIR/packaging/rollback.sh $BACKUP_ID"
log "Пользователь '$APP_USER' добавлен в группы video и input; для новых групп может потребоваться перелогин."
if [[ ! -x "$WIFI_HELPER" ]]; then
    log "ПРЕДУПРЕЖДЕНИЕ: Wi-Fi helper $WIFI_HELPER отсутствует. Установщик не создаёт и не заменяет его."
elif ! sudo -l -U "$APP_USER" 2>/dev/null | grep -Fq "$WIFI_HELPER"; then
    log "ПРЕДУПРЕЖДЕНИЕ: не подтверждено отдельное sudo-разрешение для Wi-Fi helper пользователя $APP_USER. Установщик не меняет sudoers."
fi

if [[ "$ENABLE_DISPLAY" -eq 1 ]]; then
    log "Статус службы: $(systemctl is-active "$SERVICE_NAME" || true)"
    log "Журнал: journalctl -u $SERVICE_NAME -f"
fi
