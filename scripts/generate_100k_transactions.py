"""
Synthetic 100,000-row marketplace transactions generator.
Generates data/transactions_100k.csv with columns:
  transaction_id, product_id, sales, vendor, category, quantity, transaction_date
"""

import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.config import DATA_DIR, MAX_RECORDS, PRODUCTS_PATH, TRANSACTIONS_100K_PATH
from api.vendor_routes import VENDOR_DIRECTORY
from api.logger import get_system_logger

logger = get_system_logger("shopsense.data_generator")


def generate_transactions_100k(
    num_records: int = MAX_RECORDS,
    output_path: Path = TRANSACTIONS_100K_PATH,
    seed: int = 42,
) -> Path:
    """Generates a deterministic 100,000-row transactions dataset using vectorized NumPy."""
    rng = np.random.default_rng(seed)
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if PRODUCTS_PATH.exists():
        df_prods = pd.read_csv(PRODUCTS_PATH)
        product_ids = df_prods["product_id"].to_numpy()
        prices = df_prods["price"].to_numpy(dtype=float)
        vendor_ids = df_prods["vendor_id"].to_numpy(dtype=int)
        categories = df_prods["category"].astype(str).to_numpy()
    else:
        product_ids = np.arange(101, 157)
        prices = rng.uniform(25.0, 500.0, size=len(product_ids))
        vids_pool = list(VENDOR_DIRECTORY.keys()) or [33, 34, 35, 36, 37]
        vendor_ids = rng.choice(vids_pool, size=len(product_ids))
        categories = rng.choice(
            ["Fashion & Apparel", "Consumer Electronics", "Home & Living", "Jewelry & Luxury"],
            size=len(product_ids),
        )

    vendor_name_map = {vid: info[0] for vid, info in VENDOR_DIRECTORY.items()}
    vendor_names = np.array([vendor_name_map.get(int(v), f"Vendor #{v}") for v in vendor_ids])

    # Weighted sampling to produce natural top products & top vendors
    weights = rng.dirichlet(np.ones(len(product_ids)) * 1.5)
    indices = rng.choice(len(product_ids), size=num_records, p=weights)

    quantities = rng.integers(1, 6, size=num_records)
    discount_factors = rng.uniform(0.88, 1.08, size=num_records)
    sales = np.round(prices[indices] * quantities * discount_factors, 2)

    # Spread timestamps across 365 days
    end_date = pd.Timestamp("2026-11-30")
    day_offsets = rng.integers(0, 365, size=num_records)
    dates = (end_date - pd.to_timedelta(day_offsets, unit="D")).strftime("%Y-%m-%d")

    df = pd.DataFrame({
        "transaction_id": np.arange(1, num_records + 1),
        "product_id": product_ids[indices],
        "sales": sales,
        "vendor": vendor_names[indices],
        "category": categories[indices],
        "quantity": quantities,
        "transaction_date": dates,
    })

    df.to_csv(output_path, index=False)
    logger.info(f"Generated {len(df):,} synthetic transactions at {output_path}")
    return output_path


if __name__ == "__main__":
    out = generate_transactions_100k()
    print(f"Created {out} ({MAX_RECORDS:,} rows)")

