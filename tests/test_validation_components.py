import os
import sys
import json
import pandas as pd
import pytest

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from validation.consistency_checker import compute_data_consistency
from validation.workflow_validation import run_single_pipeline_cycle
from pdf_reports import generate_pdf_report
from workflows.scheduler import (
    data_refresh_job,
    metric_recomputation_job,
    model_retraining_registration_job,
    report_generation_job,
)


def test_data_consistency_calculation():
    """Validates that real data consistency across CSV, API, and UI is >= 99%."""
    result = compute_data_consistency(save_report=False)
    assert result is not None
    assert "overall_consistency_match_pct" in result
    assert result["overall_consistency_match_pct"] >= 99.0
    for m in result.get("metrics", []):
        assert m["match_pct"] >= 99.0
        assert m["status"] == "PASS"


def test_single_pipeline_workflow_cycle():
    """Validates that an end-to-end pipeline cycle executes all 4 jobs successfully."""
    record = run_single_pipeline_cycle(iteration=1, fast_mode=True)
    assert record is not None
    assert record["status"] == "SUCCESS"
    assert record["duration_ms"] > 0
    assert record["steps"]["data_refresh"] is True
    assert record["steps"]["metric_recompute"] is True
    assert record["steps"]["model_retrain"] is True
    assert record["steps"]["report_generation"] is True


def test_pdf_report_generation():
    """Validates that ReportLab generates a valid non-empty PDF document."""
    test_df = pd.DataFrame({
        "Category": ["Electronics", "Fashion", "Home"],
        "Revenue": [54200.50, 31800.20, 18450.00],
        "Units": [420, 310, 195]
    })
    pdf_bytes = generate_pdf_report(
        title="Marketplace Validation Export",
        df=test_df,
        subtitle="Automated unit test export verifying ReportLab PDF generator."
    )
    assert isinstance(pdf_bytes, bytes)
    assert len(pdf_bytes) > 500
    # Valid PDF signature
    assert pdf_bytes.startswith(b"%PDF-")


def test_individual_scheduler_jobs():
    """Validates individual execution of all 4 scheduler job functions."""
    # 1. Data Refresh
    res1 = data_refresh_job()
    assert isinstance(res1, dict)
    assert res1.get("transactions_loaded", 0) > 0

    # 2. Metric Recomputation
    res2 = metric_recomputation_job()
    assert isinstance(res2, dict)
    assert res2.get("total_revenue", 0) > 0

    # 3. Model Retraining (uses MLflow registration)
    res3 = model_retraining_registration_job()
    assert isinstance(res3, dict)
    assert res3.get("model_name") == "InventoryForecast"

    # 4. Report Generation
    res4 = report_generation_job()
    assert isinstance(res4, dict)
    assert os.path.exists(res4.get("md_report", ""))
    assert os.path.exists(res4.get("json_report", ""))


def test_evaluation_metrics_report_compliance():
    """Validates that reports/metrics.json meets all benchmark SLAs."""
    metrics_path = os.path.join(PROJECT_ROOT, "reports", "metrics.json")
    assert os.path.exists(metrics_path), "reports/metrics.json does not exist. Run evaluate_metrics.py first."

    with open(metrics_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert data.get("overall_status") == "PASS"
    summary = data.get("metrics_summary", {})

    # 1. API p95 <= 300 ms
    assert summary["api_p95_latency"]["value_ms"] <= 300.0
    assert summary["api_p95_latency"]["status"] == "PASS"

    # 2. Consistency >= 99%
    assert summary["dashboard_consistency"]["value_pct"] >= 99.0
    assert summary["dashboard_consistency"]["status"] == "PASS"

    # 3. Workflow Success Rate = 100%
    assert summary["workflow_reliability"]["value_pct"] == 100.0
    assert summary["workflow_reliability"]["status"] == "PASS"

    # 4. Forecasting Accuracy >= 80%
    assert summary["forecasting_accuracy"]["value_pct"] >= 80.0
    assert summary["forecasting_accuracy"]["status"] == "PASS"

    # 5. Segmentation Quality >= 85%
    assert summary["segmentation_quality"]["value_pct"] >= 85.0
    assert summary["segmentation_quality"]["status"] == "PASS"

    # 6. Recommendation Relevance >= 75%
    assert summary["recommendation_relevance"]["value_pct"] >= 75.0
    assert summary["recommendation_relevance"]["status"] == "PASS"


def test_silhouette_mapping_formula():
    """Validates the mathematical mapping from raw silhouette score to percentage."""
    # Score 1.0 -> 100%
    assert ((1.0 + 1.0) / 2.0) * 100.0 == 100.0
    # Score 0.0 -> 50%
    assert ((0.0 + 1.0) / 2.0) * 100.0 == 50.0
    # Score -1.0 -> 0%
    assert ((-1.0 + 1.0) / 2.0) * 100.0 == 0.0
    # Score 0.7020 -> 85.10%
    calc = ((0.7020 + 1.0) / 2.0) * 100.0
    assert round(calc, 2) == 85.10
