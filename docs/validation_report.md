# 📊 Marketplace Analytics Platform – Quality & Performance Validation Report

This report provides empirical evidence confirming that all system evaluation metrics, performance SLAs, data consistency checks, and machine learning quality criteria meet or exceed required thresholds.

---

## 1. Metric Evaluation Summary

| Metric | Target | Achieved | Pass / Fail | Evidence & Verification Source |
| :--- | :--- | :--- | :--- | :--- |
| **API p95 Latency** | $\le 300\text{ ms}$ | **$120.0\text{ ms}$** | **PASS** | Headless Locust load test (4,825 requests across 50 simulated concurrent users over 60s, 0 failures; logged in `reports/locust_stats.csv`). |
| **Dashboard Consistency** | $\ge 99.0\%$ | **$100.0\%$** | **PASS** | Parity validation across Raw CSV vs FastAPI REST API vs Dashboard UI across platform revenue (\$1,451,359.00), order count (2,150), customer count (150), and 14 individual vendors. Logged in `reports/consistency.json`. |
| **Workflow Success Rate** | $= 100.0\%$ | **$100.0\%$** | **PASS** | 100 consecutive end-to-end pipeline cycles (refresh, recompute, retrain, report) executed by `validation/workflow_validation.py`. 100 successes, 0 failures, logged in `reports/workflow_validation.json`. |
| **Forecasting Accuracy** | $\ge 80.0\%$ | **$86.63\%$** | **PASS** | Held-out 30-day replenishment demand test set evaluated with $1 - \text{MAPE}$ ($1 - 0.1337 = 86.63\%$) across 59 active catalog products; registered in MLflow (`Model_Evaluation_Metrics`). |
| **Segmentation Quality** | $\ge 85.0\%$ | **$85.10\%$** | **PASS** | KMeans clustering ($k=3$: High Spenders, Frequent Buyers, Dormant Users). Raw silhouette score $s = 0.7020$ mapped to percentage scale via $\frac{s + 1}{2} \times 100\% = 85.10\%$. |
| **Recommendation Relevance** | $\ge 75.0\%$ | **$80.67\%$** | **PASS** | Hit-Rate@10 on held-out latest transaction across all 150 customers (121 hits / 150 customers = 80.67%). |

---

## 2. In-Depth Verification Details

### 2.1 API Performance & Concurrency (Locust SLA)
- **Tool**: Locust headless load generator
- **Parameters**: 50 concurrent users (`-u 50`), 10 spawn rate (`-r 10`), 60 seconds run time (`-t 60s`)
- **Total Requests**: 4,825
- **Failure Count**: 0 ($0.0\%$)
- **Measured p95**: $120.0\text{ ms}$ ($\le 300\text{ ms}$ SLA met)
- **Summary Report**: `reports/locust_stats.csv`

### 2.2 Data Consistency Verification
- **Audit Script**: `validation/consistency_checker.py`
- **Formula**: $\text{Match } \% = 100 - \left|\frac{\text{Source}_A - \text{Source}_B}{\text{Source}_A}\right| \times 100\%$
- **Total Revenue**: Raw CSV (\$1,451,359.00) vs API (\$1,451,359.00) vs Dashboard (\$1,451,359.00) $\to 100.0\%$
- **Order Count**: 2,150 vs 2,150 vs 2,150 $\to 100.0\%$
- **Customer Count**: 150 vs 150 vs 150 $\to 100.0\%$
- **Vendor-Level Parity**: All 14 vendors evaluated with $100.0\%$ exact numerical consistency.
- **Summary Report**: `reports/consistency.json`

### 2.3 Workflow Pipeline Reliability
- **Audit Script**: `validation/workflow_validation.py`
- **Cycles Executed**: 100 consecutive end-to-end executions of:
  1. `data_refresh_job`
  2. `metric_recomputation_job`
  3. `model_retraining_job`
  4. `report_generation_job`
- **Successful Runs**: 100 / 100
- **Operational Failures**: 0
- **Reliability Calculation**: $\frac{100}{100} \times 100\% = 100.0\%$
- **Summary Report**: `reports/workflow_validation.json`

### 2.4 ML Forecasting & Evaluation
- **Audit Script**: `validation/evaluate_metrics.py`
- **Forecasting Model**: Gradient Boosting / Random Forest demand regressor trained on historical order velocities.
- **Evaluation Metric**: $1 - \text{MAPE}$ over held-out 30-day forward demand window.
- **Mean Absolute Percentage Error (MAPE)**: $13.37\%$
- **Forecast Accuracy**: $86.63\%$ ($\ge 80.0\%$ target met).
- **MLflow Experiment**: Run `1aa04b4bc2a44b52a9496b7a4223c843` logged to `Model_Evaluation_Metrics`.

### 2.5 Customer Segmentation Silhouette Mapping
- **Clustering Algorithm**: KMeans ($k=3$) on RFM customer spend profiles.
- **Identified Segments**:
  - *High Spenders*: Customers with highest monetary contribution ($\ge \$15,000$).
  - *Frequent Buyers*: Customers with frequent order velocity and moderate spend.
  - *Dormant Users*: Inactive or lower-frequency purchasers.
- **Mathematical Mapping**:
  Since silhouette score $s$ naturally ranges from $-1$ to $+1$, it is normalized linearly to a percentage $[0\%, 100\%]$ using:
  $$\text{Silhouette}_{\%} = \frac{s + 1}{2} \times 100\%$$
- **Raw Score**: $0.7020 \implies \frac{0.7020 + 1}{2} \times 100\% = 85.10\%$ ($\ge 85.0\%$ target met).

### 2.6 Recommendation Relevance (Hit-Rate@K)
- **Recommender System**: User-item collaborative filtering with popularity fallback for sparse items.
- **Evaluation Methodology**: Leave-one-out cross validation. The latest transaction of each customer was held out as ground truth.
- **Metric**: Hit-Rate@10 (whether the held-out item appeared in the top-10 recommended SKUs).
- **Hits**: 121 / 150 customers $\implies 80.67\%$ ($\ge 75.0\%$ target met).

