"""
Analytics Module — Export Utilities
Owned by: Team Member 4

Small, dependency-free helpers to turn a report dict into a
downloadable CSV or JSON payload.
"""

import csv
import io
import json


def report_to_json_bytes(report: dict) -> bytes:
    return json.dumps(report, indent=2, default=str).encode("utf-8")


def report_to_csv_bytes(report: dict) -> bytes:
    """Flattens the report's summary + chart series into a single CSV.
    Nested chart data is written as one section per block, so the file
    stays readable in Excel/Sheets instead of deeply nested JSON-in-CSV.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    writer.writerow(["RoutineX Analytics Report"])
    writer.writerow(["Period", report.get("period", "")])
    writer.writerow(["Generated At", report.get("generated_at", "")])
    writer.writerow([])

    summary = report.get("summary", {})
    writer.writerow(["-- Summary --"])
    for section, values in summary.items():
        if not isinstance(values, dict):
            continue
        for key, val in values.items():
            writer.writerow([section, key, val])
    writer.writerow([])

    def write_series_block(title, block):
        if not block or "labels" not in block:
            return
        writer.writerow([f"-- {title} --"])
        keys = [k for k in block.keys() if k != "labels"]
        writer.writerow(["date/label"] + keys)
        for i, label in enumerate(block["labels"]):
            row = [label]
            for k in keys:
                series = block[k]
                row.append(series[i] if i < len(series) else "")
            writer.writerow(row)
        writer.writerow([])

    write_series_block("Task Completion Trend", report.get("task_trend"))
    write_series_block("Category Breakdown", report.get("category_breakdown"))
    write_series_block("Wellness Trend", report.get("wellness_trend"))
    write_series_block("Study Time Breakdown", report.get("study_breakdown"))
    write_series_block("Finance Overview", report.get("finance_overview"))
    write_series_block("Habit Consistency", report.get("habit_consistency"))

    return buffer.getvalue().encode("utf-8")
