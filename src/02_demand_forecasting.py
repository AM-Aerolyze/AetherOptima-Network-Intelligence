"""
================================================================================
AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
Module: src/02_demand_forecasting.py (Phase 3 — Econometric & QSI Forecaster)
================================================================================
DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
Executes multi-factor econometric demand forecasting, cabin-segmented price
elasticity modeling (First F, Business J, Economy Y), QSI S-curve competitive
market share simulation, and out-of-sample MAPE/RMSE validation across upcoming
IATA Summer (S27) and IATA Winter (W27) scheduling seasons using 100% synthetic
simulation data (seed=42).
================================================================================
"""

import csv
import math
import os
import sqlite3
import statistics

DB_PATH = "data/processed/aetheroptima.db"
OUT_FORECAST_CSV = "data/processed/forecast_iata_seasons_s27_w27.csv"

# Cabin-segmented price elasticity of demand (standard IATA/airline empirical benchmarks)
ELASTICITY_F = -0.35   # Ultra-inelastic First Class flagship demand
ELASTICITY_J = -0.58   # Corporate-heavy Business Class demand
ELASTICITY_Y = -1.28   # Price-sensitive Economy Class leisure/VFR demand

# Macroeconomic income & trade elasticities by route lifecycle
GDP_ELASTICITY_CORP = 1.35
GDP_ELASTICITY_LEISURE = 1.15
TRADE_ELASTICITY = 0.65

def compute_qsi_share(own_weekly_freq, comp_weekly_freq, alpha=1.35):
    """Computes non-linear S-curve market share from weekly frequency ratio."""
    own_f = float(own_weekly_freq)
    comp_f = float(comp_weekly_freq)
    if own_f + comp_f <= 0:
        return 0.0
    return (own_f ** alpha) / ((own_f ** alpha) + (comp_f ** alpha))

