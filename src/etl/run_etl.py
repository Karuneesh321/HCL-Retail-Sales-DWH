
"""
Retail Sales Data Warehouse - Integrated ETL Pipeline

Project: HCL Model Hackathon - Day 01
Author: Deekshith R

Purpose:
    Automate the complete retail data profiling,
    cleaning, transformation and reconciliation workflow.
"""

import logging
import subprocess
import sys
import time
from uuid import uuid4

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

ROOT_DIR = Path(__file__).resolve().parents[2]

ETL_DIR = ROOT_DIR / "src" / "etl"
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORT_DIR = ROOT_DIR / "reports" / "etl"

DATASETS = [
    "customers",
    "products",
    "stores",
    "sales",
]

PIPELINE_STAGES = [
    ("Data Profiling", "explore_data.py"),
    ("Customer Cleaning", "clean_customers.py"),
    ("Product Cleaning", "clean_products.py"),
    ("Store Cleaning", "clean_stores.py"),
    ("Sales Cleaning", "clean_sales.py"),
]

REPORT_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(
            REPORT_DIR / "etl_pipeline.log",
            mode="w",
            encoding="utf-8",
        ),
    ],
)

logger = logging.getLogger(__name__)


# ============================================================
# 2. VERIFY INPUT DATASETS
# ============================================================

def verify_inputs():

    for dataset in DATASETS:

        file_path = RAW_DIR / f"{dataset}.csv"

        if not file_path.is_file():
            raise FileNotFoundError(
                f"Missing input dataset: {file_path}"
            )

        if file_path.stat().st_size == 0:
            raise ValueError(
                f"Empty input dataset: {file_path}"
            )

        logger.info(
            "Input verified: %s",
            file_path.name,
        )


# ============================================================
# 3. EXECUTE INDIVIDUAL PIPELINE STAGE
# ============================================================

def execute_stage(stage_name, script_name):

    script_path = ETL_DIR / script_name

    start_time = time.perf_counter()

    logger.info("Starting stage: %s", stage_name)

    if not script_path.is_file():
        raise FileNotFoundError(script_path)

    result = subprocess.run(
        [sys.executable, str(script_path)],
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
    )

    if result.stdout:
        logger.info("\n%s", result.stdout.strip())

    if result.stderr:
        logger.log(
            logging.ERROR if result.returncode else logging.INFO,
            "\n%s",
            result.stderr.strip(),
        )

    duration = round(
        time.perf_counter() - start_time,
        4,
    )

    status = (
        "PASS"
        if result.returncode == 0
        else "FAIL"
    )

    logger.info(
        "%s | %s | %.4f seconds",
        stage_name,
        status,
        duration,
    )

    return {
        "stage": stage_name,
        "script": script_name,
        "status": status,
        "duration_seconds": duration,
        "return_code": result.returncode,
    }


# ============================================================
# 4. VERIFY PROCESSED DATASETS
# ============================================================

def verify_outputs():

    reconciliation = []

    summary_names = {
        "customers": "customer",
        "products": "product",
        "stores": "store",
        "sales": "sales",
    }

    for dataset in DATASETS:

        raw_file = RAW_DIR / f"{dataset}.csv"

        clean_file = (
            PROCESSED_DIR / f"{dataset}_clean.csv"
        )

        summary_file = (
            REPORT_DIR
            / f"{summary_names[dataset]}_cleaning_summary.csv"
        )

        if not clean_file.is_file():
            raise FileNotFoundError(clean_file)

        if not summary_file.is_file():
            raise FileNotFoundError(summary_file)

        raw_df = pd.read_csv(raw_file)

        clean_df = pd.read_csv(clean_file)

        summary = pd.read_csv(
            summary_file
        ).iloc[0]

        raw_count = len(raw_df)

        clean_count = len(clean_df)

        duplicates = int(
            summary["removed_exact_duplicates"]
        )

        rejected = int(
            summary["rejected_records"]
        )

        reconciled = (
            raw_count
            == clean_count + duplicates + rejected
            and raw_count == int(summary["raw_records"])
            and clean_count == int(summary["clean_records"])
        )

        reconciliation.append({
            "dataset": dataset,
            "raw_records": raw_count,
            "clean_records": clean_count,
            "duplicates_removed": duplicates,
            "rejected_records": rejected,
            "retention_percent": round(
                clean_count / raw_count * 100,
                2,
            ) if raw_count else 0,
            "status": (
                "PASS" if reconciled else "FAIL"
            ),
        })

    reconciliation_df = pd.DataFrame(
        reconciliation
    )

    reconciliation_df.to_csv(
        REPORT_DIR / "etl_record_reconciliation.csv",
        index=False,
    )

    if not (
        reconciliation_df["status"] == "PASS"
    ).all():
        raise ValueError(
            "Dataset reconciliation failed"
        )

    return reconciliation_df


# ============================================================
# 5. VERIFY FINANCIAL TOTALS
# ============================================================

