"""
================================================================================
AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
Module: src/03_fleet_assignment_esg.py (Phase 4 — Constrained Fleet Assignment,
        ESG Fleet Turnover, Codeshare SPA Synergy & 5-Scenario Risk Engine)
================================================================================
DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
Uses 100% Python standard libraries (sqlite3, csv, math, os) and deterministic
synthetic simulation data (seed=42) stored in data/processed/aetheroptima.db.
Zero external C-extension libraries or proprietary airline data are used.
================================================================================
"""

import csv
import math
import os
import sqlite3

DB_PATH = "data/processed/aetheroptima.db"
OUT_OPTIMIZED_CSV = "data/processed/optimized_network_plan.csv"
OUT_SCENARIOS_CSV = "data/processed/financial_risk_scenarios.csv"

BASELINE_FUEL_USD_PER_KG = 0.7850
SPA_PRORATE_DISCOUNT = 0.11

def load_optimization_inputs(conn):
    """Loads fleet specs, route attributes, and S27+W27 seasonal forecasts."""
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            fleet_id, aircraft_type, category, generation, tails_available,
            seats_f, seats_j, seats_y, total_seats, max_range_km,
            cruise_speed_kmh, turnaround_mins, max_daily_block_hrs,
            cargo_cap_tonnes, fuel_burn_kg_per_bh, co2_kg_per_bh,
            fixed_ownership_usd_per_bh, crew_maint_usd_per_bh
        FROM dim_fleet
    """)
    fleet_cols = [d[0] for d in cursor.description]
    fleet_map = {}
    for row in cursor.fetchall():
        item = dict(zip(fleet_cols, row))
        fleet_map[item["fleet_id"]] = item

    cursor.execute("""
        SELECT
            r.route_id, r.dest_city, r.region, r.distance_km,
            r.lifecycle_stage, r.hub_wave_bank, r.assigned_fleet_id,
            r.weekly_frequency, r.slot_cap_weekly,
            r.base_y_yield_usd_rpk, r.j_yield_multiplier, r.f_yield_multiplier,
            r.cargo_yield_usd_per_kg, r.corporate_mix_share,
            r.hub_connectivity_ratio, r.competitor_weekly_freq,
            r.codeshare_partner, r.partner_feed_share,
            SUM(f.fcst_demand_f) AS annual_dem_f,
            SUM(f.fcst_demand_j) AS annual_dem_j,
            SUM(f.fcst_demand_y) AS annual_dem_y,
            SUM(f.premium_spill_rev_risk_usd) AS annual_prem_risk_usd
        FROM dim_routes r
        JOIN fact_seasonal_forecasts f ON r.route_id = f.route_id
        GROUP BY r.route_id
        ORDER BY annual_prem_risk_usd DESC, r.distance_km DESC
    """)
    route_cols = [d[0] for d in cursor.description]
    routes = [dict(zip(route_cols, row)) for row in cursor.fetchall()]

    return fleet_map, routes
def evaluate_route_option(route, fleet, weekly_freq, fuel_price_usd_kg=BASELINE_FUEL_USD_PER_KG, yield_mult=1.0):
    """
    Computes full 12-month (52.14 weeks) route operating P&L, 3-cabin (F/J/Y)
    spill & recapture, belly cargo contribution, codeshare SPA net margin,
    daily tail utilization, and CO2 emissions for a candidate (fleet, frequency).
    """
    annual_round_trips = weekly_freq * 52.1428
    annual_sectors = annual_round_trips * 2.0
    sector_bh = (route["distance_km"] / fleet["cruise_speed_kmh"]) + 0.58
    annual_bh = annual_sectors * sector_bh

    cycle_hrs = (sector_bh * 2.0) + ((fleet["turnaround_mins"] * 2.0) / 60.0)
    tails_required = (weekly_freq / 7.0) * (cycle_hrs / fleet["max_daily_block_hrs"])

    cap_f = annual_sectors * fleet["seats_f"]
    cap_j = annual_sectors * fleet["seats_j"]
    cap_y = annual_sectors * fleet["seats_y"]
    cap_total = cap_f + cap_j + cap_y

    dem_f = route["annual_dem_f"]
    dem_j = route["annual_dem_j"]
    dem_y = route["annual_dem_y"]

    carried_f = min(cap_f, dem_f)
    spilled_f = max(0.0, dem_f - cap_f)

    f_to_j = min(max(0.0, cap_j - dem_j), spilled_f * 0.35)
    carried_j = min(cap_j, dem_j + f_to_j)
    spilled_j = max(0.0, dem_j - cap_j)

    recapture_y_rate = min(0.45, 0.12 + (weekly_freq / 70.0))
    raw_spill_y = max(0.0, dem_y - cap_y)
    carried_y = min(cap_y, dem_y)
    spilled_y = raw_spill_y * (1.0 - recapture_y_rate)

    total_pax = carried_f + carried_j + carried_y
    y_yield = route["base_y_yield_usd_rpk"] * 1.03 * yield_mult
    j_yield = y_yield * route["j_yield_multiplier"]
    f_yield = y_yield * route["f_yield_multiplier"]

    dist = route["distance_km"]
    rev_f = carried_f * dist * f_yield
    rev_j = carried_j * dist * j_yield
    rev_y = carried_y * dist * y_yield
    rev_pax = rev_f + rev_j + rev_y

    cargo_cap_kg = annual_sectors * fleet["cargo_cap_tonnes"] * 1000.0
    cargo_carried_kg = cargo_cap_kg * 0.72
    rev_cargo = cargo_carried_kg * route["cargo_yield_usd_per_kg"]

    codeshare_pax = total_pax * route["partner_feed_share"]
    spa_dilution = (codeshare_pax * dist * y_yield) * SPA_PRORATE_DISCOUNT
    beyond_gateway_val = (total_pax * route["hub_connectivity_ratio"]) * 85.0

    net_rev = rev_pax + rev_cargo - spa_dilution

    fuel_kg = annual_bh * fleet["fuel_burn_kg_per_bh"]
    co2_kg = annual_bh * fleet["co2_kg_per_bh"]
    cost_fuel = fuel_kg * fuel_price_usd_kg
    cost_fixed = annual_bh * fleet["fixed_ownership_usd_per_bh"]
    cost_crew_maint = annual_bh * fleet["crew_maint_usd_per_bh"]
    cost_nav_pax = (annual_sectors * 3450.0) + (total_pax * 42.0)
    total_cost = cost_fuel + cost_fixed + cost_crew_maint + cost_nav_pax

    op_profit = net_rev - total_cost
    ask = cap_total * dist
    rpk = total_pax * dist

    return {
        "tails_required": tails_required,
        "annual_bh": annual_bh,
        "cap_total": cap_total,
        "total_pax": total_pax,
        "spilled_f": spilled_f,
        "spilled_j": spilled_j,
        "spilled_y": spilled_y,
        "lf_pct": (rpk * 100.0 / ask) if ask > 0 else 0.0,
        "net_rev_usd": net_rev,
        "total_cost_usd": total_cost,
        "op_profit_usd": op_profit,
        "beyond_gateway_val_usd": beyond_gateway_val,
        "spa_dilution_usd": spa_dilution,
        "fuel_kg": fuel_kg,
        "co2_kg": co2_kg,
        "ask": ask,
        "rpk": rpk,
    }

def run_fleet_turnover_and_fam(fleet_map, routes, widebody_delay=0):
    """
    Executes Scenario B: Strategic Fleet Turnover (retiring 3 aging high-CASK
    B777-300ER & 4 A320ceo frames while inducting +6 Next-Gen B787-9, +4 A350-1000,
    and +4 A321neo LR tails) followed by profit-maximizing Constrained Fleet
    Assignment (FAM) across all 30 AUH hub routes.
    """
    available_tails = {}
    for fid, flt in fleet_map.items():
        tails = float(flt["tails_available"])
        if fid == "FLT_B77W":
            tails = max(0.0, tails - 3.0)   # Retire 3 aging high-CASK B777-300ERs
        elif fid == "FLT_A320CEO":
            tails = max(0.0, tails - 4.0)   # Retire 4 aging A320ceos
        elif fid == "FLT_B789":
            tails = max(0.0, tails + 6.0 - widebody_delay)  # Induct Next-Gen B787-9s
        elif fid == "FLT_A35K":
            tails = tails + 4.0             # Induct Next-Gen A350-1000 flagships
        elif fid == "FLT_A321LR":
            tails = tails + 4.0             # Induct Next-Gen A321neo LRs
        available_tails[fid] = tails

    plan_rows = []
    for r in routes:
        base_flt = fleet_map[r["assigned_fleet_id"]]
        base_eval = evaluate_route_option(r, base_flt, r["weekly_frequency"])

        best_choice = (r["assigned_fleet_id"], base_flt["aircraft_type"], r["weekly_frequency"], base_eval)
        best_profit = base_eval["op_profit_usd"]

        for fid, flt in fleet_map.items():
            # Constraint 1: Aircraft range must exceed route stage length with 5% reserve
            if flt["max_range_km"] < (r["distance_km"] * 1.05):
                continue

            # Candidate frequencies within airport slot ceiling
            freq_candidates = sorted(set([
                r["weekly_frequency"],
                min(r["slot_cap_weekly"], r["weekly_frequency"] + 3),
                min(r["slot_cap_weekly"], r["weekly_frequency"] + 7),
            ]))

            for cand_freq in freq_candidates:
                ev = evaluate_route_option(r, flt, cand_freq)
                # Constraint 2: Available fleet tail pool
                if ev["tails_required"] <= available_tails[fid]:
                    if ev["op_profit_usd"] > best_profit:
                        best_profit = ev["op_profit_usd"]
                        best_choice = (fid, flt["aircraft_type"], cand_freq, ev)

        opt_fid, opt_ac, opt_freq, opt_ev = best_choice
        available_tails[opt_fid] = max(0.0, available_tails[opt_fid] - opt_ev["tails_required"])

        plan_rows.append({
            "route_id": r["route_id"],
            "dest_city": r["dest_city"],
            "region": r["region"],
            "lifecycle_stage": r["lifecycle_stage"],
            "hub_wave_bank": r["hub_wave_bank"],
            "baseline_fleet": base_flt["aircraft_type"],
            "baseline_freq": r["weekly_frequency"],
            "optimized_fleet": opt_ac,
            "optimized_fleet_id": opt_fid,
            "optimized_freq": opt_freq,
            "tails_allocated": round(opt_ev["tails_required"], 2),
            "baseline_profit_usd": round(base_eval["op_profit_usd"], 2),
            "optimized_profit_usd": round(opt_ev["op_profit_usd"], 2),
            "profit_uplift_usd": round(opt_ev["op_profit_usd"] - base_eval["op_profit_usd"], 2),
            "spilled_f_reduced": int(round(base_eval["spilled_f"] - opt_ev["spilled_f"])),
            "spilled_j_reduced": int(round(base_eval["spilled_j"] - opt_ev["spilled_j"])),
            "co2_delta_tonnes": round((opt_ev["co2_kg"] - base_eval["co2_kg"]) / 1000.0, 1),
            "optimized_lf_pct": round(opt_ev["lf_pct"], 2),
            "optimized_net_rev_usd": round(opt_ev["net_rev_usd"], 2),
            "optimized_co2_tonnes": round(opt_ev["co2_kg"] / 1000.0, 1),
        })

    return plan_rows
def run_financial_risk_scenarios(fleet_map, routes, opt_plan):
    """
    Evaluates 5 executive benchmark & risk scenarios across the full 30-route network:
      1. Scenario A: Unoptimized Static Baseline
      2. Scenario B: Constrained Optimal Network & Fleet Turnover (Recommended)
      3. Scenario C: Stress Test (+20% Jet A-1 Fuel Shock on Optimized Network)
      4. Scenario D: Stress Test (-10% Competitive Yield Compression)
      5. Scenario E: Stress Test (-2 Next-Gen Widebody OEM Delivery Delay)
    """
    scenarios_spec = [
        ("SCEN_A_BASELINE", "Scenario A: Unoptimized Static Baseline", BASELINE_FUEL_USD_PER_KG, 1.00, 0, False),
        ("SCEN_B_OPTIMIZED", "Scenario B: Optimized Fleet & Network Plan", BASELINE_FUEL_USD_PER_KG, 1.00, 0, True),
        ("SCEN_C_FUEL_SHOCK", "Scenario C: +20% Jet A-1 Fuel Price Shock", BASELINE_FUEL_USD_PER_KG * 1.20, 1.00, 0, True),
        ("SCEN_D_YIELD_DROP", "Scenario D: -10% Yield Compression Shock", BASELINE_FUEL_USD_PER_KG, 0.90, 0, True),
        ("SCEN_E_OEM_DELAY", "Scenario E: -2 Widebody Delivery Delay", BASELINE_FUEL_USD_PER_KG, 1.00, 2, True),
    ]

    summary_rows = []
    for code, name, fuel_p, y_mult, wb_delay, is_opt in scenarios_spec:
        if not is_opt:
            evals = [
                evaluate_route_option(r, fleet_map[r["assigned_fleet_id"]], r["weekly_frequency"], fuel_p, y_mult)
                for r in routes
            ]
        elif wb_delay > 0:
            delayed_plan = run_fleet_turnover_and_fam(fleet_map, routes, widebody_delay=wb_delay)
            route_lookup = {r["route_id"]: r for r in routes}
            evals = [
                evaluate_route_option(route_lookup[p["route_id"]], fleet_map[p["optimized_fleet_id"]], p["optimized_freq"], fuel_p, y_mult)
                for p in delayed_plan
            ]
        else:
            route_lookup = {r["route_id"]: r for r in routes}
            evals = [
                evaluate_route_option(route_lookup[p["route_id"]], fleet_map[p["optimized_fleet_id"]], p["optimized_freq"], fuel_p, y_mult)
                for p in opt_plan
            ]

        tot_ask = sum(e["ask"] for e in evals)
        tot_rpk = sum(e["rpk"] for e in evals)
        tot_rev = sum(e["net_rev_usd"] for e in evals)
        tot_cost = sum(e["total_cost_usd"] for e in evals)
        tot_prof = sum(e["op_profit_usd"] for e in evals)
        tot_co2_kt = sum(e["co2_kg"] for e in evals) / 1_000_000.0
        tot_spill_prem = int(round(sum(e["spilled_f"] + e["spilled_j"] for e in evals)))

        summary_rows.append({
            "scenario_code": code,
            "scenario_name": name,
            "network_lf_pct": round((tot_rpk * 100.0) / tot_ask, 2),
            "rask_usc": round((tot_rev * 100.0) / tot_ask, 3),
            "cask_usc": round((tot_cost * 100.0) / tot_ask, 3),
            "net_revenue_musd": round(tot_rev / 1_000_000.0, 2),
            "operating_profit_musd": round(tot_prof / 1_000_000.0, 2),
            "premium_spill_pax": tot_spill_prem,
            "co2_emissions_kt": round(tot_co2_kt, 2),
        })

    return summary_rows

def save_to_csv_and_sqlite(conn, plan_rows, scenario_rows):
    os.makedirs("data/processed", exist_ok=True)
    with open(OUT_OPTIMIZED_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(plan_rows[0].keys()))
        writer.writeheader()
        writer.writerows(plan_rows)

    with open(OUT_SCENARIOS_CSV, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(scenario_rows[0].keys()))
        writer.writeheader()
        writer.writerows(scenario_rows)

    cursor = conn.cursor()
    cursor.execute("DROP TABLE IF EXISTS fact_optimized_network;")
    cursor.execute("""
        CREATE TABLE fact_optimized_network (
            route_id TEXT PRIMARY KEY,
            dest_city TEXT,
            region TEXT,
            lifecycle_stage TEXT,
            hub_wave_bank TEXT,
            baseline_fleet TEXT,
            baseline_freq INTEGER,
            optimized_fleet TEXT,
            optimized_fleet_id TEXT,
            optimized_freq INTEGER,
            tails_allocated REAL,
            baseline_profit_usd REAL,
            optimized_profit_usd REAL,
            profit_uplift_usd REAL,
            spilled_f_reduced INTEGER,
            spilled_j_reduced INTEGER,
            co2_delta_tonnes REAL,
            optimized_lf_pct REAL,
            optimized_net_rev_usd REAL,
            optimized_co2_tonnes REAL
        );
    """)
    cols = list(plan_rows[0].keys())
    cursor.executemany(
        f"INSERT INTO fact_optimized_network ({', '.join(cols)}) VALUES ({', '.join(['?']*len(cols))})",
        [tuple(r[c] for c in cols) for r in plan_rows],
    )

    cursor.execute("DROP TABLE IF EXISTS fact_risk_scenarios;")
    cursor.execute("""
        CREATE TABLE fact_risk_scenarios (
            scenario_code TEXT PRIMARY KEY,
            scenario_name TEXT,
            network_lf_pct REAL,
            rask_usc REAL,
            cask_usc REAL,
            net_revenue_musd REAL,
            operating_profit_musd REAL,
            premium_spill_pax INTEGER,
            co2_emissions_kt REAL
        );
    """)
    scols = list(scenario_rows[0].keys())
    cursor.executemany(
        f"INSERT INTO fact_risk_scenarios ({', '.join(scols)}) VALUES ({', '.join(['?']*len(scols))})",
        [tuple(r[c] for c in scols) for r in scenario_rows],
    )
    conn.commit()

def main():
    conn = sqlite3.connect(DB_PATH)
    fleet_map, routes = load_optimization_inputs(conn)
    opt_plan = run_fleet_turnover_and_fam(fleet_map, routes, widebody_delay=0)
    scenarios = run_financial_risk_scenarios(fleet_map, routes, opt_plan)
    save_to_csv_and_sqlite(conn, opt_plan, scenarios)

    base_s = scenarios[0]
    opt_s = scenarios[1]
    profit_gain_m = opt_s["operating_profit_musd"] - base_s["operating_profit_musd"]
    spill_saved = base_s["premium_spill_pax"] - opt_s["premium_spill_pax"]
    co2_saved_kt = base_s["co2_emissions_kt"] - opt_s["co2_emissions_kt"]

    print("=" * 84)
    print("AetherOptima Phase 4 Complete — Constrained FAM, ESG Turnover & Risk Stress-Test")
    print("=" * 84)
    print(f"  Baseline Annual Profit  : ${base_s['operating_profit_musd']:,.2f}M  |  CO2: {base_s['co2_emissions_kt']:,.2f} kT")
    print(f"  Optimized Annual Profit : ${opt_s['operating_profit_musd']:,.2f}M  |  CO2: {opt_s['co2_emissions_kt']:,.2f} kT")
    print(f"  Net Annual Profit Uplift: +${profit_gain_m:,.2f}M (+{(profit_gain_m/base_s['operating_profit_musd'])*100:.1f}%)")
    print(f"  Premium (F+J) Recapture : {spill_saved:,} pax recaptured  |  CO2 Delta: {-co2_saved_kt:+,.2f} kT")
    print("-" * 84)
    print("  5-SCENARIO EXECUTIVE STRESS-TEST MATRIX:")
    for s in scenarios:
        print(f"    {s['scenario_name']:<44} | Profit: ${s['operating_profit_musd']:>8,.2f}M | RASK: {s['rask_usc']:.3f}c | CASK: {s['cask_usc']:.3f}c")
    print("=" * 84)
    print("Status: Ready for Phase 5 (Power BI Star Schema & DAX Governance Blueprint)")

    conn.close()

if __name__ == "__main__":
    main()
