# BotCare WFM Data Warehouse & Intraday Analytics Pipeline

End-to-end **Data Engineering and Business Intelligence** solution designed to optimize intraday staffing, Service Level Agreement (SLA) compliance, and operational budget control in high-volume Contact Center operations.

---

## Executive Summary & Business Impact

In Workforce Management (WFM), relying on daily averages hides critical intraday bottlenecks and leads to overstaffing during low-volume hours or SLA breaches during demand spikes. This project implements an automated, production-style data pipeline from raw file ingestion to executive decision-making:

* **Data Quality & Resilience:** Automated Python ETL pipeline with strict schema validation and a quarantine workflow that isolates corrupted files without halting scheduled loads.
* **Dimensional Modeling (Star Schema):** Separated hourly operational granularity (`Fact_WFM_Intraday`) from daily financial budgets (`Fact_Daily_Budget`) in SQL Server to prevent budget distortion across intervals.
* **Idempotent & Transactional Loading:** T-SQL Stored Procedures wrapped in `TRY/CATCH` transactions with execution tracking (`etl_audit_log`) to prevent duplicate records on re-runs.
* **Actionable BI Insights:** Power BI semantic model with volume-weighted DAX measures that pinpoint exact bottleneck intervals and payday demand surges—enabling shift redistribution without increasing fixed payroll.

---

## End-to-End Architecture

```text
[Raw CSV / Simulated SFTP] 
        │
        ▼
[Python ETL Pipeline] ──(Schema Mismatch)──► [Quarantine Folder]
  • Pandas validation
  • PyODBC fast_executemany
        │
        ▼
[SQL Server Staging] ──► [sp_Load_WFM_Fact (TRY/CATCH)] ──► [etl_audit_log]
                                │
                                ▼
                    [Star Schema Data Warehouse]
                      • Fact_WFM_Intraday (Hourly)
                      • Fact_Daily_Budget (Daily)
                      • Dim_Queue | Dim_Calendar | Dim_Interval
                                │
                                ▼
                     [Power BI & DAX Analytics]
                      • Volume-Weighted SLA %
                      • Forecast Accuracy & Occupancy
                      • Intraday Capacity Gap Curve
