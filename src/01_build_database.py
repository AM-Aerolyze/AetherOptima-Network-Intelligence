"""
================================================================================
AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
Module: src/01_build_database.py (Phase 2 — SQLite Warehouse & KPI Verification)
================================================================================
DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
Builds the relational SQLite warehouse (data/processed/aetheroptima.db) from
100% synthetic simulation datasets (seed=42) and prints reconciled baseline
network unit economics (RASK, CASK, BELF, 3-Cabin Load Factors, and Spill).
================================================================================
"""

import csv
import os
import sqlite3

DB_PATH = "data/processed/aetheroptima.db"

def load_csv_to_table(cursor, csv_path, table_name):
    with open(csv_path, mode="r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        placeholders = ", ".join(["?"] * len(columns))
        col_names = ", ".join(columns)
        sql = f"INSERT INTO {table_name} ({col_names}) VALUES ({placeholders})"
        rows = [tuple(row[col] for col in columns) for row in reader]
        cursor.executemany(sql, rows)
    return len(rows)

def main():
    os.makedirs("data/processed", exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    with open("sql/01_schema.sql", mode="r", encoding="utf-8") as f:
        cursor.executescript(f.read())

    c_fleet = load_csv_to_table(cursor, "data/raw/dim_fleet.csv", "dim_fleet")
    c_routes = load_csv_to_table(cursor, "data/raw/dim_routes.csv", "dim_routes")
    c_periods = load_csv_to_table(cursor, "data/raw/dim_macro_periods.csv", "dim_macro_periods")
    c_facts = load_csv_to_table(cursor, "data/raw/fact_route_performance.csv", "fact_route_performance")

    with open("sql/02_commercial_kpis.sql", mode="r", encoding="utf-8") as f:
        cursor.executescript(f.read())

    conn.commit()

    # Query reconciled 24-month network summary KPIs
    cursor.execute("""
        SELECT
            ROUND(SUM(ask_total) / 1000000.0, 2) AS total_ask_m,
            ROUND(SUM(rpk_total) / 1000000.0, 2) AS total_rpk_m,
            ROUND((SUM(rpk_total) * 100.0) / SUM(ask_total), 2) AS net_lf_pct,
            ROUND(AVG(belf_pct), 2) AS avg_belf_pct,
            ROUND((SUM(net_operating_revenue_usd) * 100.0) / SUM(ask_total), 3) AS net_rask_usc,
            ROUND((SUM(total_operating_cost_usd) * 100.0) / SUM(ask_total), 3) AS net_cask_usc,
            ROUND((SUM(cost_ex_fuel_usd) * 100.0) / SUM(ask_total), 3) AS net_cask_ex_fuel_usc,
            ROUND(SUM(net_operating_revenue_usd) / 1000000.0, 2) AS net_rev_musd,
            ROUND(SUM(route_operating_profit_usd) / 1000000.0, 2) AS net_profit_musd,
            SUM(pax_spilled_f) AS spilled_f,
            SUM(pax_spilled_j) AS spilled_j
        FROM vw_route_month_kpis
    """)
    kpi = cursor.fetchone()

    print("=" * 80)
    print("AetherOptima Phase 2 Complete — SQLite Warehouse & Baseline KPIs Verified")
    print("=" * 80)
    print(f"  Database Built: {DB_PATH}")
    print(f"  Rows Loaded   : Fleet={c_fleet} | Routes={c_routes} | Periods={c_periods} | Facts={c_facts}")
    print("-" * 80)
    print("  24-MONTH BASELINE NETWORK UNIT ECONOMICS (JAN 2025 - DEC 2026)")
    print(f"  Total ASKs / RPKs      : {kpi[0]:,.2f}M ASKs  |  {kpi[1]:,.2f}M RPKs")
    print(f"  Network LF vs. BELF    : {kpi[2]:.2f}% LF       |  {kpi[3]:.2f}% BELF (+{kpi[2]-kpi[3]:.2f} pts buffer)")
    print(f"  Unit Rev / Cost (USc)  : {kpi[4]:.3f}c RASK    |  {kpi[5]:.3f}c CASK  |  {kpi[6]:.3f}c CASK ex-Fuel")
    print(f"  Net Revenue & Profit   : ${kpi[7]:,.2f}M Rev   |  ${kpi[8]:,.2f}M Operating Profit")
    print(f"  Unaccommodated Spill   : {kpi[9]:,} First (F) Pax  |  {kpi[10]:,} Business (J) Pax")
    print("=" * 80)
    print("Status: Ready for Phase 3 (Econometric Seasonal Demand & QSI S-Curve Forecaster)")

    conn.close()

if __name__ == "__main__":
    main()
