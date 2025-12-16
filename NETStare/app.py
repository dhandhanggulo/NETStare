from flask import Flask, request, render_template, render_template_string, Response, stream_with_context
from concurrent.futures import ThreadPoolExecutor, as_completed
import socket
import ipaddress
import psutil
import subprocess
import platform
import re
import json
import time
import requests

app = Flask(__name__)

COMMON_PORTS = {
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    135: "msrpc",
    139: "netbios-ssn",
    143: "imap",
    389: "ldap",
    443: "https",
    445: "smb",
    587: "smtp-auth",
    631: "ipp",
    993: "imaps",
    995: "pop3s",
    1723: "pptp",
    3306: "mysql",
    3389: "rdp",
    5432: "postgresql",
    5900: "vnc",
    6379: "redis",
    8080: "http-proxy",
}

# ------------------------------ NETWORK SCAN -----------------------------

def parse_ip_input(user_input):
    user_input = user_input.strip()

    # Single IP
    try:
        return [str(ipaddress.ip_address(user_input))]
    except:
        pass

    # CIDR
    if "/" in user_input:
        try:
            net = ipaddress.ip_network(user_input, strict=False)
            return [str(ip) for ip in net.hosts()]
        except:
            return None

    # Range: 192.168.1.10-192.168.1.50
    if "-" in user_input:
        try:
            start, end = user_input.split("-")
            ip_start, ip_end = ipaddress.ip_address(start.strip()), ipaddress.ip_address(end.strip())
            if ip_end < ip_start:
                return None
            return [str(ipaddress.ip_address(int(ip_start) + i))
                    for i in range(int(ip_end) - int(ip_start) + 1)]
        except:
            return None

    return None

def get_mac(ip):
    try:
        output = subprocess.check_output(["arp", "-n"], text=True)
        match = re.search(rf"{ip}\s+ether\s+([0-9a-f:]+)", output, re.IGNORECASE)
        return match.group(1) if match else "Unknown"
    except:
        return "Unknown"
    
def get_local_interfaces():
    local_map = {}

    for iface, addrs in psutil.net_if_addrs().items():
        mac = None
        ip = None

        for a in addrs:
            if a.family == psutil.AF_LINK:  
                mac = a.address
            elif a.family == socket.AF_INET:
                ip = a.address

        if ip and mac:
            local_map[ip] = mac.lower()

    return local_map

def ping_single(ip):
    local_map = get_local_interfaces()

    if ip in local_map:
        return {
            "ip": ip,
            "mac": local_map[ip],
            "time": "0 ms",
            "status": "Active (Local Device)"
        }

    cmd = ["ping", "-c", "1", ip]

    try:
        output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
        time_match = re.search(r"time[=<]([0-9.]+)", output)
        time_val = (time_match.group(1) + " ms") if time_match else "-"

        mac_addr = get_mac(ip)
        return {
            "ip": ip,
            "mac": mac_addr,
            "time": time_val,
            "status": "Active"
        }
    except:
        return None
    
# ------------------------------ PORT SCAN -----------------------------

def scan_port(ip, port, timeout=0.5):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        result = sock.connect_ex((ip, port))
    finally:
        sock.close()

    if result == 0:
        return {"port": f"{port}/tcp", "state": "open", "service": COMMON_PORTS.get(port, "?")}
    return None
    
def scan_ports(ip, port_list):
    results = []
    with ThreadPoolExecutor(max_workers=200) as executor:
        futures = {executor.submit(scan_port, ip, port): port for port in port_list}

        for future in as_completed(futures):
            res = future.result()
            if res:
                results.append(res)

    results.sort(key=lambda x: int(x["port"].split("/")[0]))
    return results

# ------------------------------ WIRELESS SCAN -----------------------------

def get_vendor(mac):
    try:
        r = requests.get(f"https://api.macvendors.com/{mac}", timeout=2)
        if r.status_code == 200:
            return r.text.strip()
    except:
        pass
    return "Unknown"

def scan_wifi_linux():
    wifi_results = []

    try:
        nmcli_output = subprocess.check_output(
            ["nmcli", "-t", "-f", "SSID,BSSID,SIGNAL,CHAN,SECURITY", "dev", "wifi"],
            text=True
        )

        for line in nmcli_output.splitlines():
            line = line.replace("\\:", ":")
            parts = line.split(":")

            if len(parts) < 9:
                continue
                
            ssid = parts[0]
            bssid = ":".join(parts[1:7])
            signal = parts[7]
            channel = parts[8]
            security = parts[9] if len(parts) > 9 else "Open"
            
            try:
                ch = int(channel)
                band = "2.4GHz" if ch <= 14 else "5GHz"
            except:
                band = "?"

            wifi_results.append({
                "ssid": ssid or "(Hidden)",
                "signal": f"{signal} dBm",
                "bssid": bssid,
                "vendor": get_vendor(bssid.replace(":", "").upper()[:6]),
                "channel": channel,
                "band": band,
                "security": security
            })

        return wifi_results
        
    except:
        return None

# ------------------------------ ROUTES -----------------------------

@app.route('/', methods=['GET'])
def index():
    return render_template("index.html")

