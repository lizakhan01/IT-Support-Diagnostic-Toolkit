"""System and network diagnostic functions for the toolkit."""

import platform
import re
import socket
import subprocess
from datetime import datetime


COMMON_SERVICE_PORTS = {
    "HTTP": 80,
    "HTTPS": 443,
    "SSH": 22,
    "Remote Desktop": 3389,
}


def get_system_info():
    """Collect basic computer information."""
    return {
        "Hostname": socket.gethostname(),
        "Operating System": platform.system(),
        "OS Version": platform.version(),
        "Machine Architecture": platform.machine(),
        "Processor": platform.processor() or "Not available",
        "Date and Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_ip_info():
    """Return the preferred local IPv4 address."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "Unable to determine local IP"


def _run_command(command):
    """Run a system command and return output without crashing."""
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=8,
            check=False,
        )
        return result.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _extract_ipconfig_value(output, label):
    """Find an IPv4 address after a label in Windows ipconfig output."""
    pattern = rf"{re.escape(label)}[^:]*:\s*([0-9.]+)"
    match = re.search(pattern, output, flags=re.IGNORECASE)
    return match.group(1) if match else "Not available"


def get_network_configuration():
    """Collect concise local network information."""
    configuration = {
        "Local IPv4 Address": get_ip_info(),
        "Default Gateway": "Not available",
        "DNS Server": "Not available",
    }

    if platform.system() == "Windows":
        output = _run_command(["ipconfig", "/all"])
        configuration["Default Gateway"] = _extract_ipconfig_value(
            output, "Default Gateway"
        )
        configuration["DNS Server"] = _extract_ipconfig_value(
            output, "DNS Servers"
        )

    return configuration


def ping_test(host):
    """Check whether a host replies to one ping request."""
    command = ["ping", "-n", "1", "-w", "2000", host]

    if platform.system() != "Windows":
        command = ["ping", "-c", "1", "-W", "2", host]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        latency_match = re.search(
            r"(?:time[=<]|Average = )\s*(\d+)\s*ms",
            result.stdout,
            flags=re.IGNORECASE,
        )

        return {
            "Host": host,
            "Reachable": result.returncode == 0,
            "Latency": (
                f"{latency_match.group(1)} ms"
                if latency_match
                else "Not available"
            ),
            "Summary": (
                "SUCCESS: Host responded to ping"
                if result.returncode == 0
                else "FAILED: Host did not respond to ping"
            ),
        }

    except subprocess.TimeoutExpired:
        return {
            "Host": host,
            "Reachable": False,
            "Latency": "Not available",
            "Summary": "ERROR: Ping timed out",
        }

    except OSError as error:
        return {
            "Host": host,
            "Reachable": False,
            "Latency": "Not available",
            "Summary": f"ERROR: Could not run ping ({error})",
        }


def dns_test(domain):
    """Resolve a domain through the configured DNS resolver."""
    try:
        ip_address = socket.gethostbyname(domain)

        return {
            "Domain": domain,
            "Resolved": True,
            "IP Address": ip_address,
            "Summary": f"SUCCESS: {domain} resolved to {ip_address}",
        }

    except socket.gaierror:
        return {
            "Domain": domain,
            "Resolved": False,
            "IP Address": "Not available",
            "Summary": f"FAILED: Could not resolve {domain}",
        }


def port_test(host, port):
    """Check whether a selected TCP port accepts a connection."""
    try:
        with socket.create_connection((host, port), timeout=3):
            return {
                "Host": host,
                "Port": port,
                "Open": True,
                "Summary": f"OPEN: Port {port} is accepting connections",
            }

    except OSError:
        return {
            "Host": host,
            "Port": port,
            "Open": False,
            "Summary": f"CLOSED OR UNREACHABLE: Port {port}",
        }


def common_service_check(host):
    """Check a small, standard set of TCP service ports."""
    results = {}

    for service, port in COMMON_SERVICE_PORTS.items():
        result = port_test(host, port)

        results[service] = {
            "Port": port,
            "Status": "Open" if result["Open"] else "Closed or unreachable",
        }

    return results


def smart_network_diagnosis(host):
    """Run related tests and create practical troubleshooting guidance."""
    ping_result = ping_test(host)
    dns_result = dns_test(host)
    https_result = port_test(host, 443)

    if not dns_result["Resolved"]:
        diagnosis = (
            "DNS resolution failed. The system could not translate the "
            "domain name into an IP address."
        )
        recommendation = (
            "Check the active network connection and DNS server settings. "
            "Try another approved DNS server if permitted by your organization."
        )

    elif https_result["Open"] and not ping_result["Reachable"]:
        diagnosis = (
            "The HTTPS service is reachable, but the host did not answer "
            "ping requests."
        )
        recommendation = (
            "The host likely blocks ICMP ping traffic. This alone does not "
            "indicate an outage because the web service is reachable."
        )

    elif ping_result["Reachable"] and not https_result["Open"]:
        diagnosis = (
            "The host is reachable by ping, but HTTPS port 443 is closed "
            "or unavailable."
        )
        recommendation = (
            "Check whether the web service is running, whether the correct "
            "port is being tested, and whether a firewall blocks the connection."
        )

    elif ping_result["Reachable"] and https_result["Open"]:
        diagnosis = (
            "Basic network connectivity, DNS resolution, and HTTPS "
            "connectivity are working."
        )
        recommendation = (
            "No immediate network issue was detected. Investigate the "
            "application, account permissions, proxy, or browser configuration."
        )

    else:
        diagnosis = (
            "The host could be resolved, but connectivity checks were unsuccessful."
        )
        recommendation = (
            "Check Wi-Fi or Ethernet status, local IP and gateway settings, "
            "firewall rules, and target-service availability."
        )

    return {
        "Target": host,
        "Ping Test": ping_result,
        "DNS Test": dns_result,
        "HTTPS Port Test": https_result,
        "Diagnosis": diagnosis,
        "Recommended Action": recommendation,
    }