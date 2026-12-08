import locale
import os
import platform
import queue
import re
import socket
import struct
import subprocess
import threading
import time
import tkinter as tk
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from tkinter import messagebox, ttk

import serial
import serial.tools.list_ports


# --- Internacionalización / Internationalization ---
def detect_language() -> str:
    """Devuelve 'es' si el sistema está en español, si no 'en'."""
    candidates: list[str] = []

    # Permite forzar el idioma: WIFI_TRACKER_LANG=es / en
    forced = os.environ.get("WIFI_TRACKER_LANG", "").strip().lower()
    if forced[:2] in ("es", "en"):
        return forced[:2]

    if platform.system().lower() == "windows":
        try:
            import ctypes

            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            candidates.append(locale.windows_locale.get(lang_id, ""))
        except Exception:
            pass

    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        candidates.append(os.environ.get(var, ""))

    try:
        candidates.append(locale.getlocale()[0] or "")
    except Exception:
        pass

    for cand in candidates:
        cand = cand.strip().lower()
        if not cand or cand in ("c", "posix"):
            continue
        return "es" if cand.startswith("es") or cand.startswith("spanish") else "en"
    return "en"


LANG = detect_language()

STRINGS: dict[str, dict[str, str]] = {
    "es": {
        "dev_private_mac": "Sin nombre (MAC privada)",
        "dev_unknown": "Desconocido",
        "prox_very_close": "MUY CERCA (a centímetros / menos de 1 m)",
        "prox_close": "CERCA (1 - 3 m)",
        "prox_same_room": "MISMA HABITACIÓN (3 - 6 m)",
        "prox_far": "LEJOS / OTRA HABITACIÓN (6 - 12 m)",
        "prox_very_far": "MUY LEJOS / SEÑAL DÉBIL (más de 12 m)",
        "sec_conn": "1. Conexión con ESP32",
        "port": "Puerto:",
        "refresh": "Refrescar",
        "connect": "Conectar",
        "disconnect": "Desconectar",
        "disconnected": "Desconectado",
        "connected": "Conectado ({port})",
        "sec_ap": "2. Seleccionar Red WiFi (2.4 GHz)",
        "scan_ap": "Escanear redes WiFi",
        "ap_connect_first": "Conecta el ESP32 para escanear redes.",
        "col_bssid": "BSSID (MAC Router/Repetidor)",
        "col_channel": "Canal",
        "col_signal": "Señal (dBm)",
        "sec_dev": "3. Seleccionar Dispositivo Sospechoso",
        "scan_dev": "Escanear dispositivos (Red Local + ESP32)",
        "dev_select_ap_first": "Selecciona primero una red WiFi arriba.",
        "col_dev_name": "Nombre del Dispositivo",
        "col_ip": "IP Local (para ping)",
        "col_init_signal": "Señal inicial",
        "col_source": "Origen detección",
        "target_mac": "MAC objetivo:",
        "target_ip": "IP objetivo (opcional):",
        "autoping": "Ping automático",
        "start_tracking": "Iniciar Rastreo",
        "stop_tracking": "Detener Rastreo",
        "sec_track": "4. Rastreo de Proximidad en Tiempo Real",
        "waiting": "EN ESPERA",
        "detail_idle": "Objetivo: -- | Distancia aprox: -- | Paquetes/ciclo: -- | Ping: Inactivo",
        "no_port_title": "Sin puerto",
        "no_port_msg": "Selecciona un puerto COM donde esté el ESP32.",
        "conn_error_title": "Error de conexión",
        "conn_error_msg": "No se pudo abrir {port}:\n{error}",
        "ap_ready": "Listo. Pulsa 'Escanear redes WiFi'.",
        "send_error": "Error enviando comando: {error}",
        "ap_scanning": "Escaneando redes 2.4 GHz...",
        "ap_selected": "Red seleccionada: {ssid} (Canal {ch}). Pulsa escanear dispositivos.",
        "no_ap_title": "Red no seleccionada",
        "no_ap_msg": "Selecciona primero una red WiFi en el paso 2.",
        "dev_scanning": "Escaneando subred, resolviendo nombres y capturando tráfico WiFi...",
        "src_lan_esp": "Red Local (IP) + ESP32",
        "src_lan_virtual_esp": "Red Local (MAC virtual) + ESP32",
        "src_esp_only": "Solo ESP32 (Sin IP local)",
        "src_lan_only": "Solo Red Local (IP)",
        "dev_found": "Encontrados {n} dispositivos. Selecciona uno para rastrear.",
        "no_channel_title": "Falta canal",
        "no_channel_msg": "Selecciona la red WiFi en el paso 2 para fijar el canal.",
        "bad_mac_title": "MAC inválida",
        "bad_mac_msg": "Introduce o selecciona una MAC válida (ej. AA:BB:CC:DD:EE:FF).",
        "ping_active": "Activo ({ip})",
        "ping_disabled": "Desactivado (sin IP o desmarcado)",
        "ping_inactive": "Inactivo",
        "listening_to": "ESCUCHANDO A: {target}",
        "detail_start": "Objetivo: {target} | Distancia aprox: -- | Paquetes/ciclo: 0 | Ping: {ping}",
        "stopped": "DETENIDO",
        "error": "Error",
        "esp_error": "Error ESP32",
        "ap_scan_done": "Escaneo finalizado ({n} redes encontradas). Selecciona una.",
        "hidden_ssid": "<Red Oculta>",
        "detail_live": "Objetivo: {target} | Dist: ~{dist:.1f} m | Bruto: {raw:.0f} dBm | Pkts: {pkts} | Ping: {ping}",
        "intensity": "Intensidad: {pct}%",
        "no_packets": "SIN PAQUETES RECIENTES (el dispositivo no transmite o está fuera de alcance)",
    },
    "en": {
        "dev_private_mac": "Unnamed (private MAC)",
        "dev_unknown": "Unknown",
        "prox_very_close": "VERY CLOSE (centimeters / less than 1 m)",
        "prox_close": "CLOSE (1 - 3 m)",
        "prox_same_room": "SAME ROOM (3 - 6 m)",
        "prox_far": "FAR / ANOTHER ROOM (6 - 12 m)",
        "prox_very_far": "VERY FAR / WEAK SIGNAL (more than 12 m)",
        "sec_conn": "1. ESP32 Connection",
        "port": "Port:",
        "refresh": "Refresh",
        "connect": "Connect",
        "disconnect": "Disconnect",
        "disconnected": "Disconnected",
        "connected": "Connected ({port})",
        "sec_ap": "2. Select WiFi Network (2.4 GHz)",
        "scan_ap": "Scan WiFi networks",
        "ap_connect_first": "Connect the ESP32 to scan networks.",
        "col_bssid": "BSSID (Router/Repeater MAC)",
        "col_channel": "Channel",
        "col_signal": "Signal (dBm)",
        "sec_dev": "3. Select Suspicious Device",
        "scan_dev": "Scan devices (Local Network + ESP32)",
        "dev_select_ap_first": "First select a WiFi network above.",
        "col_dev_name": "Device Name",
        "col_ip": "Local IP (for ping)",
        "col_init_signal": "Initial signal",
        "col_source": "Detection source",
        "target_mac": "Target MAC:",
        "target_ip": "Target IP (optional):",
        "autoping": "Auto ping",
        "start_tracking": "Start Tracking",
        "stop_tracking": "Stop Tracking",
        "sec_track": "4. Real-Time Proximity Tracking",
        "waiting": "STANDBY",
        "detail_idle": "Target: -- | Approx. distance: -- | Packets/cycle: -- | Ping: Inactive",
        "no_port_title": "No port",
        "no_port_msg": "Select the COM port where the ESP32 is connected.",
        "conn_error_title": "Connection error",
        "conn_error_msg": "Could not open {port}:\n{error}",
        "ap_ready": "Ready. Press 'Scan WiFi networks'.",
        "send_error": "Error sending command: {error}",
        "ap_scanning": "Scanning 2.4 GHz networks...",
        "ap_selected": "Selected network: {ssid} (Channel {ch}). Press scan devices.",
        "no_ap_title": "No network selected",
        "no_ap_msg": "First select a WiFi network in step 2.",
        "dev_scanning": "Scanning subnet, resolving names and capturing WiFi traffic...",
        "src_lan_esp": "Local Network (IP) + ESP32",
        "src_lan_virtual_esp": "Local Network (virtual MAC) + ESP32",
        "src_esp_only": "ESP32 only (no local IP)",
        "src_lan_only": "Local Network only (IP)",
        "dev_found": "Found {n} devices. Select one to track.",
        "no_channel_title": "Missing channel",
        "no_channel_msg": "Select the WiFi network in step 2 to set the channel.",
        "bad_mac_title": "Invalid MAC",
        "bad_mac_msg": "Enter or select a valid MAC (e.g. AA:BB:CC:DD:EE:FF).",
        "ping_active": "Active ({ip})",
        "ping_disabled": "Disabled (no IP or unchecked)",
        "ping_inactive": "Inactive",
        "listening_to": "LISTENING TO: {target}",
        "detail_start": "Target: {target} | Approx. distance: -- | Packets/cycle: 0 | Ping: {ping}",
        "stopped": "STOPPED",
        "error": "Error",
        "esp_error": "ESP32 Error",
        "ap_scan_done": "Scan finished ({n} networks found). Select one.",
        "hidden_ssid": "<Hidden Network>",
        "detail_live": "Target: {target} | Dist: ~{dist:.1f} m | Raw: {raw:.0f} dBm | Pkts: {pkts} | Ping: {ping}",
        "intensity": "Strength: {pct}%",
        "no_packets": "NO RECENT PACKETS (the device is not transmitting or is out of range)",
    },
}


