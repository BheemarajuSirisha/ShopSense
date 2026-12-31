"""
Vectorized Pandas KPI engine with load-once thread-safe caching for 100K+ transactions.
Avoids re-reading CSV files on every API request while exposing vectorized aggregations.
"""

import threading
import time
from typing import Any, Dict, List, Optional
import pandas as pd

from backend.config import (
    MAX_RECORDS,
    PRODUCTS_PATH,
    TRANSACTIONS_100K_PATH,
    TRANSACTIONS_PATH,
)
from api.logger import get_system_logger

logger = get_system_logger("shopsense.vectorized_kpis")


def compute_vectorized_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Computes platform-wide executive KPIs using vectorized pandas operations.
    Supports both 100K schema ('sales', 'vendor') and standard schema ('amount', 'vendor_id').
    """
    if df is None or df.empty:
        return {
            "revenue": 0.0,
            "average_sales": 0.0,
            "top_vendor": "N/A",
            "top_vendor_revenue": 0.0,
            "transaction_count": 0,
        }

    sales_col = "sales" if "sales" in df.columns else "amount"
    vendor_col = "vendor" if "vendor" in df.columns else "vendor_id"

    sales_series = pd.to_numeric(df[sales_col], errors="coerce").fillna(0.0)
    total_revenue = float(sales_series.sum())
    average_sales = float(sales_series.mean())
    tx_count = int(len(df))

    vendor_totals = df.groupby(vendor_col, sort=False)[sales_col].sum()
    if vendor_totals.empty:
        top_vendor = "N/A"
        top_vendor_revenue = 0.0
    else:
        top_vendor_key = vendor_totals.idxmax()
        top_vendor = (
            f"Vendor #{top_vendor_key}"
            if vendor_col == "vendor_id"
            else str(top_vendor_key)
        )
        top_vendor_revenue = float(vendor_totals.loc[top_vendor_key])

    return {
        "revenue": round(total_revenue, 2),
        "average_sales": round(average_sales, 2),
        "top_vendor": top_vendor,
        "top_vendor_revenue": round(top_vendor_revenue, 2),
        "transaction_count": tx_count,
    }


def compute_vendor_performance_vectorized(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Returns vectorized vendor breakdown sorted by descending revenue."""
    if df is None or df.empty:
        return []

    sales_col = "sales" if "sales" in df.columns else "amount"
    vendor_col = "vendor" if "vendor" in df.columns else "vendor_id"

    grouped = (
        df.groupby(vendor_col, as_index=False)[sales_col]
        .agg(total_revenue="sum", orders="count", average_order_value="mean")
        .sort_values("total_revenue", ascending=False)
    )
    total_rev = float(grouped["total_revenue"].sum()) or 1.0
    grouped["revenue_share_pct"] = (grouped["total_revenue"] / total_rev) * 100.0
    grouped["total_revenue"] = grouped["total_revenue"].round(2)
    grouped["average_order_value"] = grouped["average_order_value"].round(2)
    grouped["revenue_share_pct"] = grouped["revenue_share_pct"].round(2)
    grouped = grouped.rename(columns={vendor_col: "vendor"})
    grouped["vendor"] = grouped["vendor"].astype(str)
    return grouped.to_dict(orient="records")


