"""Create text reports from collected diagnostic results."""

from datetime import datetime
from pathlib import Path


REPORTS_DIRECTORY = Path(__file__).parent / "reports"


def generate_report(results):
    """Save diagnostic results in a timestamped UTF-8 text file."""
    REPORTS_DIRECTORY.mkdir(exist_ok=True)

    filename = datetime.now().strftime("IT_Report_%Y%m%d_%H%M%S.txt")
    filepath = REPORTS_DIRECTORY / filename

    with filepath.open("w", encoding="utf-8") as report_file:
        report_file.write("=" * 50 + "\n")
        report_file.write("IT SUPPORT DIAGNOSTIC REPORT\n")
        report_file.write("=" * 50 + "\n\n")

        for category, result in results.items():
            report_file.write(f"{category}\n")
            report_file.write("-" * 40 + "\n")

            if isinstance(result, dict):
                for key, value in result.items():
                    report_file.write(f"{key}: {value}\n")
            else:
                report_file.write(f"{result}\n")

            report_file.write("\n")

    return filepath