def validate_backtest_accuracy(conn):
    """
    Performs rolling 6-month out-of-sample backtest (Jul 2026 - Dec 2026)
    comparing econometric model predictions against actual synthetic demand
    to compute Mean Absolute Percentage Error (MAPE %) and RMSE.
    """
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            f.route_id,
            r.region,
            r.lifecycle_stage,
            r.corporate_mix_share,
            m.period_id,
            m.month,
            m.uae_nonoil_gdp_pct,
            m.global_trade_index,
            m.avg_fare_index,
            (f.unconstrained_demand_f + f.unconstrained_demand_j + f.unconstrained_demand_y) AS actual_total_demand
        FROM fact_route_performance f
        JOIN dim_routes r ON f.route_id = r.route_id
        JOIN dim_macro_periods m ON f.period_id = m.period_id
        ORDER BY f.route_id, m.period_id
    """)
    rows = cursor.fetchall()

    # Group by route_id
    route_series = {}
    for row in rows:
        route_series.setdefault(row[0], []).append(row)

    abs_pct_errors = []
    squared_errors = []

    for route_id, series in route_series.items():
        # Train baseline on first 18 months (2025-01 to 2026-06), test on last 6 months (2026-07 to 2026-12)
        train = series[:18]
        test = series[18:]

        # Compute seasonal month-of-year baseline index from training window
        train_mean = statistics.mean([x[9] for x in train])
        month_indices = {}
        for x in train:
            month_indices.setdefault(x[5], []).append(x[9] / train_mean)
        month_factor = {m: statistics.mean(vals) for m, vals in month_indices.items()}

        base_gdp = statistics.mean([x[6] for x in train])
        base_trade = statistics.mean([x[7] for x in train])
        base_fare = statistics.mean([x[8] for x in train])

        for obs in test:
            m_num = obs[5]
            gdp_val = obs[6]
            trade_val = obs[7]
            fare_val = obs[8]
            actual_dem = obs[9]
            corp_share = obs[3]

            s_idx = month_factor.get(m_num, 1.0)
            gdp_growth_diff = (gdp_val - base_gdp) / 100.0
            trade_growth_diff = (trade_val - base_trade) / base_trade
            fare_pct_change = (fare_val - base_fare) / base_fare

            blended_gdp_elas = (corp_share * GDP_ELASTICITY_CORP) + ((1.0 - corp_share) * GDP_ELASTICITY_LEISURE)
            blended_price_elas = (corp_share * ELASTICITY_J) + ((1.0 - corp_share) * ELASTICITY_Y)

            macro_mult = (
                1.0
                + (gdp_growth_diff * blended_gdp_elas)
                + (trade_growth_diff * TRADE_ELASTICITY)
                + (fare_pct_change * blended_price_elas)
            )
            predicted_dem = train_mean * s_idx * macro_mult

            err = actual_dem - predicted_dem
            if actual_dem > 0:
                abs_pct_errors.append(abs(err) / actual_dem * 100.0)
            squared_errors.append(err ** 2)

    mape_pct = round(statistics.mean(abs_pct_errors), 2)
    rmse_pax = round(math.sqrt(statistics.mean(squared_errors)), 1)
    return mape_pct, rmse_pax
def generate_iata_seasonal_forecasts(conn):
    """
    Generates 12-month forward econometric demand & capacity forecasts covering
    IATA Summer 2027 (S27: Apr-Oct 2027) and IATA Winter 2027 (W27: Nov 2027-Mar 2028)
    across all 30 AUH routes, evaluating QSI market share shifts and spill exposure.
    """
    cursor = conn.cursor()

    # Fetch 2026 baseline demand & capacity averages by route and season_type
    cursor.execute("""
        SELECT
            f.route_id,
            r.dest_city,
            r.region,
            r.distance_km,
            r.lifecycle_stage,
            r.hub_wave_bank,
            r.assigned_fleet_id,
            fl.aircraft_type,
            r.weekly_frequency,
            r.slot_cap_weekly,
            r.competitor_weekly_freq,
            r.corporate_mix_share,
            m.season_type,
            AVG(f.seats_cap_f) AS avg_cap_f,
            AVG(f.seats_cap_j) AS avg_cap_j,
            AVG(f.seats_cap_y) AS avg_cap_y,
            AVG(f.unconstrained_demand_f) AS avg_dem_f,
            AVG(f.unconstrained_demand_j) AS avg_dem_j,
            AVG(f.unconstrained_demand_y) AS avg_dem_y,
            AVG(f.yield_f_usd_rpk) AS avg_yield_f,
            AVG(f.yield_j_usd_rpk) AS avg_yield_j,
            AVG(f.yield_y_usd_rpk) AS avg_yield_y
        FROM fact_route_performance f
        JOIN dim_routes r ON f.route_id = r.route_id
        JOIN dim_fleet fl ON f.fleet_id = fl.fleet_id
        JOIN dim_macro_periods m ON f.period_id = m.period_id
        WHERE m.year = 2026
        GROUP BY f.route_id, m.season_type
        ORDER BY f.route_id, m.season_type
    """)
    season_baselines = cursor.fetchall()

    # Forward macro & commercial assumptions for IATA S27 & W27
    season_assumptions = {
        "IATA Summer": {
            "iata_season_code": "S27",
            "months_in_season": 7,
            "gdp_growth_delta": 0.0055,
            "trade_growth_delta": 0.032,
            "fare_real_change": 0.018,
            "comp_freq_growth": 1.04,
        },
        "IATA Winter": {
            "iata_season_code": "W27",
            "months_in_season": 5,
            "gdp_growth_delta": 0.0062,
            "trade_growth_delta": 0.038,
            "fare_real_change": 0.012,
            "comp_freq_growth": 1.03,
        },
    }

    forecast_rows = []
    for row in season_baselines:
        (
            route_id, dest_city, region, distance_km, lifecycle_stage,
            hub_wave_bank, fleet_id, aircraft_type, weekly_freq, slot_cap,
            comp_freq, corp_share, season_type,
            avg_cap_f, avg_cap_j, avg_cap_y,
            avg_dem_f, avg_dem_j, avg_dem_y,
            avg_yield_f, avg_yield_j, avg_yield_y
        ) = row

        asm = season_assumptions[season_type]
        months = asm["months_in_season"]

        # QSI S-Curve current vs. forward competitor expansion pressure
        qsi_current = compute_qsi_share(weekly_freq, comp_freq)
        qsi_projected_static = compute_qsi_share(weekly_freq, comp_freq * asm["comp_freq_growth"])
        qsi_share_erosion_pts = round((qsi_projected_static - qsi_current) * 100.0, 2)

        # Lifecycle maturity multiplier
        lifecycle_growth = {
            "Core Hub Trunk": 1.045,
            "Growth / Strategic": 1.095,
            "Mature / Seasonal": 1.020,
        }[lifecycle_stage]

        macro_lift = (
            1.0
            + (asm["gdp_growth_delta"] * ((corp_share * GDP_ELASTICITY_CORP) + ((1.0 - corp_share) * GDP_ELASTICITY_LEISURE)))
            + (asm["trade_growth_delta"] * TRADE_ELASTICITY)
        )

        # Cabin-segmented price elasticity adjustment
        f_mult = lifecycle_growth * macro_lift * (1.0 + asm["fare_real_change"] * ELASTICITY_F)
        j_mult = lifecycle_growth * macro_lift * (1.0 + asm["fare_real_change"] * ELASTICITY_J)
        y_mult = lifecycle_growth * macro_lift * (1.0 + asm["fare_real_change"] * ELASTICITY_Y)

        fcst_dem_f = int(round(avg_dem_f * f_mult * months))
        fcst_dem_j = int(round(avg_dem_j * j_mult * months))
        fcst_dem_y = int(round(avg_dem_y * y_mult * months))

        static_cap_f = int(round(avg_cap_f * months))
        static_cap_j = int(round(avg_cap_j * months))
        static_cap_y = int(round(avg_cap_y * months))

        projected_spill_f = max(0, fcst_dem_f - static_cap_f)
        projected_spill_j = max(0, fcst_dem_j - static_cap_j)
        projected_spill_y = max(0, fcst_dem_y - static_cap_y)

        # Revenue at risk from unaccommodated premium (F + J) spill
        premium_spill_rev_risk_usd = round(
            (projected_spill_f * distance_km * avg_yield_f)
            + (projected_spill_j * distance_km * avg_yield_j),
            2,
        )

        # Recommended tactical schedule action
        if projected_spill_f > 80 or projected_spill_j > 450:
            rec_action = "Up-Gauge / Add 3-Cabin Flagship Capacity"
        elif qsi_share_erosion_pts <= -0.60 and weekly_freq < slot_cap:
            rec_action = "Increase Weekly Frequency (+2 to +3 Weekly)"
        elif (fcst_dem_y / max(1, static_cap_y)) < 0.72:
            rec_action = "Down-Gauge to Next-Gen Narrowbody / B789"
        else:
            rec_action = "Maintain Current Gauge & Protect Yield"

        forecast_rows.append({
            "iata_season": asm["iata_season_code"],
            "season_type": season_type,
            "months": months,
            "route_id": route_id,
            "dest_city": dest_city,
            "region": region,
            "lifecycle_stage": lifecycle_stage,
            "hub_wave_bank": hub_wave_bank,
            "current_fleet_id": fleet_id,
            "current_aircraft": aircraft_type,
            "weekly_frequency": weekly_freq,
            "slot_cap_weekly": slot_cap,
            "qsi_current_pct": round(qsi_current * 100.0, 2),
            "qsi_static_projected_pct": round(qsi_projected_static * 100.0, 2),
            "qsi_share_delta_pts": qsi_share_erosion_pts,
            "static_cap_f": static_cap_f,
            "static_cap_j": static_cap_j,
            "static_cap_y": static_cap_y,
            "fcst_demand_f": fcst_dem_f,
            "fcst_demand_j": fcst_dem_j,
            "fcst_demand_y": fcst_dem_y,
            "projected_spill_f": projected_spill_f,
            "projected_spill_j": projected_spill_j,
            "projected_spill_y": projected_spill_y,
            "premium_spill_rev_risk_usd": premium_spill_rev_risk_usd,
            "recommended_schedule_action": rec_action,
        })

    os.makedirs("data/processed", exist_ok=True)
    with open(OUT_FORECAST_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(forecast_rows[0].keys()))
        writer.writeheader()
        writer.writerows(forecast_rows)

    return forecast_rows
def save_forecasts_to_sqlite(conn, forecast_rows):
    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS fact_seasonal_forecasts;")
    cursor.execute("""
        CREATE TABLE fact_seasonal_forecasts (
            iata_season TEXT,
            season_type TEXT,
            months INTEGER,
            route_id TEXT,
            dest_city TEXT,
            region TEXT,
            lifecycle_stage TEXT,
            hub_wave_bank TEXT,
            current_fleet_id TEXT,
            current_aircraft TEXT,
            weekly_frequency INTEGER,
            slot_cap_weekly INTEGER,
            qsi_current_pct REAL,
            qsi_static_projected_pct REAL,
            qsi_share_delta_pts REAL,
            static_cap_f INTEGER,
            static_cap_j INTEGER,
            static_cap_y INTEGER,
            fcst_demand_f INTEGER,
            fcst_demand_j INTEGER,
            fcst_demand_y INTEGER,
            projected_spill_f INTEGER,
            projected_spill_j INTEGER,
            projected_spill_y INTEGER,
            premium_spill_rev_risk_usd REAL,
            recommended_schedule_action TEXT,
            PRIMARY KEY (iata_season, route_id)
        );
    """)
    cols = list(forecast_rows[0].keys())
    placeholders = ", ".join(["?"] * len(cols))
    sql = f"INSERT INTO fact_seasonal_forecasts ({', '.join(cols)}) VALUES ({placeholders})"
    cursor.executemany(sql, [tuple(r[c] for c in cols) for r in forecast_rows])
    conn.commit()

def main():
    conn = sqlite3.connect(DB_PATH)
    mape_pct, rmse_pax = validate_backtest_accuracy(conn)
    forecasts = generate_iata_seasonal_forecasts(conn)
    save_forecasts_to_sqlite(conn, forecasts)

    total_fcst_pax = sum(r["fcst_demand_f"] + r["fcst_demand_j"] + r["fcst_demand_y"] for r in forecasts)
    total_spill_f = sum(r["projected_spill_f"] for r in forecasts)
    total_spill_j = sum(r["projected_spill_j"] for r in forecasts)
    total_prem_risk_musd = sum(r["premium_spill_rev_risk_usd"] for r in forecasts) / 1_000_000.0

    # Top 5 routes by unaccommodated F+J premium revenue at risk
    route_risk = {}
    for r in forecasts:
        route_risk[r["route_id"]] = route_risk.get(r["route_id"], 0.0) + r["premium_spill_rev_risk_usd"]
    top_5 = sorted(route_risk.items(), key=lambda x: x[1], reverse=True)[:5]

    print("=" * 80)
    print("AetherOptima Phase 3 Complete — IATA S27/W27 Econometric & QSI Forecaster")
    print("=" * 80)
    print(f"  Out-of-Sample Validation : MAPE = {mape_pct:.2f}%  |  RMSE = {rmse_pax:,.1f} pax/route-month")
    print(f"  12-Month Forward Demand  : {total_fcst_pax:,} unconstrained passengers (S27 + W27)")
    print(f"  Static-Schedule Spill    : {total_spill_f:,} First (F) Pax  |  {total_spill_j:,} Business (J) Pax")
    print(f"  Premium Revenue at Risk  : ${total_prem_risk_musd:,.2f}M (unaddressed F + J cabin spill)")
    print("-" * 80)
    print("  TOP 5 ROUTES BY PREMIUM (F + J) SPILL REVENUE EXPOSURE (S27 + W27):")
    for idx, (rt, risk_usd) in enumerate(top_5, start=1):
        print(f"    {idx}. {rt:<10} -> ${risk_usd / 1_000_000.0:,.2f}M revenue at risk under static fleet")
    print("=" * 80)
    print(f"  Exported: {OUT_FORECAST_CSV} & SQLite table [fact_seasonal_forecasts]")
    print("Status: Ready for Phase 4 (Constrained Fleet Assignment, ESG Turnover & Risk Engine)")

    conn.close()

if __name__ == "__main__":
    main()
