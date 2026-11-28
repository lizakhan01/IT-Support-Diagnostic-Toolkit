"""Command-line interface for the IT Support Diagnostic Toolkit."""

from diagnostics import (
    common_service_check,
    get_network_configuration,
    get_system_info,
    port_test,
    smart_network_diagnosis,
)
from report import generate_reports, list_report_history


def show_menu():
    """Display the application menu."""
    print("\n" + "=" * 55)
    print("          IT SUPPORT DIAGNOSTIC TOOLKIT v1.1")
    print("=" * 55)
    print("1. System Information")
    print("2. Local Network Configuration")
    print("3. Check a Selected TCP Port")
    print("4. Check Common Services")
    print("5. Smart Network Diagnosis")
    print("6. Generate Markdown and JSON Reports")
    print("7. View Report History")
    print("0. Exit")
    print("=" * 55)


def print_dictionary(data, indent=0):
    """Print nested dictionaries clearly in the terminal."""
    prefix = "  " * indent

    for key, value in data.items():
        if isinstance(value, dict):
            print(f"{prefix}{key}:")
            print_dictionary(value, indent + 1)
        else:
            print(f"{prefix}{key}: {value}")


def read_host(default="google.com"):
    """Read a hostname while allowing a useful default."""
    return input(
        f"Enter hostname (default: {default}): "
    ).strip() or default


def main():
    """Run the menu and keep session results for reporting."""
    session_results = {}

    while True:
        show_menu()
        choice = input("Enter your choice: ").strip()

        if choice == "1":
            result = get_system_info()
            session_results["System Information"] = result
            print_dictionary(result)

        elif choice == "2":
            result = get_network_configuration()
            session_results["Local Network Configuration"] = result
            print_dictionary(result)

        elif choice == "3":
            host = read_host()

            try:
                port = int(input("Enter TCP port: "))
            except ValueError:
                print("Invalid port number.")
                continue

            if not 1 <= port <= 65535:
                print("Enter a port between 1 and 65535.")
                continue

            result = port_test(host, port)
            session_results[f"Port Check - {host}:{port}"] = result
            print_dictionary(result)

        elif choice == "4":
            host = read_host()
            result = common_service_check(host)
            session_results[f"Common Service Check - {host}"] = result
            print_dictionary(result)

        elif choice == "5":
            host = read_host()
            result = smart_network_diagnosis(host)
            session_results[f"Smart Network Diagnosis - {host}"] = result
            print_dictionary(result)

        elif choice == "6":
            if not session_results:
                print("No diagnostic results available. Run a test first.")
                continue

            markdown_path, json_path = generate_reports(session_results)

            print("Markdown report saved:", markdown_path)
            print("JSON report saved:", json_path)

        elif choice == "7":
            history = list_report_history()

            if not history:
                print("No saved reports found.")
            else:
                print("\nSaved reports:")

                for report_name in history:
                    print("-", report_name)

        elif choice == "0":
            print("Thank you for using the toolkit!")
            break

        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main()