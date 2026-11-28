"""Functions for basic system and network diagnostics."""

import platform
import socket
import subprocess
from datetime import datetime


def get_system_info():
    """Collect basic information about the computer."""
    return {
        "Hostname": socket.gethostname(),
        "Operating System": platform.system(),
        "OS Version": platform.version(),
        "Machine Architecture": platform.machine(),
        "Processor": platform.processor() or "Not available",
        "Date and Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def get_ip_info():
    """Return the preferred local IPv4 address when it can be determined."""
    try:
        # This selects the network interface used to reach the internet.
        # It does not send any application data.
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            return sock.getsockname()[0]
    except OSError:
        return "Unable to determine local IP"


def ping_test(host="google.com"):
    """Check whether a host responds to one ping request."""
    ping_command = ["ping", "-n", "1", "-w", "2000", host]

    if platform.system() != "Windows":
        ping_command = ["ping", "-c", "1", "-W", "2", host]

    try:
        result = subprocess.run(
            ping_command,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        if result.returncode == 0:
            return "SUCCESS: Host is reachable"

        return "FAILED: Host did not respond to ping"

    except subprocess.TimeoutExpired:
        return "ERROR: Ping timed out"

    except OSError as error:
        return f"ERROR: Could not run ping ({error})"


def dns_test(domain="google.com"):
    """Resolve a domain name through the configured DNS resolver."""
    try:
        ip_address = socket.gethostbyname(domain)
        return f"SUCCESS: {domain} resolved to {ip_address}"

    except socket.gaierror:
        return f"FAILED: Could not resolve {domain}"


def port_test(host, port):
    """Check whether a specific TCP port accepts a connection."""
    try:
        with socket.create_connection((host, port), timeout=3):
            return f"OPEN: Port {port} is accepting connections"

    except OSError:
        return f"CLOSED OR UNREACHABLE: Port {port}"