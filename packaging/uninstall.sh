#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="wallvision-monitor"
APP_DIR="/opt/wallvision-monitor"
SERVICE_NAME="wallvision-monitor.service"
UNIT_PATH="/etc/systemd/system/$SERVICE_NAME"
BACKUP_ROOT="/var/backups/wallvision-monitor"

log() { printf '[%s uninstall] %s\n' "$APP_NAME" "$*"; }
die() { printf '[%s uninstall] ERROR: %s\n' "$APP_NAME" "$*" >&2; exit 1; }

[[ "$EUID" -eq 0 ]] || die "Запусти удаление через sudo."
[[ "$#" -eq 1 && "$1" == "--yes" ]] || die "Для подтверждения укажи единственный аргумент --yes."

if command -v systemctl >/dev/null 2>&1; then
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        systemctl stop "$SERVICE_NAME" || die "Не удалось остановить службу $SERVICE_NAME; файлы не удалены."
    fi
    if systemctl is-enabled --quiet "$SERVICE_NAME"; then
        systemctl disable "$SERVICE_NAME" || die "Не удалось отключить автозапуск $SERVICE_NAME; файлы не удалены."
    fi
fi
rm -rf -- "$APP_DIR"
rm -f -- "$UNIT_PATH"
if command -v systemctl >/dev/null 2>&1; then
    systemctl daemon-reload
    systemctl reset-failed "$SERVICE_NAME" >/dev/null 2>&1 || true
fi

log "Приложение и его systemd-служба удалены."
log "Резервные копии сохранены: $BACKUP_ROOT"
log "Пакеты, пользовательские группы, конфигурация вне $APP_DIR и Wi-Fi helper не изменялись."