def tr(key: str, **kwargs) -> str:
    """Devuelve el texto traducido al idioma del sistema."""
    text = STRINGS.get(LANG, STRINGS["en"]).get(key) or STRINGS["en"].get(key, key)
    return text.format(**kwargs) if kwargs else text


def ping_once(ip: str, count: int = 1, timeout_ms: int = 300) -> None:
    system = platform.system().lower()
    timeout_s = max(1, (timeout_ms + 999) // 1000)
    if system == "windows":
        cmd = ["ping", "-n", str(count), "-w", str(timeout_ms), ip]
        flags = subprocess.CREATE_NO_WINDOW
    elif system == "darwin":
        cmd = ["ping", "-c", str(count), "-t", str(timeout_s), ip]
        flags = 0
    else:
        cmd = ["ping", "-c", str(count), "-W", str(timeout_s), ip]
        flags = 0
    try:
        subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            timeout=max(2.0, count * (timeout_ms / 1000.0) + 1.0),
        )
    except Exception:
        pass


def get_local_subnet_prefix() -> str | None:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return ".".join(local_ip.split(".")[:3])
    except Exception:
        return None


def _decode_dns_name(data: bytes, offset: int) -> tuple[str, int]:
    labels: list[str] = []
    jumped = False
    orig_offset = offset
    seen: set[int] = set()

    while offset < len(data):
        if offset in seen:
            break
        seen.add(offset)
        length = data[offset]
        if length == 0:
            offset += 1
            break
        if (length & 0xC0) == 0xC0:
            if offset + 1 >= len(data):
                break
            ptr = ((length & 0x3F) << 8) | data[offset + 1]
            if not jumped:
                orig_offset = offset + 2
                jumped = True
            offset = ptr
        else:
            offset += 1
            labels.append(data[offset : offset + length].decode("utf-8", errors="ignore"))
            offset += length

    return ".".join(labels), (orig_offset if jumped else offset)


