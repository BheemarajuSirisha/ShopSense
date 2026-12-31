# 📋 ShopSense User Acceptance Testing (UAT) Report Template

> **Instructions:** This is an official UAT template. Conduct live testing sessions with stakeholders/testers and fill in **actual observed results** and **survey scores** below. Do **not** leave estimated or placeholder scores in a signed-off report.

---

## 1. Test Session Metadata
- **Application Name:** ShopSense – Marketplace Analytics Platform (`v1.0.0`)
- **Test Environment:** `[Local / Docker / Staging URL]`
- **UAT Period:** `[Start Date] – [End Date]`
- **Total Participants / Testers:** `[Count]`
- **Target Satisfaction Threshold:** $\ge 85.0\%$

---

## 2. Functional Test Cases Checklist

| Test ID | Module | Test Scenario | Expected Outcome | Actual Outcome | Pass / Fail | Tested By |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **UAT-01** | Executive API | Query `GET /executive` against 100K dataset | Returns computed `revenue`, `average_sales`, `top_vendor`, `transaction_count >= 100000` within latency limits | `[Record observed response & ms]` | `[Pass/Fail]` | `[Name]` |
| **UAT-02** | Admin API | Query `GET /system-status` | Live health checks verify API, models, MLflow, dashboard, and docs without hardcoded `"OK"` | `[Record observed status]` | `[Pass/Fail]` | `[Name]` |
| **UAT-03** | Executive Dashboard | Open `streamlit run dashboard/executive_dashboard.py` | Displays KPI metrics and interactive Plotly charts (`st.plotly_chart`) without console/UI errors | `[Record observations]` | `[Pass/Fail]` | `[Name]` |
| **UAT-04** | Advanced BI | Inspect Vendor Performance, Sales Trends, Top Products charts | All 3 Plotly visualizations render dynamically from cached 100K data | `[Record observations]` | `[Pass/Fail]` | `[Name]` |
| **UAT-05** | Forecasting | Request 30-day forecast (`/api/inventory/forecast?horizon_days=30`) | Returns 30 forward forecast points and model metrics | `[Record output length]` | `[Pass/Fail]` | `[Name]` |
| **UAT-06** | Recommendations | Request recommendations (`/recommend/1`) | Returns non-empty personalized product list | `[Record item count]` | `[Pass/Fail]` | `[Name]` |
| **UAT-07** | Admin Portal | Verify MAE monitor & load test widget on Admin tab | Shows real computed MAE (`Model Healthy` / `Retraining Required`) and measured Locust telemetry (if run) | `[Record MAE & status]` | `[Pass/Fail]` | `[Name]` |

---

## 3. Stakeholder Satisfaction Survey Summary

*(Collect ratings on a 1–5 Likert scale from participating users after hands-on testing, then compute real averages.)*

| Evaluation Dimension | Respondent 1 | Respondent 2 | Respondent 3 | Average Score (1–5) | Satisfaction (%) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Ease of Navigation & UI Clarity** | `[1-5]` | `[1-5]` | `[1-5]` | `[TBD]` | `[____%]` |
| **Dashboard Speed & Responsiveness** | `[1-5]` | `[1-5]` | `[1-5]` | `[TBD]` | `[____%]` |
| **Accuracy of Analytics & KPIs** | `[1-5]` | `[1-5]` | `[1-5]` | `[TBD]` | `[____%]` |
| **Usefulness of Forecasting & Recommendations** | `[1-5]` | `[1-5]` | `[1-5]` | `[TBD]` | `[____%]` |
| **Documentation & Operational Readiness** | `[1-5]` | `[1-5]` | `[1-5]` | `[TBD]` | `[____%]` |
| **Overall UAT Satisfaction Score** | — | — | — | **`[TBD]`** | **`[____%]`** |

---

## 4. Defects / Feedback Log

| Issue ID | Severity | Description | Resolution / Action Owner | Status |
| :--- | :--- | :--- | :--- | :--- |
| `[DEF-01]` | `[Low/Med/High]` | `[Describe tester feedback]` | `[Assigned Owner]` | `[Open/Resolved]` |

---

## 5. Final Sign-Off

- **Overall Verdict:** `[Pending Survey / Approved / Conditional Approval]`
- **QA / Lead Tester Signature:** `_________________________` **Date:** `__________`
- **Project Owner / Mentor Signature:** `_________________________` **Date:** `__________`

