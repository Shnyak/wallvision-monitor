import os
import time
import shutil

_previous_cpu = None

def get_stats():
    global _previous_cpu

    with open("/sys/class/thermal/thermal_zone0/temp") as f:
        cpu_temp = int(f.read().strip()) / 1000

    with open("/proc/stat") as f:
        values = list(map(int, f.readline().split()[1:]))

    idle = values[3] + values[4]
    total = sum(values)

    cpu_load = 0
    if _previous_cpu:
        old_total, old_idle = _previous_cpu
        delta_total = total - old_total
        delta_idle = idle - old_idle
        if delta_total > 0:
            cpu_load = 100 * (delta_total - delta_idle) / delta_total

    _previous_cpu = (total, idle)

    mem = {}
    with open("/proc/meminfo") as f:
        for line in f:
            key, value = line.split(":", 1)
            if key in ("MemTotal", "MemAvailable"):
                mem[key] = int(value.strip().split()[0])

    ram_total = mem["MemTotal"] / 1024
    ram_used = ram_total - mem["MemAvailable"] / 1024

    disk = shutil.disk_usage("/")
    disk_used = (disk.total - disk.free) / 1024**3
    disk_total = disk.total / 1024**3

    with open("/proc/loadavg") as f:
        load = f.read().split()[:3]

    with open("/proc/uptime") as f:
        uptime = int(float(f.read().split()[0]))

    days, rem = divmod(uptime, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    uptime_text = f"{days}д {hours}ч {minutes}м" if days else f"{hours}ч {minutes}м"

    return {
        "cpu_temp": cpu_temp,
        "cpu_load": cpu_load,
        "ram_used": ram_used,
        "ram_total": ram_total,
        "disk_used": disk_used,
        "disk_total": disk_total,
        "load": load,
        "uptime": uptime_text,
    }


def get_network_info():
    import subprocess

    def command(args):
        try:
            return subprocess.check_output(
                args, text=True, timeout=3
            ).strip()
        except Exception:
            return ""

    ssid = command(["iwgetid", "-r"]) or "Нет подключения"

    def address(device):
        result = command([
            "nmcli", "-g", "IP4.ADDRESS",
            "device", "show", device
        ])
        return result.splitlines()[0].split("/")[0] if result else "Нет подключения"

    wifi_ip = address("wlan0")
    lan_ip = address("eth0")
    # Determine the active interface from the kernel's default route.
    # This avoids probing a hard-coded public IP (which can fail on isolated
    # networks even when a local interface is correctly configured).
    routes = command(["ip", "route", "show", "default"])
    active = ""
    for route in routes.splitlines():
        fields = route.split()
        if "dev" not in fields:
            continue
        dev_index = fields.index("dev") + 1
        if dev_index < len(fields) and fields[dev_index] in ("wlan0", "eth0"):
            active = fields[dev_index]
            break

    return {
        "ssid": ssid,
        "wifi_ip": wifi_ip,
        "lan_ip": lan_ip,
        "active_network": "WiFi" if active == "wlan0" else (
            "LAN" if active == "eth0" else "Нет подключения"
        ),
        "current_ip": wifi_ip if active == "wlan0" else (
            lan_ip if active == "eth0" else "Нет подключения"
        ),
    }


def get_wifi_networks():
    import subprocess

    try:
        subprocess.run(
            ["nmcli", "device", "wifi", "rescan", "ifname", "wlan0"],
            capture_output=True, text=True, timeout=10, check=True
        )
        result = subprocess.check_output(
            [
                "nmcli", "-t", "-f",
                "IN-USE,SSID,SIGNAL,SECURITY",
                "device", "wifi", "list", "ifname", "wlan0"
            ],
            text=True, timeout=10
        )
    except Exception as e:
        return {"error": str(e), "networks": []}

    networks = {}

    for line in result.splitlines():
        parts = line.split(":")
        if len(parts) < 4:
            continue

        in_use, ssid, signal, security = parts[:4]
        if not ssid or ssid == "--":
            continue

        try:
            signal = int(signal)
        except ValueError:
            signal = 0

        item = {
            "ssid": ssid,
            "signal": signal,
            "security": security or "Открытая",
            "connected": in_use == "*",
        }

        if ssid not in networks or signal > networks[ssid]["signal"]:
            networks[ssid] = item
        elif item["connected"]:
            networks[ssid]["connected"] = True

    return {
        "error": "",
        "networks": sorted(
            networks.values(),
            key=lambda item: (not item["connected"], -item["signal"])
        ),
    }