def verify_financial_totals():

    sales = pd.read_csv(
        PROCESSED_DIR / "sales_clean.csv"
    )

    summary = pd.read_csv(
        REPORT_DIR / "sales_cleaning_summary.csv"
    ).iloc[0]

    gross = round(
        float(sales["gross_sales"].sum()),
        2,
    )

    discount = round(
        float(sales["discount"].sum()),
        2,
    )

    net = round(
        float(sales["net_sales"].sum()),
        2,
    )

    expected_net = round(
        gross - discount,
        2,
    )

    checks = {
        "gross_sales": gross,
        "total_discount": discount,
        "net_sales": net,
        "expected_net_sales": expected_net,
        "unique_transactions": int(
            sales["transaction_id"].nunique()
        ),
        "total_quantity": int(
            sales["quantity"].sum()
        ),
    }

    valid = (
        abs(net - expected_net) < 0.005
        and abs(gross - float(
            summary["total_gross_sales"]
        )) < 0.005
        and abs(discount - float(
            summary["total_discount"]
        )) < 0.005
        and abs(net - float(
            summary["total_net_sales"]
        )) < 0.005
    )

    checks["status"] = (
        "PASS" if valid else "FAIL"
    )

    pd.DataFrame([checks]).to_csv(
        REPORT_DIR / "etl_financial_reconciliation.csv",
        index=False,
    )

    if not valid:
        raise ValueError(
            "Financial reconciliation failed"
        )

    return checks


# ============================================================
# 6. MAIN PIPELINE
# ============================================================

RECONCILIATION_REPORTS = [
    "etl_record_reconciliation.csv",
    "etl_financial_reconciliation.csv",
]

PIPELINE_REPORTS = [
    *RECONCILIATION_REPORTS,
    "etl_stage_execution_report.csv",
    "etl_execution_summary.csv",
]


def invalidate_reports(report_names):
    """Remove outdated pipeline-generated reports."""

    for name in report_names:
        report_path = REPORT_DIR / name
        report_path.unlink(missing_ok=True)


def write_execution_summary(summary):
    """Publish the execution summary using atomic replacement."""

    target = REPORT_DIR / "etl_execution_summary.csv"
    temporary = REPORT_DIR / "etl_execution_summary.tmp"

    pd.DataFrame([summary]).to_csv(
        temporary,
        index=False,
    )

    temporary.replace(target)


def main():

    pipeline_start = time.perf_counter()

    started_at = datetime.now(
        timezone.utc
    ).isoformat()

    run_id = str(uuid4())

    stage_results = []

    failed_stage = "Initialization"

    pipeline_status = "FAIL"

    error_message = ""

    try:

        logger.info("=" * 65)
        logger.info("RETAIL SALES ETL PIPELINE")
        logger.info("=" * 65)

        invalidate_reports(PIPELINE_REPORTS)

        write_execution_summary({
            "run_id": run_id,
            "started_at_utc": started_at,
            "completed_at_utc": "",
            "total_stages": len(PIPELINE_STAGES),
            "executed_stages": 0,
            "passed_stages": 0,
            "failed_stages": 0,
            "duration_seconds": 0,
            "pipeline_status": "RUNNING",
            "failed_stage": "",
            "error_message": "",
        })

        failed_stage = "Input Verification"

        verify_inputs()

        for stage_name, script_name in PIPELINE_STAGES:

            failed_stage = stage_name

            result = execute_stage(
                stage_name,
                script_name,
            )

            stage_results.append(result)

            if result["status"] != "PASS":

                raise RuntimeError(
                    f"Pipeline stage failed: {stage_name}"
                )

        failed_stage = "Record Reconciliation"

        reconciliation = verify_outputs()

        failed_stage = "Financial Reconciliation"

        financial = verify_financial_totals()

        pipeline_status = "PASS"

        failed_stage = ""

        print("\n" + "=" * 65)
        print("FINAL ETL RECORD RECONCILIATION")
        print("=" * 65)

        print(
            reconciliation.to_string(index=False)
        )

        print("\n" + "=" * 65)
        print("FINAL FINANCIAL RECONCILIATION")
        print("=" * 65)

        print(
            f"Gross sales        : "
            f"INR {financial['gross_sales']:,.2f}"
        )

        print(
            f"Total discount     : "
            f"INR {financial['total_discount']:,.2f}"
        )

        print(
            f"Net sales          : "
            f"INR {financial['net_sales']:,.2f}"
        )

        print(
            f"Unique transactions: "
            f"{financial['unique_transactions']}"
        )

        print(
            f"Total quantity     : "
            f"{financial['total_quantity']}"
        )

        print("Financial status   : PASS")

    except Exception as exc:

        pipeline_status = "FAIL"

        error_message = str(exc)

        logger.exception("ETL pipeline failed")

        try:
            invalidate_reports(RECONCILIATION_REPORTS)
        except OSError as cleanup_error:
            error_message += (
                f"; Report cleanup failed: {cleanup_error}"
            )
            logger.exception("Report cleanup failed")

    finally:

        total_duration = round(
            time.perf_counter() - pipeline_start,
            4,
        )

        stage_df = pd.DataFrame(
            stage_results,
            columns=[
                "stage",
                "script",
                "status",
                "duration_seconds",
                "return_code",
            ],
        )

        stage_df.to_csv(
            REPORT_DIR / "etl_stage_execution_report.csv",
            index=False,
        )

        execution_summary = {
            "run_id": run_id,
            "started_at_utc": started_at,
            "completed_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_stages": len(PIPELINE_STAGES),
            "executed_stages": len(stage_results),
            "passed_stages": sum(
                stage["status"] == "PASS"
                for stage in stage_results
            ),
            "failed_stages": sum(
                stage["status"] == "FAIL"
                for stage in stage_results
            ),
            "duration_seconds": total_duration,
            "pipeline_status": pipeline_status,
            "failed_stage": failed_stage,
            "error_message": error_message,
        }

        write_execution_summary(execution_summary)

        print("\n" + "=" * 65)
        print("ETL PIPELINE EXECUTION SUMMARY")
        print("=" * 65)

        for key, value in execution_summary.items():

            label = key.replace("_", " ").title()

            print(f"{label:<30}: {value}")

        print("=" * 65)

        logger.info(
            "Final pipeline status: %s",
            pipeline_status,
        )

    return 0 if pipeline_status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
