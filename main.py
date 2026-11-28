"""Command-line interface for the IT Support Diagnostic Toolkit."""

from diagnostics import dns_test, get_ip_info, get_system_info, ping_test, port_test
from report import generate_report


def show_menu():
    """Display the application menu."""
    print("\n" + "=" * 45)
    print("       IT SUPPORT DIAGNOSTIC TOOLKIT")
    print("=" * 45)
    print("1. System Information")
    print("2. Local IP Information")
    print("3. Internet Connectivity Test")
    print("4. DNS Resolution Test")
    print("5. TCP Port Check")
    print("6. Generate Diagnostic Report")
    print("0. Exit")
    print("=" * 45)


def main():
    """Run the interactive diagnostic menu."""
    results = {}

    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            info = get_system_info()
            results["System Information"] = info

            for key, value in info.items():
                print(f"{key}: {value}")

        elif choice == "2":
            local_ip = get_ip_info()
            results["IP Information"] = local_ip
            print("Local IP:", local_ip)

        elif choice == "3":
            host = input(
                "Enter hostname (default: google.com): "
            ).strip() or "google.com"

            result = ping_test(host)
            results[f"Connectivity Test - {host}"] = result
            print(result)

        elif choice == "4":
            domain = input(
                "Enter domain (default: google.com): "
            ).strip() or "google.com"

            result = dns_test(domain)
            results[f"DNS Test - {domain}"] = result
            print(result)

        elif choice == "5":
            host = input("Enter hostname: ").strip()

            if not host:
                print("Hostname cannot be empty.")
                continue

            try:
                port = int(input("Enter TCP port: "))
            except ValueError:
                print("Invalid port number.")
                continue

            if not 1 <= port <= 65535:
                print("Enter a port between 1 and 65535.")
                continue

            result = port_test(host, port)
            results[f"Port Test - {host}:{port}"] = result
            print(result)

        elif choice == "6":
            if not results:
                print("No diagnostic results available. Run a test first.")
                continue

            filepath = generate_report(results)
            print(f"Report saved: {filepath}")

        elif choice == "0":
            print("Thank you for using the toolkit!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()