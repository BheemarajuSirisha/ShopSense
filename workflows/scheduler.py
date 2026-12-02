import os
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import json
import time
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from api.cache import data_cache
from api.forecast_routes import load_forecast_model

# -------------------------------------------------------------
# Logging Configuration
# -------------------------------------------------------------
LOG_DIR = os.path.abspath("logs")
os.makedirs(LOG_DIR, exist_ok=True)
SCHEDULER_LOG_FILE = os.path.join(LOG_DIR, "scheduler.log")
JOB_HISTORY_FILE = os.path.join(LOG_DIR, "job_history.json")
JOB_STATUS_LOG = os.path.join(LOG_DIR, "job_status.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(SCHEDULER_LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("WorkflowScheduler")


# -------------------------------------------------------------
# Structured Audit & Status Logger
# -------------------------------------------------------------
def log_job_execution(job_id: str, status: str, duration_ms: float, retries: int = 0, details: Optional[Dict[str, Any]] = None, error: Optional[str] = None):
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "job_id": job_id,
        "status": status,
        "duration_ms": round(duration_ms, 2),
        "retry_count": retries,
        "details": details or {},
        "error_message": error
    }

    # Append to human-readable log
    with open(JOB_STATUS_LOG, "a", encoding="utf-8") as f:
        log_line = f"{entry['timestamp']} | JOB: {job_id:<30} | STATUS: {status:<8} | {duration_ms:>8.2f}ms | RETRIES: {retries} | ERROR: {error or 'None'}\n"
        f.write(log_line)

    # Append to JSON history
    history = []
    if os.path.exists(JOB_HISTORY_FILE):
        try:
            with open(JOB_HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []

    history.append(entry)
    with open(JOB_HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)


def robust_job_wrapper(job_func, job_id: str, max_retries: int = 2, backoff_sec: float = 1.0):
    """
    Executes a job wrapped in try/except and retry logic with exponential backoff.
    Never lets an unhandled exception crash the scheduler process.
    """
    start_time = time.perf_counter()
    retries = 0
    last_err = None

    while retries <= max_retries:
        try:
            logger.info(f"▶️ Starting job '{job_id}' (attempt {retries + 1}/{max_retries + 1})...")
            details = job_func()
            elapsed_ms = (time.perf_counter() - start_time) * 1000.0
            logger.info(f"✅ Job '{job_id}' completed successfully in {elapsed_ms:.2f}ms.")
            log_job_execution(job_id=job_id, status="SUCCESS", duration_ms=elapsed_ms, retries=retries, details=details)
            return True
        except Exception as e:
            last_err = str(e)
            retries += 1
            logger.error(f"❌ Error in job '{job_id}' on attempt {retries}: {e}", exc_info=True)
            if retries <= max_retries:
                sleep_time = backoff_sec * (2 ** (retries - 1))
                logger.info(f"⏳ Retrying job '{job_id}' in {sleep_time:.1f}s...")
                time.sleep(sleep_time)

    elapsed_ms = (time.perf_counter() - start_time) * 1000.0
    logger.critical(f"🔥 Job '{job_id}' failed after {max_retries + 1} attempts. Error: {last_err}")
    log_job_execution(job_id=job_id, status="FAILED", duration_ms=elapsed_ms, retries=max_retries, error=last_err)
    return False


# -------------------------------------------------------------
# Scheduled Job 1: Data Refresh
# -------------------------------------------------------------
def data_refresh_job():
    """Reloads raw CSV files into memory cache."""
    data_cache.refresh()
    return {
        "transactions_loaded": len(data_cache.df_transactions),
        "products_loaded": len(data_cache.df_products),
        "customers_loaded": len(data_cache.df_customers),
    }


# -------------------------------------------------------------
# Scheduled Job 2: Metric Recomputation
# -------------------------------------------------------------
def metric_recomputation_job():
    """Recalculates analytical KPIs, vendor benchmarks, and customer segments."""
    data_cache.ensure_loaded()
    rev = data_cache.revenue_summary.get("total_revenue", 0.0)
    vendors = len(data_cache.vendor_performance)
    customers = data_cache.customer_analytics.get("total_customers", 0)
    return {
        "total_revenue": rev,
        "vendors_benchmarked": vendors,
        "customers_analyzed": customers,
    }


# -------------------------------------------------------------
# Scheduled Job 3: Model Retraining & Registration
# -------------------------------------------------------------
def model_retraining_registration_job():
    """Retrains the inventory forecast model, updates MLflow, and reloads active model."""
    from track_inventory import train_and_register_inventory_model
    result = train_and_register_inventory_model()
    # Reload model in memory cache
    load_forecast_model()
    return {
        "model_name": result.get("model_name", "InventoryForecast"),
        "accuracy": result.get("metrics", {}).get("accuracy"),
        "rmse": result.get("metrics", {}).get("rmse"),
        "run_id": result.get("run_id"),
    }


# -------------------------------------------------------------
# Scheduled Job 4: Report Generation
# -------------------------------------------------------------
def report_generation_job():
    """Generates analytical executive summary reports in JSON and Markdown formats."""
    data_cache.ensure_loaded()
    reports_dir = os.path.abspath("reports")
    os.makedirs(reports_dir, exist_ok=True)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "platform": "ShopSense Marketplace Analytics Platform",
        "service": "Advanced Analytics, APIs & Reporting",
        "financial_summary": data_cache.revenue_summary,
        "top_vendors": data_cache.vendor_performance[:5],
        "customer_segments": data_cache.customer_analytics.get("segments", []),
    }

    # Save JSON report
    json_path = os.path.join(reports_dir, "marketplace_executive_summary.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Save Markdown report
    md_path = os.path.join(reports_dir, "marketplace_executive_summary.md")
    total_rev = summary["financial_summary"].get("total_revenue", 0.0)
    total_orders = summary["financial_summary"].get("total_orders", 0)
    aov = summary["financial_summary"].get("average_order_value", 0.0)
    growth = summary["financial_summary"].get("overall_growth_pct", 0.0)

    md_content = f"""# 📈 ShopSense Marketplace Executive Summary Report
*Generated on: {summary['generated_at']}*

## 💰 Key Financial KPIs
- **Total Revenue (GMV):** ${total_rev:,.2f}
- **Total Completed Orders:** {total_orders:,}
- **Average Order Value (AOV):** ${aov:,.2f}
- **Month-over-Month Growth:** {growth:+.2f}%

## 🏆 Top Performing Vendors
| Rank | Vendor ID | Revenue | Orders | AOV | Market Share |
| :--- | :--- | :--- | :--- | :--- | :--- |
"""
    for v in summary["top_vendors"]:
        md_content += f"| {v['rank']} | #{v['vendor_id']} | ${v['revenue']:,.2f} | {v['orders']} | ${v['average_order_value']:,.2f} | {v['market_share_pct']:.1f}% |\n"

    md_content += f"""
## 👥 Customer Segmentation Breakdown
| Segment | Customers | Total Spend | Avg Spend | Customer Share |
| :--- | :--- | :--- | :--- | :--- |
"""
    for s in summary["customer_segments"]:
        md_content += f"| {s['segment']} | {s['customer_count']} | ${s['total_spend']:,.2f} | ${s['avg_spend']:,.2f} | {s['pct_of_customers']:.1f}% |\n"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return {
        "json_report": json_path,
        "md_report": md_path,
        "total_revenue": total_rev
    }


# -------------------------------------------------------------
# Scheduler Factory
# -------------------------------------------------------------
def job_status_listener(event):
    """
    APScheduler event listener for executed and failed jobs.
    Logs job name, status, timestamp, duration, error to job-status log.
    """
    job_id = getattr(event, "job_id", "unknown_job")
    ts = datetime.now(timezone.utc).isoformat()
    if getattr(event, "exception", None):
        status = "FAILED"
        err_msg = str(event.exception)
    else:
        status = "SUCCESS"
        err_msg = "None"

    duration_ms = 0.0
    log_line = f"{ts} | LISTENER | JOB: {job_id:<32} | STATUS: {status:<8} | {duration_ms:>8.2f}ms | ERROR: {err_msg}\n"
    with open(JOB_STATUS_LOG, "a", encoding="utf-8") as f:
        f.write(log_line)


def create_scheduler(blocking: bool = False):
    scheduler = BlockingScheduler() if blocking else BackgroundScheduler()

    # Job 1: Data Refresh every 10 minutes
    scheduler.add_job(
        lambda: robust_job_wrapper(data_refresh_job, "data_refresh_job"),
        "interval",
        minutes=10,
        id="data_refresh_job",
        name="Data Cache Refresh",
        replace_existing=True
    )

    # Job 2: Metric Recomputation every 15 minutes
    scheduler.add_job(
        lambda: robust_job_wrapper(metric_recomputation_job, "metric_recomputation_job"),
        "interval",
        minutes=15,
        id="metric_recomputation_job",
        name="Financial Benchmark Recomputation",
        replace_existing=True
    )

    # Job 3: Daily Model Retraining (cron, hour=2)
    scheduler.add_job(
        lambda: robust_job_wrapper(model_retraining_registration_job, "model_retraining_registration_job"),
        "cron",
        hour=2,
        minute=0,
        id="model_retraining_registration_job",
        name="Daily Demand Forecast Model Retraining & Registration",
        replace_existing=True
    )

    # Job 4: Report Generation every 1 hour
    scheduler.add_job(
        lambda: robust_job_wrapper(report_generation_job, "report_generation_job"),
        "interval",
        hours=1,
        id="report_generation_job",
        name="Executive Analytical Report Generation",
        replace_existing=True
    )

    # Register listener
    scheduler.add_listener(job_status_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)

    return scheduler


def run_all_jobs_now() -> Dict[str, bool]:
    """Manually runs all scheduled jobs sequentially and returns their success status."""
    logger.info("🚀 Triggering immediate execution of all scheduled analytical jobs...")
    results = {
        "data_refresh_job": robust_job_wrapper(data_refresh_job, "data_refresh_job"),
        "metric_recomputation_job": robust_job_wrapper(metric_recomputation_job, "metric_recomputation_job"),
        "model_retraining_registration_job": robust_job_wrapper(model_retraining_registration_job, "model_retraining_registration_job"),
        "report_generation_job": robust_job_wrapper(report_generation_job, "report_generation_job"),
    }
    return results


def print_job_history_summary():
    """Reads job execution history and prints summary proving 0 failures."""
    if not os.path.exists(JOB_HISTORY_FILE):
        print("No job history found.")
        return

    with open(JOB_HISTORY_FILE, "r", encoding="utf-8") as f:
        history = json.load(f)

    total = len(history)
    successes = sum(1 for h in history if h["status"] == "SUCCESS")
    failures = sum(1 for h in history if h["status"] == "FAILED")
    success_rate = (successes / total * 100.0) if total > 0 else 100.0

    print("=" * 70)
    print("📋 APSCHEDULER WORKFLOW EXECUTION SUMMARY AUDIT")
    print("=" * 70)
    print(f"Total Recorded Job Executions: {total}")
    print(f"Successful Runs:               {successes}")
    print(f"Operational Failures:          {failures}")
    print(f"Success Rate:                  {success_rate:.2f}%")
    print("-" * 70)
    for h in history[-8:]:
        print(f"[{h['timestamp']}] {h['job_id']:<34} | {h['status']:<8} | {h['duration_ms']:>8.2f}ms")
    print("=" * 70)
    if failures == 0:
        print("✅ ACCEPTANCE CRITERION MET: Scheduled workflows complete without operational failures (0 failures).")
    else:
        print(f"❌ FAILURES DETECTED: {failures} operational failure(s) recorded.")
    print("=" * 70)


if __name__ == "__main__":
    import argparse
    import signal

    parser = argparse.ArgumentParser(description="ShopSense Analytical Workflow Scheduler")
    parser.add_argument("--run-once", action="store_true", help="Execute all jobs immediately once and exit")
    parser.add_argument("--run-now", action="store_true", help="Execute all jobs immediately once and exit")
    parser.add_argument("--summary", action="store_true", help="Print job execution history summary")
    parser.add_argument("--daemon", action="store_true", help="Start blocking background scheduler daemon")
    args = parser.parse_args()

    if args.run_once or args.run_now:
        run_all_jobs_now()
        print_job_history_summary()
    elif args.summary:
        print_job_history_summary()
    else:
        sched = create_scheduler(blocking=True)
        def handle_shutdown(signum, frame):
            logger.info("Graceful shutdown signal received. Shutting down scheduler...")
            sched.shutdown(wait=False)
            sys.exit(0)

        signal.signal(signal.SIGINT, handle_shutdown)
        try:
            logger.info("Starting scheduler daemon. Press Ctrl+C to stop.")
            sched.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Stopping scheduler daemon.")
            sched.shutdown(wait=False)