@app.route('/', methods=['POST'])
def lookup():
    query = (request.form.get('hostname') or '').strip()
    errors = []

    if not query:
        return render_template("index.html", errors=["Masukkan IP atau domain"])

    output = []
    output.append(f"Looking up [{query}]")

    try:
        ipaddress.ip_address(query)
        is_ip = True
    except:
        is_ip = False

    # ----------------------------- CASE: USER INPUT IP -----------------------------
    if is_ip:
        # Reverse DNS Lookup
        try:
            hostname = socket.gethostbyaddr(query)[0]
        except:
            hostname = "Tidak ditemukan"

        output.append(f"Hostname: {hostname}")
        output.append(f"IPv4 Address: {query}")

    # ----------------------------- CASE: USER INPUT DOMAIN -----------------------------
    else:
        try:
            result = socket.gethostbyname_ex(query)
            hostname = result[0]
            ipv4_list = result[2]

            output.append(f"Hostname: {hostname}")
            for ip in ipv4_list:
                output.append(f"IPv4 Address: {ip}")

        except:
            errors.append(f"Gagal resolve: {query}")

    return render_template(
        "index.html",
        result="\n".join(output),
        errors=errors,
        hostname=query,
        active_tab="dns_tab",
    )

@app.route('/whoami')
def whoami():
    lines = ["This Computer's Name and IPv4 Address:"]
    try:
        lines.append(f"Hostname: {socket.gethostname()}")
    except:
        pass

    try:
        for iface, addrs in psutil.net_if_addrs().items():
            for addr in addrs:
                if addr.family == socket.AF_INET:
                    lines.append(f"{iface}: {addr.address}")
    except:
        pass

    return render_template(
        "index.html",
        result="\n".join(lines),
        active_tab="whoami_tab"
    )

@app.route('/ping_stream')
def ping_stream():
    target = request.args.get("target", "").strip()
    count = int(request.args.get("count", 5))

    if not target:
        return "Missing target", 400

    def generate():
        param = "-n" if platform.system().lower() == "windows" else "-c"
        cmd = ["ping", param, "1", target]

        try:
            resolved_ip = socket.gethostbyname(target)
        except:
            resolved_ip = target

        try:
            dns_name = socket.gethostbyaddr(resolved_ip)[0]
        except:
            dns_name = resolved_ip

        for i in range(1, count + 1):
            try:
                output = subprocess.check_output(
                    cmd, stderr=subprocess.STDOUT, text=True
                )
            except subprocess.CalledProcessError as e:
                output = e.output

            time_match = re.search(r"time[=<]([0-9.]+)", output)
            ttl_match = re.search(r"ttl[= ]([0-9]+)", output, re.IGNORECASE)

            if time_match:
                result = {
                    "seq": i,
                    "ip": f"{resolved_ip} ({dns_name})",
                    "time": time_match.group(1),
                    "ttl": ttl_match.group(1) if ttl_match else "-",
                    "status": "Reply"
                }
            else:
                result = {
                    "seq": i,
                    "ip": "*",
                    "time": "*",
                    "ttl": "*",
                    "status": "Timeout"
                }

            yield "data: " + json.dumps(result) + "\n\n"
            time.sleep(1)

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@app.route('/scan', methods=['POST'])
def scan_network():
    user_input = (request.form.get("network_input") or "").strip()

    ip_list = parse_ip_input(user_input)
    if not ip_list:
        return render_template("index.html", errors=["Format input salah! Gunakan CIDR atau IP range."])

    results = []

    max_threads = 100
    with ThreadPoolExecutor(max_workers=max_threads) as executor:
        futures = {executor.submit(ping_single, ip): ip for ip in ip_list}

        for future in as_completed(futures):
            res = future.result()
            if res:          
                results.append(res)

    results.sort(key=lambda x: tuple(map(int, x["ip"].split("."))))

    return render_template(
        "index.html",
        scan_table=results,
        active_tab="net_tab",
        network_input=user_input
    )

@app.route('/portscan', methods=['POST'])
def portscan():
    target = (request.form.get("target_host") or "").strip()
    user_ports = (request.form.get("user_ports") or "").strip()

    if not target:
        return render_template("index.html", errors=["Masukkan IP host!"])

    try:
        ipaddress.ip_address(target)
    except:
        return render_template("index.html", errors=["Format IP tidak valid!"])

    if user_ports:
        try:
            port_list = [int(p.strip()) for p in user_ports.split(",") if p.strip().isdigit()]
        except:
            return render_template("index.html", errors=["Format port salah!"])
    else:
        port_list = list(COMMON_PORTS.keys())

    results = scan_ports(target, port_list)

    return render_template(
        "index.html",
        port_table=results,
        active_tab="port_tab",
        target_host=target,
        user_ports=user_ports
    )

wifi_scanning = False

@app.route('/scan_wifi_toggle', methods=['POST'])
def scan_wifi_toggle():
    global wifi_scanning
    wifi_scanning = not wifi_scanning
    return {"status": "started" if wifi_scanning else "stopped"}

@app.route('/wifi_stream')
def wifi_stream():
    def generate():
        global wifi_scanning
        while wifi_scanning:
            wifi_list = scan_wifi_linux()
            yield "data: " + json.dumps(wifi_list) + "\n\n"
            time.sleep(2) 

        yield "data: []\n\n"

    return Response(stream_with_context(generate()), mimetype='text/event-stream')

if __name__ == '__main__':
    app.run(debug=True)