def _mdns_reverse_lookup(ip: str, timeout: float = 0.6) -> str:
    """Consulta PTR inversa por mDNS directamente al dispositivo (UDP 5353)."""
    try:
        rev_name = ".".join(reversed(ip.split("."))) + ".in-addr.arpa"
        qname = b"".join(bytes([len(p)]) + p.encode("ascii") for p in rev_name.split(".")) + b"\x00"
        # Header (1 pregunta) + QTYPE PTR (12) + QCLASS IN con bit QU (0x8001)
        packet = b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00" + qname + b"\x00\x0c\x80\x01"

        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.settimeout(timeout)
            sock.sendto(packet, (ip, 5353))
            resp, _ = sock.recvfrom(1024)

        if len(resp) < 12:
            return ""
        qdcount, ancount = struct.unpack("!HH", resp[4:8])
        if ancount == 0:
            return ""

        pos = 12
        for _ in range(qdcount):
            _, pos = _decode_dns_name(resp, pos)
            pos += 4

        for _ in range(ancount):
            _, pos = _decode_dns_name(resp, pos)
            if pos + 10 > len(resp):
                break
            rtype, _rclass, _ttl, rdlength = struct.unpack("!HHIH", resp[pos : pos + 10])
            pos += 10
            if rtype == 12:  # PTR
                name, _ = _decode_dns_name(resp, pos)
                return _clean_hostname(name)
            pos += rdlength
    except Exception:
        pass
    return ""


def _clean_hostname(name: str) -> str:
    cleaned = name.strip().rstrip(".")
    for suffix in (".local", ".lan", ".home", ".localdomain", ".home.arpa"):
        if cleaned.lower().endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
            break
    return cleaned


def resolve_hostname(ip: str) -> str:
    """Intenta obtener el nombre del dispositivo mediante DNS/NetBIOS y mDNS."""
    try:
        host = socket.gethostbyaddr(ip)[0]
        cleaned = _clean_hostname(host)
        if cleaned and cleaned != ip:
            return cleaned
    except Exception:
        pass

    mdns_name = _mdns_reverse_lookup(ip)
    if mdns_name and mdns_name != ip:
        return mdns_name

    return ""


def is_randomized_mac(mac: str) -> bool:
    try:
        return bool(int(mac.split(":")[0], 16) & 0x02)
    except Exception:
        return False


