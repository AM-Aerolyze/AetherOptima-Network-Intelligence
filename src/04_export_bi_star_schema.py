"""
================================================================================
AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
Module: src/04_export_bi_star_schema.py (Phase 5 — Power BI Star Schema Exporter)
================================================================================
DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
Exports normalized Dimension and Fact tables from data/processed/aetheroptima.db
into bi_dashboard/star_schema/ for zero-transformation Power BI Desktop import.
100% synthetic simulation data (seed=42).
================================================================================
"""

import csv
import os
import sqlite3

DB_PATH = "data/processed/aetheroptima.db"
OUT_DIR = "bi_dashboard/star_schema"

EXPORT_TARGETS = [
    ("dim_fleet", "SELECT * FROM dim_fleet"),
    ("dim_routes", "SELECT * FROM dim_routes"),
    ("dim_macro_periods", "SELECT * FROM dim_macro_periods"),
    ("fact_route_kpis_24m", "SELECT * FROM vw_route_month_kpis"),
    ("fact_seasonal_forecasts", "SELECT * FROM fact_seasonal_forecasts"),
    ("fact_optimized_network", "SELECT * FROM fact_optimized_network"),
    ("fact_risk_scenarios", "SELECT * FROM fact_risk_scenarios"),
]

def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    print("=" * 80)
    print("AetherOptima Phase 5 Complete — Power BI Star Schema Exported")
    print("=" * 80)

    for table_name, query in EXPORT_TARGETS:
        cursor.execute(query)
        cols = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        out_path = os.path.join(OUT_DIR, f"{table_name}.csv")
        with open(out_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(cols)
            writer.writerows(rows)
        print(f"  {out_path:<46} -> {len(rows):>4} rows exported")

    print("=" * 80)
    print("Status: Ready for Phase 6 (Executive Business Case, Resume & Cover Letter)")
    conn.close()

if __name__ == "__main__":
    main()
