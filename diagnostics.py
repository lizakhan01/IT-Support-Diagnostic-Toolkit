"""System and network diagnostic functions for the toolkit."""

import ipaddress
import os
import platform
import re
import shutil
import socket
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

HOST_PATTERN = re.compile(
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)*"
)


def normalize_host(raw_value, default=None):
    """Turn user input such as 'https://amazon.com/x' into 'amazon.com'."""
    value = (raw_value or "").strip()

    if not value:
        if default is None:
            raise ValueError("a hostname is required")
        return default

    candidate = value if "://" in value else f"//{value}"

    try:
        host = urlsplit(candidate).hostname or ""
    except ValueError:
        raise ValueError(f"'{value}' could not be parsed")

    if not HOST_PATTERN.fullmatch(host):
        raise ValueError(f"'{value}' is not a valid hostname or IPv4 address")

    return host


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


def run_powershell(command):
    """Run a PowerShell command and return its text output."""
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", command],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout


def _valid_ipv4_addresses(text):
    """Return unique valid IPv4 addresses found in text, in order."""
    addresses = []
    for line in text.splitlines():
        try:
            address = str(ipaddress.IPv4Address(line.strip()))
        except ValueError:
            continue
        if address not in addresses:
            addresses.append(address)
    return addresses


def get_default_gateway():
    """Return the default IPv4 gateway (Windows only)."""
    if platform.system() != "Windows":
        return "Not available"

    output = run_powershell(
        "Get-NetRoute -DestinationPrefix '0.0.0.0/0' | "
        "Where-Object { $_.NextHop -ne '0.0.0.0' } | "
        "Sort-Object RouteMetric | "
        "Select-Object -First 1 -ExpandProperty NextHop"
    )
    addresses = _valid_ipv4_addresses(output)
    return addresses[0] if addresses else "Not available"


def get_dns_servers():
    """Return all configured IPv4 DNS servers (Windows only)."""
    if platform.system() != "Windows":
        return "Not available"

    output = run_powershell(
        "Get-DnsClientServerAddress -AddressFamily IPv4 | "
        "Where-Object { $_.ServerAddresses } | "
        "ForEach-Object { $_.ServerAddresses }"
    )
    addresses = _valid_ipv4_addresses(output)
    return ", ".join(addresses) if addresses else "Not available"


def get_network_configuration():
    """Collect concise local network information."""
    return {
        "Local IPv4 Address": get_ip_info(),
        "Default Gateway": get_default_gateway(),
        "DNS Servers": get_dns_servers(),
    }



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
            r"(\d+)\s*ms\b", result.stdout, flags=re.IGNORECASE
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