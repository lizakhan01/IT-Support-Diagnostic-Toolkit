"""Generate Markdown and JSON diagnostic reports."""

import json
from datetime import datetime
from pathlib import Path


REPORTS_DIRECTORY = Path(__file__).parent / "reports"


def _write_markdown_section(report_file, title, value, heading_level=2):
    """Write nested dictionaries in readable Markdown."""
    report_file.write(f"{'#' * heading_level} {title}\n\n")

    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, dict):
                _write_markdown_section(
                    report_file,
                    key,
                    item,
                    heading_level + 1,
                )
            else:
                report_file.write(f"- **{key}:** {item}\n")

        report_file.write("\n")
    else:
        report_file.write(f"{value}\n\n")


def generate_reports(results):
    """Save both a Markdown report and a JSON report."""
    REPORTS_DIRECTORY.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    markdown_path = REPORTS_DIRECTORY / f"IT_Report_{timestamp}.md"
    json_path = REPORTS_DIRECTORY / f"IT_Report_{timestamp}.json"

    with markdown_path.open("w", encoding="utf-8") as report_file:
        report_file.write("# IT Support Diagnostic Report\n\n")
        report_file.write(
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        )

        for category, result in results.items():
            _write_markdown_section(report_file, category, result)

    with json_path.open("w", encoding="utf-8") as report_file:
        json.dump(results, report_file, indent=2, ensure_ascii=False)

    return markdown_path, json_path


def list_report_history():
    """Return names of reports from previous sessions."""
    if not REPORTS_DIRECTORY.exists():
        return []

    return sorted(
        (path.name for path in REPORTS_DIRECTORY.glob("IT_Report_*")),
        reverse=True,
    )