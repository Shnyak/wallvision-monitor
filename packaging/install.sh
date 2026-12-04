#!/usr/bin/env bash
set -Eeuo pipefail

APP_NAME="wallvision-monitor"
APP_DIR="/opt/wallvision-monitor"
SERVICE_NAME="wallvision-monitor.service"
SERVICE_TEMPLATE="packaging/systemd/wallvision-monitor.service.in"
WIFI_HELPER="/usr/local/sbin/regmon02-wifi-connect"

log() { printf '[%s] %s\n' "$APP_NAME" "$*"; }
die() { printf '[%s] ERROR: %s\n' "$APP_NAME" "$*" >&2; exit 1; }

[[ "${EUID}" -eq 0 ]] || die "Запусти установщик через sudo: sudo ./packaging/install.sh"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_DIR="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

for file in main.py boot_log.py modules/system_stats.py "$SERVICE_TEMPLATE"; do
    [[ -f "$SOURCE_DIR/$file" ]] || die "Не найден файл проекта: $file"
done

[[ -r /etc/os-release ]] || die "Не удалось определить ОС."
# shellcheck disable=SC1091
. /etc/os-release
[[ "${VERSION_CODENAME:-}" == "bookworm" ]] || die "Поддерживается Raspberry Pi OS / Debian Bookworm; обнаружено: ${VERSION_CODENAME:-unknown}."
ARCH="$(dpkg --print-architecture)"
case "$ARCH" in
    armhf|arm64) ;;
    *) die "Поддерживаются только armhf и arm64; обнаружено: $ARCH." ;;
esac

APP_USER="${WALLVISION_MONITOR_USER:-${SUDO_USER:-shnyak}}"
[[ "$APP_USER" =~ ^[a-z_][a-z0-9_-]*\$?$ ]] || die "Некорректное имя пользователя: $APP_USER"
id "$APP_USER" >/dev/null 2>&1 || die "Пользователь '$APP_USER' не существует. Создай обычного пользователя или задай WALLVISION_MONITOR_USER."
[[ "$APP_USER" != "root" ]] || die "Служба не должна работать от root. Укажи обычного пользователя через WALLVISION_MONITOR_USER."
APP_GROUP="$(id -gn "$APP_USER")"

command -v apt-get >/dev/null 2>&1 || die "Не найден apt-get."
command -v systemctl >/dev/null 2>&1 || die "Не найден systemctl."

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
install -d -m 0755 "$APP_DIR/modules"
install -m 0644 "$SOURCE_DIR/main.py" "$APP_DIR/main.py"
install -m 0644 "$SOURCE_DIR/boot_log.py" "$APP_DIR/boot_log.py"
install -m 0644 "$SOURCE_DIR/boot_screen.py" "$APP_DIR/boot_screen.py"
install -m 0644 "$SOURCE_DIR/modules/system_stats.py" "$APP_DIR/modules/system_stats.py"
chown -R "$APP_USER:$APP_GROUP" "$APP_DIR"

log "Настраиваю systemd-службу от имени '$APP_USER'."
TMP_UNIT="$(mktemp)"
trap 'rm -f "$TMP_UNIT"' EXIT
sed \
    -e "s|@APP_USER@|$APP_USER|g" \
    -e "s|@APP_GROUP@|$APP_GROUP|g" \
    -e "s|@APP_DIR@|$APP_DIR|g" \
    "$SOURCE_DIR/$SERVICE_TEMPLATE" > "$TMP_UNIT"
install -m 0644 "$TMP_UNIT" "/etc/systemd/system/$SERVICE_NAME"
systemctl daemon-reload
systemctl enable "$SERVICE_NAME"
systemctl restart "$SERVICE_NAME"

log "Установка завершена."
log "Пользователь '$APP_USER' добавлен в группы video и input; для новых групп может потребоваться перелогин."
if [[ ! -e /dev/fb1 ]]; then
    log "ПРЕДУПРЕЖДЕНИЕ: /dev/fb1 не найден. Проверь драйвер и overlay дисплея; установщик не меняет config.txt."
fi
if [[ ! -e /dev/input/event0 ]]; then
    log "ПРЕДУПРЕЖДЕНИЕ: /dev/input/event0 не найден. Проверь подключение и идентификацию тачскрина."
fi
if [[ ! -x "$WIFI_HELPER" ]]; then
    log "ПРЕДУПРЕЖДЕНИЕ: Wi-Fi helper $WIFI_HELPER отсутствует. Экран Wi-Fi будет недоступен до установки проверенного helper."
elif ! sudo -l -U "$APP_USER" 2>/dev/null | grep -Fq "$WIFI_HELPER"; then
    log "ПРЕДУПРЕЖДЕНИЕ: не подтверждено отдельное sudo-разрешение для Wi-Fi helper пользователя $APP_USER. Установщик не меняет sudoers."
fi

log "Статус службы: $(systemctl is-active "$SERVICE_NAME" || true)"
log "Журнал: journalctl -u $SERVICE_NAME -f"
