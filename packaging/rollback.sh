#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="wallvision-monitor"
APP_DIR="/opt/wallvision-monitor"
SERVICE_NAME="wallvision-monitor.service"
BACKUP_ROOT="/var/backups/wallvision-monitor"

log() { printf '[%s rollback] %s\n' "$APP_NAME" "$*"; }
die() { printf '[%s rollback] ERROR: %s\n' "$APP_NAME" "$*" >&2; exit 1; }

[[ "$EUID" -eq 0 ]] || die "Запусти откат через sudo."
[[ "$#" -eq 1 ]] || die "Укажи ID резервной копии из сообщения установщика."
BACKUP_ID="$1"
[[ "$BACKUP_ID" =~ ^[0-9]{14}-[0-9]+$ ]] || die "Некорректный ID резервной копии."
BACKUP_DIR="$BACKUP_ROOT/$BACKUP_ID"
[[ -d "$BACKUP_DIR" ]] || die "Резервная копия не найдена: $BACKUP_DIR"

systemctl stop "$SERVICE_NAME" || die "Не удалось остановить службу $SERVICE_NAME; файлы не удалены."
rm -rf -- "$APP_DIR"
if [[ -e "$BACKUP_DIR/had_app" ]]; then
    [[ -d "$BACKUP_DIR/app" ]] || die "В резервной копии отсутствует каталог приложения."
    cp -a "$BACKUP_DIR/app" "$APP_DIR"
fi

rm -f -- "/etc/systemd/system/$SERVICE_NAME"
if [[ -e "$BACKUP_DIR/had_service" ]]; then
    [[ -e "$BACKUP_DIR/service" ]] || die "В резервной копии отсутствует systemd unit."
    cp -a "$BACKUP_DIR/service" "/etc/systemd/system/$SERVICE_NAME"
fi
systemctl daemon-reload

PREVIOUS_ENABLED="$(cat "$BACKUP_DIR/service-enabled" 2>/dev/null || printf disabled)"
PREVIOUS_ACTIVE="$(cat "$BACKUP_DIR/service-active" 2>/dev/null || printf inactive)"
case "$PREVIOUS_ENABLED" in
    enabled|enabled-runtime) systemctl enable "$SERVICE_NAME" >/dev/null 2>&1 || true ;;
    *) systemctl disable "$SERVICE_NAME" >/dev/null 2>&1 || true ;;
esac
if [[ "$PREVIOUS_ACTIVE" == "active" && -e "/etc/systemd/system/$SERVICE_NAME" ]]; then
    systemctl restart "$SERVICE_NAME"
else
    systemctl stop "$SERVICE_NAME" 2>/dev/null || true
fi

log "Предыдущее состояние приложения и службы восстановлено."
log "Пакеты apt и членство пользователя в группах не удалялись."
log "Резервная копия сохранена: $BACKUP_DIR"