def compute_sales_trend_vectorized(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Returns vectorized monthly sales trend ordered chronologically."""
    if df is None or df.empty or "transaction_date" not in df.columns:
        return []

    sales_col = "sales" if "sales" in df.columns else "amount"
    dates = pd.to_datetime(df["transaction_date"], errors="coerce")
    valid_mask = dates.notna()
    if not valid_mask.any():
        return []

    temp = pd.DataFrame({
        "month": dates[valid_mask].dt.to_period("M").astype(str),
        "sales": pd.to_numeric(df.loc[valid_mask, sales_col], errors="coerce").fillna(0.0),
    })
    trend = (
        temp.groupby("month", as_index=False)["sales"]
        .agg(revenue="sum", transactions="count")
        .sort_values("month")
    )
    trend["revenue"] = trend["revenue"].round(2)
    return trend.to_dict(orient="records")


def compute_top_products_vectorized(
    df: pd.DataFrame,
    df_products: Optional[pd.DataFrame] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """Returns top products ranked by total sales revenue using vectorized groupby."""
    if df is None or df.empty:
        return []

    sales_col = "sales" if "sales" in df.columns else "amount"
    qty_col = "quantity" if "quantity" in df.columns else None

    agg_spec = {"total_revenue": (sales_col, "sum"), "orders": (sales_col, "count")}
    if qty_col:
        agg_spec["units_sold"] = (qty_col, "sum")

    top_df = (
        df.groupby("product_id", as_index=False)
        .agg(**agg_spec)
        .sort_values("total_revenue", ascending=False)
        .head(limit)
    )
    top_df["total_revenue"] = top_df["total_revenue"].round(2)

    if df_products is not None and not df_products.empty and "product_name" in df_products.columns:
        cols = [c for c in ["product_id", "product_name", "category"] if c in df_products.columns]
        top_df = top_df.merge(df_products[cols].drop_duplicates("product_id"), on="product_id", how="left")
        top_df["product_name"] = top_df["product_name"].fillna("Product #" + top_df["product_id"].astype(str))
    else:
        top_df["product_name"] = "Product #" + top_df["product_id"].astype(str)

    if "units_sold" not in top_df.columns:
        top_df["units_sold"] = top_df["orders"]

    return top_df.to_dict(orient="records")


class ExecutiveKpiCache:
    """Singleton thread-safe cache storing 100K dataset and precomputed KPIs in memory."""

    def __init__(self):
        self._lock = threading.Lock()
        self.is_loaded = False
        self.dataset_path: str = ""
        self.load_time_ms: float = 0.0
        self.compute_time_ms: float = 0.0
        self.df_transactions_100k: pd.DataFrame = pd.DataFrame()
        self.df_products: pd.DataFrame = pd.DataFrame()
        self.kpis: Dict[str, Any] = {}
        self.vendor_performance: List[Dict[str, Any]] = []
        self.sales_trend: List[Dict[str, Any]] = []
        self.top_products: List[Dict[str, Any]] = []

    def load(self, force: bool = False) -> None:
        with self._lock:
            if self.is_loaded and not force:
                return

            t0 = time.perf_counter()
            source_path = (
                TRANSACTIONS_100K_PATH
                if TRANSACTIONS_100K_PATH.exists()
                else TRANSACTIONS_PATH
            )
            if not source_path.exists():
                logger.warning("No transactions dataset found for 100K KPI cache.")
                self.is_loaded = True
                return

            df = pd.read_csv(source_path)
            if len(df) > MAX_RECORDS:
                df = df.head(MAX_RECORDS)
            self.df_transactions_100k = df
            self.dataset_path = str(source_path)

            if PRODUCTS_PATH.exists():
                self.df_products = pd.read_csv(PRODUCTS_PATH)

            t1 = time.perf_counter()
            self.kpis = compute_vectorized_kpis(df)
            self.vendor_performance = compute_vendor_performance_vectorized(df)
            self.sales_trend = compute_sales_trend_vectorized(df)
            self.top_products = compute_top_products_vectorized(df, self.df_products, limit=15)
            t2 = time.perf_counter()

            self.load_time_ms = round((t1 - t0) * 1000.0, 2)
            self.compute_time_ms = round((t2 - t1) * 1000.0, 2)
            self.is_loaded = True
            logger.info(
                f"Cached {len(df):,} rows from {source_path.name} "
                f"(load={self.load_time_ms}ms, kpi_compute={self.compute_time_ms}ms)"
            )

    def ensure_loaded(self) -> None:
        if not self.is_loaded:
            self.load()


kpi_cache = ExecutiveKpiCache()

