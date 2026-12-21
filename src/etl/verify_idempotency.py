
"""
Retail Sales Data Warehouse - Idempotency Verification

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Verify that repeated ETL executions produce
    identical processed datasets and preserve raw data.
"""

import hashlib
import subprocess
import sys
import time

from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = ROOT_DIR / "data" / "raw"

PROCESSED_DIR = ROOT_DIR / "data" / "processed"

REPORT_DIR = ROOT_DIR / "reports" / "etl"

PIPELINE = ROOT_DIR / "src" / "etl" / "run_etl.py"

DATASETS = [
    "customers",
    "products",
    "stores",
    "sales",
]

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. SHA-256 CHECKSUM
# ============================================================

def calculate_checksum(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(
            lambda: file.read(65536), b""
        ):

            sha256.update(chunk)

    return sha256.hexdigest()


# ============================================================
# 3. CAPTURE FILE STATE
# ============================================================

def capture_state(directory, cleaned=False):

    state = {}

    for dataset in DATASETS:

        filename = (
            f"{dataset}_clean.csv"
            if cleaned
            else f"{dataset}.csv"
        )

        file_path = directory / filename

        if not file_path.is_file():

            raise FileNotFoundError(file_path)

        state[filename] = {
            "checksum": calculate_checksum(file_path),
            "records": len(pd.read_csv(file_path)),
        }

    return state


# ============================================================
# 4. EXECUTE ETL PIPELINE
# ============================================================

def execute_pipeline(run_number):

    print(f"\nExecuting ETL Run {run_number}...")

    start_time = time.perf_counter()

    result = subprocess.run(
        [sys.executable, str(PIPELINE)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
    )

    duration = round(
        time.perf_counter() - start_time,
        4,
    )

    if result.returncode != 0:

        print(result.stdout)
        print(result.stderr)

        raise RuntimeError(
            f"ETL Run {run_number} failed"
        )

    print(f"ETL Run {run_number}: PASS")
    print(f"Execution time: {duration} seconds")

    return duration


# ============================================================
# 5. COMPARE DATASET STATES
# ============================================================

def compare_states(
    first_state,
    second_state,
    comparison_type,
):

    results = []

    for filename, first in first_state.items():

        second = second_state[filename]

        checksum_match = (
            first["checksum"]
            == second["checksum"]
        )

        count_match = (
            first["records"]
            == second["records"]
        )

        status = (
            "PASS"
            if checksum_match and count_match
            else "FAIL"
        )

        results.append({
            "comparison_type": comparison_type,
            "dataset": filename,
            "first_records": first["records"],
            "second_records": second["records"],
            "first_sha256": first["checksum"],
            "second_sha256": second["checksum"],
            "checksum_match": checksum_match,
            "record_count_match": count_match,
            "status": status,
        })

    return results


# ============================================================
# 6. CAPTURE FINANCIAL STATE
# ============================================================

def capture_financial_state():

    sales = pd.read_csv(
        PROCESSED_DIR / "sales_clean.csv"
    )

    return {
        "sales_records": len(sales),
        "unique_transactions": int(
            sales["transaction_id"].nunique()
        ),
        "total_quantity": int(
            sales["quantity"].sum()
        ),
        "gross_sales": round(
            float(sales["gross_sales"].sum()), 2
        ),
        "total_discount": round(
            float(sales["discount"].sum()), 2
        ),
        "net_sales": round(
            float(sales["net_sales"].sum()), 2
        ),
        "duplicate_business_keys": int(
            sales.duplicated(
                subset=[
                    "transaction_id",
                    "product_id",
                ]
            ).sum()
        ),
    }


# ============================================================
# 7. MAIN VERIFICATION
# ============================================================

def main():

    print("=" * 70)
    print("ETL IDEMPOTENCY AND REPRODUCIBILITY TEST")
    print("=" * 70)

    raw_before = capture_state(RAW_DIR)

    duration_1 = execute_pipeline(1)

    processed_first = capture_state(
        PROCESSED_DIR,
        cleaned=True,
    )

    financial_first = capture_financial_state()

    duration_2 = execute_pipeline(2)

    processed_second = capture_state(
        PROCESSED_DIR,
        cleaned=True,
    )

    financial_second = capture_financial_state()

    raw_after = capture_state(RAW_DIR)

    results = compare_states(
        raw_before,
        raw_after,
        "Raw Data Integrity",
    )

    results.extend(
        compare_states(
            processed_first,
            processed_second,
            "Processed Data Idempotency",
        )
    )

    report = pd.DataFrame(results)

    report.to_csv(
        REPORT_DIR / "etl_idempotency_report.csv",
        index=False,
    )

    financial_results = []

    for metric, first_value in financial_first.items():

        second_value = financial_second[metric]

        passed = first_value == second_value

        if metric == "duplicate_business_keys":

            passed = (
                passed
                and first_value == 0
                and second_value == 0
            )

        financial_results.append({
            "metric": metric,
            "run_1": first_value,
            "run_2": second_value,
            "status": "PASS" if passed else "FAIL",
        })

    financial_report = pd.DataFrame(
        financial_results
    )

    financial_report.to_csv(
        REPORT_DIR
        / "etl_idempotency_financial_report.csv",
        index=False,
    )

    overall_pass = (
        report["status"].eq("PASS").all()
        and financial_report["status"].eq("PASS").all()
    )

    summary = {
        "pipeline_runs": 2,
        "raw_datasets_verified": 4,
        "processed_datasets_verified": 4,
        "file_comparisons_passed": int(
            report["status"].eq("PASS").sum()
        ),
        "financial_checks_passed": int(
            financial_report["status"].eq("PASS").sum()
        ),
        "run_1_duration_seconds": duration_1,
        "run_2_duration_seconds": duration_2,
        "overall_status": (
            "PASS" if overall_pass else "FAIL"
        ),
    }

    pd.DataFrame([summary]).to_csv(
        REPORT_DIR / "etl_idempotency_summary.csv",
        index=False,
    )

    print("\n" + "=" * 70)
    print("DATASET CHECKSUM VERIFICATION")
    print("=" * 70)

    print(
        report[
            [
                "comparison_type",
                "dataset",
                "checksum_match",
                "record_count_match",
                "status",
            ]
        ].to_string(index=False)
    )

    print("\n" + "=" * 70)
    print("FINANCIAL CONSISTENCY VERIFICATION")
    print("=" * 70)

    print(
        financial_report.to_string(index=False)
    )

    print("\n" + "=" * 70)
    print("FINAL IDEMPOTENCY SUMMARY")
    print("=" * 70)

    for key, value in summary.items():

        label = key.replace("_", " ").title()

        print(f"{label:<32}: {value}")

    print("=" * 70)

    return 0 if overall_pass else 1


if __name__ == "__main__":

    sys.exit(main())
