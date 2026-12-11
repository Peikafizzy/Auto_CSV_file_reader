import csv
import json
import signal
import subprocess
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAIN_FILE = PROJECT_ROOT / "main.py"

LOG_DIR = PROJECT_ROOT / "logs"
JSON_REPORT_DIR = LOG_DIR / "collection" / "json"
CSV_REPORT_DIR = LOG_DIR / "collection" / "csv"

STARTUP_TIMEOUT = 120


def test_application_runs_and_generates_its_own_outputs():
    """
    Launch the real application using its existing configuration.
    Wait for one collection cycle to generate its own reports.
    """

    previous_json = set(JSON_REPORT_DIR.glob("*.json"))
    previous_csv = set(CSV_REPORT_DIR.glob("*.csv"))

    start_time = time.time()

    process = subprocess.Popen(
        [sys.executable, str(MAIN_FILE)],
        cwd=PROJECT_ROOT,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    try:
        deadline = time.time() + STARTUP_TIMEOUT
        new_json = []

        while time.time() < deadline:
            if process.poll() is not None:
                raise AssertionError(
                    f"Application exited unexpectedly. "
                    f"Exit code: {process.returncode}"
                )

            current_json = set(JSON_REPORT_DIR.glob("*.json"))
            new_json = list(current_json - previous_json)

            if new_json:
                break

            time.sleep(1)

        assert new_json, (
            f"No new JSON collection report was generated "
            f"within {STARTUP_TIMEOUT} seconds."
        )

        # Stop the application's periodic loop after its first report.
        process.send_signal(signal.CTRL_BREAK_EVENT)
        process.wait(timeout=15)

    finally:
        if process.poll() is None:
            process.kill()
            process.wait()

    # Verify the application-generated JSON report.
    report_path = new_json[0]

    with report_path.open("r", encoding="utf-8") as file:
        report = json.load(file)

    assert report["application"] == "AlarmAutomation"
    assert "started_at" in report
    assert "finished_at" in report
    assert "machines" in report

    # Verify that the application generated a CSV report.
    current_csv = set(CSV_REPORT_DIR.glob("*.csv"))
    new_csv = current_csv - previous_csv

    assert new_csv, "No new CSV collection report was generated."

    # Verify that the application's own logging ran.
    log_files = [
        path for path in LOG_DIR.rglob("*.log")
        if path.stat().st_mtime >= start_time
    ]

    assert log_files, "No application log was updated."