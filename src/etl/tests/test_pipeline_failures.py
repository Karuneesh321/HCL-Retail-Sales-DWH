"""
ETL Pipeline Reliability Regression Tests

Project: HCL Model Hackathon - Day 01
Author: Deekshith R
"""

import sys
from pathlib import Path

import pandas as pd
import pytest


ETL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ETL_DIR))

import run_etl as pipeline


@pytest.fixture
def isolated_pipeline(tmp_path, monkeypatch):

    report_dir = tmp_path / "reports"
    raw_dir = tmp_path / "raw"

    report_dir.mkdir()
    raw_dir.mkdir()

    monkeypatch.setattr(
        pipeline, "REPORT_DIR", report_dir
    )

    monkeypatch.setattr(
        pipeline, "RAW_DIR", raw_dir
    )

    # Simulate reports from a previous successful run.
    for name in pipeline.PIPELINE_REPORTS:

        pd.DataFrame([
            {"status": "PASS", "run_id": "old-run"}
        ]).to_csv(
            report_dir / name,
            index=False,
        )

    return report_dir


def read_summary(report_dir):

    return pd.read_csv(
        report_dir / "etl_execution_summary.csv"
    ).iloc[0]


def assert_no_stale_reconciliation(report_dir):

    for name in pipeline.RECONCILIATION_REPORTS:
        assert not (report_dir / name).exists()


def test_missing_input_invalidates_old_reports(
    isolated_pipeline,
):

    exit_code = pipeline.main()

    summary = read_summary(isolated_pipeline)

    assert exit_code == 1
    assert summary["pipeline_status"] == "FAIL"
    assert summary["failed_stage"] == "Input Verification"
    assert summary["executed_stages"] == 0
    assert summary["run_id"] != "old-run"
    assert "Missing input dataset" in summary["error_message"]

    assert_no_stale_reconciliation(isolated_pipeline)


def test_stage_failure_stops_pipeline(
    isolated_pipeline,
    monkeypatch,
):

    monkeypatch.setattr(
        pipeline, "verify_inputs", lambda: None
    )

    executed = []

    def failing_stage(stage_name, script_name):

        executed.append(stage_name)

        return {
            "stage": stage_name,
            "script": script_name,
            "status": "FAIL",
            "duration_seconds": 0.01,
            "return_code": 1,
        }

    monkeypatch.setattr(
        pipeline, "execute_stage", failing_stage
    )

    exit_code = pipeline.main()

    summary = read_summary(isolated_pipeline)

    assert exit_code == 1
    assert summary["pipeline_status"] == "FAIL"
    assert summary["failed_stage"] == "Data Profiling"
    assert summary["failed_stages"] == 1
    assert len(executed) == 1

    assert_no_stale_reconciliation(isolated_pipeline)


def test_running_status_visible_during_execution(
    isolated_pipeline,
    monkeypatch,
):

    def inspect_running_status():

        summary = read_summary(isolated_pipeline)

        assert summary["pipeline_status"] == "RUNNING"
        assert summary["run_id"] != "old-run"

        assert_no_stale_reconciliation(
            isolated_pipeline
        )

        raise RuntimeError("Simulated interruption")

    monkeypatch.setattr(
        pipeline,
        "verify_inputs",
        inspect_running_status,
    )

    exit_code = pipeline.main()

    summary = read_summary(isolated_pipeline)

    assert exit_code == 1
    assert summary["pipeline_status"] == "FAIL"
    assert summary["error_message"] == "Simulated interruption"


def test_financial_failure_removes_partial_reports(
    isolated_pipeline,
    monkeypatch,
):

    monkeypatch.setattr(
        pipeline, "verify_inputs", lambda: None
    )

    def successful_stage(stage_name, script_name):

        return {
            "stage": stage_name,
            "script": script_name,
            "status": "PASS",
            "duration_seconds": 0.01,
            "return_code": 0,
        }

    monkeypatch.setattr(
        pipeline, "execute_stage", successful_stage
    )

    def record_reconciliation():

        report = pd.DataFrame([
            {"status": "PASS"}
        ])

        report.to_csv(
            isolated_pipeline
            / "etl_record_reconciliation.csv",
            index=False,
        )

        return report

    monkeypatch.setattr(
        pipeline,
        "verify_outputs",
        record_reconciliation,
    )

    def failing_financial_reconciliation():

        pd.DataFrame([
            {"status": "FAIL"}
        ]).to_csv(
            isolated_pipeline
            / "etl_financial_reconciliation.csv",
            index=False,
        )

        raise ValueError(
            "Financial reconciliation failed"
        )

    monkeypatch.setattr(
        pipeline,
        "verify_financial_totals",
        failing_financial_reconciliation,
    )

    exit_code = pipeline.main()

    summary = read_summary(isolated_pipeline)

    assert exit_code == 1
    assert summary["pipeline_status"] == "FAIL"
    assert summary["passed_stages"] == 5
    assert summary["failed_stage"] == "Financial Reconciliation"

    assert_no_stale_reconciliation(isolated_pipeline)


def test_stage_exception_records_failure(
    isolated_pipeline,
    monkeypatch,
):

    monkeypatch.setattr(
        pipeline, "verify_inputs", lambda: None
    )

    def missing_script(stage_name, script_name):

        raise FileNotFoundError(
            "Simulated missing ETL script"
        )

    monkeypatch.setattr(
        pipeline, "execute_stage", missing_script
    )

    exit_code = pipeline.main()

    summary = read_summary(isolated_pipeline)

    assert exit_code == 1
    assert summary["pipeline_status"] == "FAIL"
    assert summary["failed_stage"] == "Data Profiling"
    assert "Simulated missing ETL script" in summary["error_message"]

    assert_no_stale_reconciliation(isolated_pipeline)