def format_device_label(mac: str, hostname: str) -> str:
    if hostname:
        return hostname
    if is_randomized_mac(mac):
        return tr("dev_private_mac")
    return tr("dev_unknown")


def scan_local_network_arp() -> dict[str, tuple[str, str]]:
    """Escanea la subred /24, lee ARP y resuelve nombres. Devuelve {MAC: (IP, nombre)}."""
    prefix = get_local_subnet_prefix()
    if prefix:
        ips = [f"{prefix}.{i}" for i in range(1, 255)]
        with ThreadPoolExecutor(max_workers=64) as ex:
            list(ex.map(lambda ip: ping_once(ip, count=2, timeout_ms=600), ips))

    flags = subprocess.CREATE_NO_WINDOW if platform.system().lower() == "windows" else 0
    try:
        out = subprocess.check_output(
            ["arp", "-a"], text=True, errors="ignore", creationflags=flags
        )
    except Exception:
        return {}

    mac_to_ip: dict[str, str] = {}
    pattern = re.compile(
        r"(\d{1,3}(?:\.\d{1,3}){3}).*?([0-9a-fA-F]{1,2}(?:[:-][0-9a-fA-F]{1,2}){5})"
    )
    for line in out.splitlines():
        m = pattern.search(line)
        if not m:
            continue
        ip, raw_mac = m.group(1), m.group(2)
        parts = re.split(r"[:-]", raw_mac)
        mac = ":".join(f"{int(p, 16):02X}" for p in parts)
        if int(parts[0], 16) & 1:  # Ignorar broadcast/multicast
            continue
        mac_to_ip[mac] = ip

    unique_ips = list(set(mac_to_ip.values()))
    ip_to_name: dict[str, str] = {}
    if unique_ips:
        with ThreadPoolExecutor(max_workers=32) as ex:
            results = ex.map(resolve_hostname, unique_ips)
            for ip, name in zip(unique_ips, results):
                ip_to_name[ip] = name

    return {mac: (ip, ip_to_name.get(ip, "")) for mac, ip in mac_to_ip.items()}


def estimate_distance_m(rssi: float, tx_power: float = -40.0, n: float = 2.7) -> float:
    return 10 ** ((tx_power - rssi) / (10.0 * n))


def classify_rssi(rssi: float) -> tuple[str, str]:
    if rssi >= -45:
        return tr("prox_very_close"), "#16a34a"
    if rssi >= -58:
        return tr("prox_close"), "#65a30d"
    if rssi >= -70:
        return tr("prox_same_room"), "#ca8a04"
    if rssi >= -82:
        return tr("prox_far"), "#ea580c"
    return tr("prox_very_far"), "#dc2626"


class WifiTrackerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("ESP32 WiFi Proximity Tracker")
        self.root.geometry("1020x790")

        self.ser: serial.Serial | None = None
        self.serial_stop = threading.Event()
        self.ping_stop = threading.Event()
        self.ui_queue: queue.Queue = queue.Queue()

        self.is_tracking = False
        self.selected_channel: int | None = None
        self.selected_bssid: str | None = None
        self.selected_dev_name: str = ""
        self.selected_dev_mac: str = ""

        self.arp_devices: dict[str, tuple[str, str]] = {}
        self.sniffed_devices: dict[str, int] = {}
        self.arp_done = False
        self.sniff_done = False

        self.rssi_history: deque[float] = deque(maxlen=60)
        self.ema_rssi: float | None = None
        self.last_packet_time: float = 0.0

        self._build_ui()
        self._refresh_ports()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(80, self._process_queue)
        self.root.after(500, self._check_signal_timeout)

    def _build_ui(self) -> None:
        pad = {"padx": 8, "pady": 5}

        # --- 1. Conexión ESP32 ---
        conn_frame = ttk.LabelFrame(self.root, text=tr("sec_conn"))
        conn_frame.pack(fill="x", **pad)

        ttk.Label(conn_frame, text=tr("port")).pack(side="left", padx=5, pady=5)
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_frame, textvariable=self.port_var, width=30, state="readonly")
        self.port_combo.pack(side="left", padx=5)

        ttk.Button(conn_frame, text=tr("refresh"), command=self._refresh_ports).pack(side="left", padx=4)
        self.connect_btn = ttk.Button(conn_frame, text=tr("connect"), command=self._toggle_connection)
        self.connect_btn.pack(side="left", padx=4)

        self.conn_status = ttk.Label(conn_frame, text=tr("disconnected"), foreground="#dc2626")
        self.conn_status.pack(side="right", padx=10)

        # --- 2. Selección de Red WiFi ---
        ap_frame = ttk.LabelFrame(self.root, text=tr("sec_ap"))
        ap_frame.pack(fill="x", **pad)

        ap_top = ttk.Frame(ap_frame)
        ap_top.pack(fill="x", padx=5, pady=4)
        self.scan_ap_btn = ttk.Button(ap_top, text=tr("scan_ap"), command=self._scan_aps, state="disabled")
        self.scan_ap_btn.pack(side="left")
        self.ap_status = ttk.Label(ap_top, text=tr("ap_connect_first"))
        self.ap_status.pack(side="left", padx=10)

        self.ap_tree = ttk.Treeview(ap_frame, columns=("ssid", "bssid", "ch", "rssi"), show="headings", height=5)
        for col, title, w in [
            ("ssid", "SSID", 280),
            ("bssid", tr("col_bssid"), 190),
            ("ch", tr("col_channel"), 70),
            ("rssi", tr("col_signal"), 100),
        ]:
            self.ap_tree.heading(col, text=title)
            self.ap_tree.column(col, width=w, anchor="center" if col in ("ch", "rssi") else "w")
        self.ap_tree.pack(fill="x", padx=5, pady=4)
        self.ap_tree.bind("<<TreeviewSelect>>", self._on_ap_select)

        # --- 3. Selección de Dispositivo ---
        dev_frame = ttk.LabelFrame(self.root, text=tr("sec_dev"))
        dev_frame.pack(fill="x", **pad)

        dev_top = ttk.Frame(dev_frame)
        dev_top.pack(fill="x", padx=5, pady=4)
        self.scan_dev_btn = ttk.Button(
            dev_top,
            text=tr("scan_dev"),
            command=self._scan_devices,
            state="disabled",
        )
        self.scan_dev_btn.pack(side="left")
        self.dev_status = ttk.Label(dev_top, text=tr("dev_select_ap_first"))
        self.dev_status.pack(side="left", padx=10)

        self.dev_tree = ttk.Treeview(
            dev_frame, columns=("name", "mac", "ip", "rssi", "source"), show="headings", height=6
        )
        for col, title, w in [
            ("name", tr("col_dev_name"), 240),
            ("mac", "MAC", 160),
            ("ip", tr("col_ip"), 135),
            ("rssi", tr("col_init_signal"), 95),
            ("source", tr("col_source"), 220),
        ]:
            self.dev_tree.heading(col, text=title)
            self.dev_tree.column(col, width=w, anchor="center" if col == "rssi" else "w")
        self.dev_tree.pack(fill="x", padx=5, pady=4)
        self.dev_tree.bind("<<TreeviewSelect>>", self._on_dev_select)

        manual_frame = ttk.Frame(dev_frame)
        manual_frame.pack(fill="x", padx=5, pady=4)
        ttk.Label(manual_frame, text=tr("target_mac")).pack(side="left")
        self.target_mac_var = tk.StringVar()
        ttk.Entry(manual_frame, textvariable=self.target_mac_var, width=20).pack(side="left", padx=5)
        ttk.Label(manual_frame, text=tr("target_ip")).pack(side="left", padx=(10, 0))
        self.target_ip_var = tk.StringVar()
        ttk.Entry(manual_frame, textvariable=self.target_ip_var, width=16).pack(side="left", padx=5)

        self.autoping_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(manual_frame, text=tr("autoping"), variable=self.autoping_var).pack(side="left", padx=12)

        self.track_btn = ttk.Button(
            manual_frame, text=tr("start_tracking"), command=self._toggle_tracking, state="disabled"
        )
        self.track_btn.pack(side="right", padx=5)

        # --- 4. Panel de Rastreo en Tiempo Real ---
        track_frame = ttk.LabelFrame(self.root, text=tr("sec_track"))
        track_frame.pack(fill="both", expand=True, **pad)

        top_metrics = ttk.Frame(track_frame)
        top_metrics.pack(fill="x", padx=10, pady=6)

        self.rssi_label = ttk.Label(top_metrics, text="-- dBm", font=("Segoe UI", 28, "bold"))
        self.rssi_label.pack(side="left", padx=(0, 18))

        info_col = ttk.Frame(top_metrics)
        info_col.pack(side="left", fill="x", expand=True)

        self.prox_banner = tk.Label(
            info_col,
            text=tr("waiting"),
            font=("Segoe UI", 13, "bold"),
            fg="white",
            bg="#64748b",
            padx=12,
            pady=6,
            anchor="w",
        )
        self.prox_banner.pack(fill="x")

        self.detail_label = ttk.Label(
            info_col, text=tr("detail_idle")
        )
        self.detail_label.pack(anchor="w", pady=(4, 0))

        self.bar_canvas = tk.Canvas(track_frame, height=26, bg="#e2e8f0", highlightthickness=0)
        self.bar_canvas.pack(fill="x", padx=10, pady=(2, 6))

        self.graph_canvas = tk.Canvas(track_frame, height=130, bg="#0f172a", highlightthickness=0)
        self.graph_canvas.pack(fill="both", expand=True, padx=10, pady=(0, 8))

    # --- Gestión Puerto Serie ---
    def _refresh_ports(self) -> None:
        ports = [f"{p.device} - {p.description}" for p in serial.tools.list_ports.comports()]
        self.port_combo["values"] = ports
        if ports:
            self.port_combo.current(0)

    def _toggle_connection(self) -> None:
        if self.ser and self.ser.is_open:
            self._disconnect()
        else:
            self._connect()

    def _connect(self) -> None:
        sel = self.port_var.get()
        if not sel:
            messagebox.showwarning(tr("no_port_title"), tr("no_port_msg"))
            return
        port_name = sel.split(" - ")[0]
        try:
            self.ser = serial.Serial(port_name, 115200, timeout=0.5)
        except Exception as e:
            messagebox.showerror(tr("conn_error_title"), tr("conn_error_msg", port=port_name, error=e))
            return

        self.serial_stop.clear()
        threading.Thread(target=self._serial_reader_loop, daemon=True).start()

        self.connect_btn.config(text=tr("disconnect"))
        self.conn_status.config(text=tr("connected", port=port_name), foreground="#16a34a")
        self.scan_ap_btn.config(state="normal")
        self.ap_status.config(text=tr("ap_ready"))

        self.root.after(1200, lambda: self._send_cmd("PING_ESP"))

    def _disconnect(self) -> None:
        if self.is_tracking:
            self._stop_tracking()
        self.serial_stop.set()
        if self.ser:
            try:
                self._send_cmd("STOP")
                self.ser.close()
            except Exception:
                pass
            self.ser = None

        self.connect_btn.config(text=tr("connect"))
        self.conn_status.config(text=tr("disconnected"), foreground="#dc2626")
        self.scan_ap_btn.config(state="disabled")
        self.scan_dev_btn.config(state="disabled")
        self.track_btn.config(state="disabled")

    def _send_cmd(self, cmd: str) -> None:
        if self.ser and self.ser.is_open:
            try:
                self.ser.write((cmd + "\n").encode("utf-8"))
            except Exception as e:
                self.ui_queue.put(("ERR", tr("send_error", error=e)))

    def _serial_reader_loop(self) -> None:
        while not self.serial_stop.is_set() and self.ser and self.ser.is_open:
            try:
                raw = self.ser.readline()
                if not raw:
                    continue
                line = raw.decode("utf-8", errors="ignore").strip()
                if line:
                    self.ui_queue.put(("SERIAL", line))
            except Exception:
                break

    # --- Escaneo de Redes y Dispositivos ---
    def _scan_aps(self) -> None:
        if self.is_tracking:
            self._stop_tracking()
        for item in self.ap_tree.get_children():
            self.ap_tree.delete(item)
        self.ap_status.config(text=tr("ap_scanning"))
        self.scan_ap_btn.config(state="disabled")
        self._send_cmd("SCAN_AP")

    def _on_ap_select(self, _event=None) -> None:
        sel = self.ap_tree.selection()
        if not sel:
            return
        vals = self.ap_tree.item(sel[0], "values")
        self.selected_bssid = vals[1]
        self.selected_channel = int(vals[2])
        self.scan_dev_btn.config(state="normal")
        self.track_btn.config(state="normal")
        self.dev_status.config(
            text=tr("ap_selected", ssid=vals[0], ch=self.selected_channel)
        )

    def _scan_devices(self) -> None:
        if self.selected_channel is None or not self.selected_bssid:
            messagebox.showwarning(tr("no_ap_title"), tr("no_ap_msg"))
            return
        if self.is_tracking:
            self._stop_tracking()

        for item in self.dev_tree.get_children():
            self.dev_tree.delete(item)

        self.arp_devices.clear()
        self.sniffed_devices.clear()
        self.arp_done = False
        self.sniff_done = False

        self.scan_dev_btn.config(state="disabled")
        self.dev_status.config(text=tr("dev_scanning"))

        def run_arp():
            res = scan_local_network_arp()
            self.ui_queue.put(("ARP_DONE", res))

        threading.Thread(target=run_arp, daemon=True).start()
        self._send_cmd(f"SNIFF_STA|{self.selected_channel}|{self.selected_bssid}")

    def _merge_and_show_devices(self) -> None:
        if not (self.arp_done and self.sniff_done):
            return

        # Índice por últimos 3 octetos para resolver MACs virtuales de repetidores
        suffix_to_arp: dict[str, list[tuple[str, str, str]]] = {}
        for arp_mac, (ip, name) in self.arp_devices.items():
            suffix_to_arp.setdefault(arp_mac[9:], []).append((arp_mac, ip, name))

        used_arp_macs: set[str] = set()
        matched_sniff: dict[str, tuple[str, str, str]] = {}

        # 1. Coincidencia exacta
        for mac in self.sniffed_devices:
            if mac in self.arp_devices:
                ip, name = self.arp_devices[mac]
                used_arp_macs.add(mac)
                matched_sniff[mac] = (ip, name, tr("src_lan_esp"))

        # 2. Coincidencia por sufijo (repetidor)
        for mac in self.sniffed_devices:
            if mac in matched_sniff:
                continue
            candidates = [
                (a_mac, a_ip, a_name)
                for a_mac, a_ip, a_name in suffix_to_arp.get(mac[9:], [])
                if a_mac not in used_arp_macs
            ]
            if len(candidates) == 1:
                a_mac, a_ip, a_name = candidates[0]
                used_arp_macs.add(a_mac)
                matched_sniff[mac] = (a_ip, a_name, tr("src_lan_virtual_esp"))
            else:
                matched_sniff[mac] = ("", "", tr("src_esp_only"))

        rows = []
        for mac, rssi in self.sniffed_devices.items():
            ip, hostname, source = matched_sniff[mac]
            label = format_device_label(mac, hostname)
            rows.append((label, mac, ip or "--", f"{rssi} dBm", source, rssi, bool(hostname)))

        for arp_mac, (ip, hostname) in self.arp_devices.items():
            if arp_mac not in used_arp_macs:
                label = format_device_label(arp_mac, hostname)
                rows.append((label, arp_mac, ip, "--", tr("src_lan_only"), -999, bool(hostname)))

        # Priorizar dispositivos con IP + señal ESP32, luego por señal y nombre resuelto
        rows.sort(key=lambda r: (r[2] == "--", r[5] == -999, -r[5], not r[6]))
        for label, mac, ip, rssi_str, source, _, _ in rows:
            self.dev_tree.insert("", "end", values=(label, mac, ip, rssi_str, source))

        self.scan_dev_btn.config(state="normal")
        self.dev_status.config(text=tr("dev_found", n=len(rows)))

    def _on_dev_select(self, _event=None) -> None:
        sel = self.dev_tree.selection()
        if not sel:
            return
        vals = self.dev_tree.item(sel[0], "values")
        self.selected_dev_name = vals[0]
        self.selected_dev_mac = vals[1]
        self.target_mac_var.set(vals[1])
        self.target_ip_var.set("" if vals[2] == "--" else vals[2])

    # --- Rastreo + Auto-Ping ---
    def _toggle_tracking(self) -> None:
        if self.is_tracking:
            self._stop_tracking()
        else:
            self._start_tracking()

    def _current_target_label(self) -> str:
        mac = self.target_mac_var.get().strip().upper()
        if mac == self.selected_dev_mac and self.selected_dev_name:
            return self.selected_dev_name
        return mac

    def _start_tracking(self) -> None:
        mac = self.target_mac_var.get().strip().upper()
        ip = self.target_ip_var.get().strip()

        if self.selected_channel is None:
            messagebox.showwarning(tr("no_channel_title"), tr("no_channel_msg"))
            return
        if not re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", mac):
            messagebox.showwarning(tr("bad_mac_title"), tr("bad_mac_msg"))
            return

        self.is_tracking = True
        self.rssi_history.clear()
        self.ema_rssi = None
        self.last_packet_time = time.time()

        self.track_btn.config(text=tr("stop_tracking"))
        self.scan_ap_btn.config(state="disabled")
        self.scan_dev_btn.config(state="disabled")

        self._send_cmd(f"TRACK|{self.selected_channel}|{mac}")

        self.ping_stop.clear()
        if self.autoping_var.get() and ip:
            threading.Thread(target=self._ping_loop, args=(ip,), daemon=True).start()
            ping_msg = tr("ping_active", ip=ip)
        else:
            ping_msg = tr("ping_disabled")

        target_label = self._current_target_label()
        self.prox_banner.config(text=tr("listening_to", target=target_label), bg="#2563eb")
        self.detail_label.config(
            text=tr("detail_start", target=target_label, ping=ping_msg)
        )

    def _stop_tracking(self) -> None:
        self.is_tracking = False
        self.ping_stop.set()
        self._send_cmd("STOP")

        self.track_btn.config(text=tr("start_tracking"))
        if self.ser and self.ser.is_open:
            self.scan_ap_btn.config(state="normal")
            if self.selected_channel is not None:
                self.scan_dev_btn.config(state="normal")

        self.prox_banner.config(text=tr("stopped"), bg="#64748b")

    def _ping_loop(self, ip: str) -> None:
        while not self.ping_stop.is_set():
            ping_once(ip, count=1, timeout_ms=300)
            time.sleep(0.25)

    # --- Actualización de UI ---
    def _process_queue(self) -> None:
        try:
            while True:
                kind, payload = self.ui_queue.get_nowait()
                if kind == "ARP_DONE":
                    self.arp_devices = payload
                    self.arp_done = True
                    self._merge_and_show_devices()
                elif kind == "ERR":
                    messagebox.showerror(tr("error"), payload)
                elif kind == "SERIAL":
                    self._handle_serial_line(payload)
        except queue.Empty:
            pass
        self.root.after(80, self._process_queue)

    def _handle_serial_line(self, line: str) -> None:
        if line.startswith("AP|"):
            parts = line.split("|")
            if len(parts) == 5:
                ssid = tr("hidden_ssid") if parts[1] == "<Red Oculta>" else parts[1]
                self.ap_tree.insert("", "end", values=(ssid, parts[2], parts[3], parts[4]))
        elif line == "SCAN_AP_DONE":
            self.scan_ap_btn.config(state="normal")
            count = len(self.ap_tree.get_children())
            self.ap_status.config(text=tr("ap_scan_done", n=count))
        elif line.startswith("STA|"):
            parts = line.split("|")
            if len(parts) == 3:
                self.sniffed_devices[parts[1]] = int(parts[2])
        elif line == "SNIFF_STA_DONE":
            self.sniff_done = True
            self._merge_and_show_devices()
        elif line.startswith("RSSI|") and self.is_tracking:
            parts = line.split("|")
            if len(parts) == 3:
                raw_rssi = float(parts[1])
                pkt_cnt = int(parts[2])
                self._update_rssi_display(raw_rssi, pkt_cnt)
        elif line.startswith("ERR|"):
            messagebox.showerror(tr("esp_error"), line.split("|", 1)[1])

    def _update_rssi_display(self, raw_rssi: float, pkt_cnt: int) -> None:
        self.last_packet_time = time.time()
        if self.ema_rssi is None:
            self.ema_rssi = raw_rssi
        else:
            self.ema_rssi = 0.35 * raw_rssi + 0.65 * self.ema_rssi

        self.rssi_history.append(self.ema_rssi)
        label_text, color = classify_rssi(self.ema_rssi)
        dist = estimate_distance_m(self.ema_rssi)

        self.rssi_label.config(text=f"{self.ema_rssi:.0f} dBm", foreground=color)
        self.prox_banner.config(text=label_text, bg=color)

        ip = self.target_ip_var.get().strip()
        ping_state = tr("ping_active", ip=ip) if (self.autoping_var.get() and ip) else tr("ping_inactive")
        target_label = self._current_target_label()
        self.detail_label.config(
            text=tr(
                "detail_live", target=target_label, dist=dist, raw=raw_rssi, pkts=pkt_cnt, ping=ping_state
            )
        )

        self._draw_bar(self.ema_rssi, color)
        self._draw_graph(color)

    def _draw_bar(self, rssi: float, color: str) -> None:
        c = self.bar_canvas
        c.delete("all")
        w = max(c.winfo_width(), 300)
        h = c.winfo_height()
        ratio = max(0.0, min(1.0, (rssi - (-95.0)) / 65.0))
        c.create_rectangle(0, 0, w * ratio, h, fill=color, outline="")
        c.create_text(
            w / 2, h / 2, text=tr("intensity", pct=int(ratio * 100)), fill="#0f172a", font=("Segoe UI", 10, "bold")
        )

    def _draw_graph(self, color: str) -> None:
        c = self.graph_canvas
        c.delete("all")
        w = max(c.winfo_width(), 300)
        h = max(c.winfo_height(), 100)

        for ref in (-40, -60, -80):
            y = h - ((ref - (-95.0)) / 65.0) * h
            c.create_line(0, y, w, y, fill="#334155", dash=(3, 3))
            c.create_text(30, y - 8, text=f"{ref} dBm", fill="#94a3b8", font=("Segoe UI", 8))

        if len(self.rssi_history) < 2:
            return

        step = w / (self.rssi_history.maxlen - 1)
        pts = []
        for idx, val in enumerate(self.rssi_history):
            x = idx * step
            norm = max(0.0, min(1.0, (val - (-95.0)) / 65.0))
            y = h - norm * (h - 16) - 8
            pts.extend([x, y])

        c.create_line(*pts, fill=color, width=3, smooth=True)

    def _check_signal_timeout(self) -> None:
        if self.is_tracking and (time.time() - self.last_packet_time > 3.5):
            self.prox_banner.config(
                text=tr("no_packets"),
                bg="#475569",
            )
        self.root.after(500, self._check_signal_timeout)

    def _on_close(self) -> None:
        self._disconnect()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = WifiTrackerApp(root)
    root.mainloop()