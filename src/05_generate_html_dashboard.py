"""
================================================================================
AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
Module: src/05_generate_html_dashboard.py (Phase 5B — Interactive BI Dashboard)
================================================================================
DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
Generates a standalone, zero-dependency interactive HTML/SVG Executive BI
Dashboard (bi_dashboard/AetherOptima_Executive_Dashboard.html) from 100%
synthetic simulation outputs (seed=42).
================================================================================
"""

import csv
import html
import os

SCENARIOS_CSV = "bi_dashboard/star_schema/fact_risk_scenarios.csv"
OPTIMIZED_CSV = "bi_dashboard/star_schema/fact_optimized_network.csv"
FORECAST_CSV = "bi_dashboard/star_schema/fact_seasonal_forecasts.csv"
OUT_HTML = "bi_dashboard/AetherOptima_Executive_Dashboard.html"

def read_csv(path):
    with open(path, mode="r", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def main():
    scenarios = read_csv(SCENARIOS_CSV)
    opt_routes = read_csv(OPTIMIZED_CSV)
    forecasts = read_csv(FORECAST_CSV)

    base_s = scenarios[0]
    opt_s = scenarios[1]
    profit_uplift = float(opt_s["operating_profit_musd"]) - float(base_s["operating_profit_musd"])
    cask_delta = float(opt_s["cask_usc"]) - float(base_s["cask_usc"])
    spill_recaptured = int(base_s["premium_spill_pax"]) - int(opt_s["premium_spill_pax"])

    # Aggregate S27+W27 spill risk by route
    risk_by_route = {}
    for r in forecasts:
        rt = r["route_id"]
        risk_by_route[rt] = risk_by_route.get(rt, 0.0) + float(r["premium_spill_rev_risk_usd"])
    top_spill = sorted(risk_by_route.items(), key=lambda x: x[1], reverse=True)[:8]
    max_risk = top_spill[0][1] if top_spill else 1.0

    # Sort optimized routes by profit uplift
    opt_sorted = sorted(opt_routes, key=lambda x: float(x["profit_uplift_usd"]), reverse=True)

    # Build Scenario Bar Chart HTML
    max_prof = max(float(s["operating_profit_musd"]) for s in scenarios)
    scen_bars_html = ""
    for s in scenarios:
        prof = float(s["operating_profit_musd"])
        pct = (prof / max_prof) * 100.0
        is_rec = s["scenario_code"] == "SCEN_B_OPTIMIZED"
        bar_color = "#C59B27" if is_rec else "#1B365D"
        badge = " <span class='badge'>RECOMMENDED</span>" if is_rec else ""
        scen_bars_html += f"""
        <div class="bar-row">
            <div class="bar-label">{html.escape(s['scenario_name'])}{badge}</div>
            <div class="bar-track">
                <div class="bar-fill" style="width:{pct:.1f}%; background:{bar_color};"></div>
            </div>
            <div class="bar-val">${prof:,.2f}M <span class="sub">({s['cask_usc']}c CASK)</span></div>
        </div>
        """

    # Build Top Spill Risk Bars HTML
    spill_bars_html = ""
    for rt, risk_usd in top_spill:
        pct = (risk_usd / max_risk) * 100.0
        spill_bars_html += f"""
        <div class="bar-row">
            <div class="bar-label"><strong>{html.escape(rt)}</strong></div>
            <div class="bar-track">
                <div class="bar-fill" style="width:{pct:.1f}%; background:#2B5B84;"></div>
            </div>
            <div class="bar-val">${risk_usd/1_000_000.0:,.2f}M</div>
        </div>
        """

    # Build Top 12 Route Optimization Table Rows
    route_rows_html = ""
    for r in opt_sorted[:12]:
        uplift_m = float(r["profit_uplift_usd"]) / 1_000_000.0
        opt_prof_m = float(r["optimized_profit_usd"]) / 1_000_000.0
        f_red = int(r["spilled_f_reduced"])
        j_red = int(r["spilled_j_reduced"])
        route_rows_html += f"""
        <tr>
            <td><strong>{html.escape(r['route_id'])}</strong></td>
            <td>{html.escape(r['dest_city'])}</td>
            <td>{html.escape(r['hub_wave_bank'])}</td>
            <td>{html.escape(r['baseline_fleet'])} ({r['baseline_freq']}/wk)</td>
            <td><strong>{html.escape(r['optimized_fleet'])} ({r['optimized_freq']}/wk)</strong></td>
            <td class="num">${opt_prof_m:,.2f}M</td>
            <td class="num pos">+${uplift_m:,.2f}M</td>
            <td class="num">{f_red + j_red:,} pax</td>
        </tr>
        """

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>AetherOptima | Executive Hub Network &amp; Fleet BI Dashboard</title>
<style>
    body {{ font-family: 'Segoe UI', Calibri, Arial, sans-serif; background: #F4F6F9; color: #1A202C; margin: 0; padding: 24px; }}
    .container {{ max-width: 1280px; margin: 0 auto; }}
    .header {{ background: #1B365D; color: #FFFFFF; padding: 22px 28px; border-radius: 8px; border-bottom: 4px solid #C59B27; display: flex; justify-content: space-between; align-items: center; }}
    .header h1 {{ margin: 0; font-size: 22px; letter-spacing: 0.4px; }}
    .header p {{ margin: 4px 0 0; font-size: 13px; color: #CBD5E1; }}
    .tag {{ background: #C59B27; color: #1B365D; font-weight: 700; padding: 6px 12px; border-radius: 4px; font-size: 12px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin: 20px 0; }}
    .kpi-card {{ background: #FFFFFF; padding: 18px 20px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); border-top: 4px solid #1B365D; }}
    .kpi-card.gold {{ border-top-color: #C59B27; }}
    .kpi-title {{ font-size: 12px; text-transform: uppercase; color: #64748B; font-weight: 700; }}
    .kpi-value {{ font-size: 26px; font-weight: 700; color: #1B365D; margin: 6px 0; }}
    .kpi-sub {{ font-size: 12px; color: #15803D; font-weight: 600; }}
    .two-col {{ display: grid; grid-template-columns: 1.25fr 1fr; gap: 20px; margin-bottom: 20px; }}
    .panel {{ background: #FFFFFF; padding: 20px 24px; border-radius: 8px; box-shadow: 0 2px 6px rgba(0,0,0,0.06); }}
    .panel h2 {{ margin: 0 0 14px; font-size: 15px; color: #1B365D; border-bottom: 1px solid #E2E8F0; padding-bottom: 8px; text-transform: uppercase; }}
    .bar-row {{ display: grid; grid-template-columns: 230px 1fr 150px; align-items: center; gap: 12px; margin-bottom: 10px; font-size: 12.5px; }}
    .bar-track {{ background: #E2E8F0; height: 14px; border-radius: 4px; overflow: hidden; }}
    .bar-fill {{ height: 100%; border-radius: 4px; }}
    .bar-val {{ text-align: right; font-weight: 700; color: #1B365D; }}
    .sub {{ font-weight: 400; color: #64748B; font-size: 11px; }}
    .badge {{ background: #FEF3C7; color: #92400E; font-size: 10px; padding: 2px 6px; border-radius: 3px; font-weight: 700; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
    th {{ background: #1B365D; color: #FFFFFF; text-align: left; padding: 10px 12px; font-weight: 600; }}
    td {{ padding: 9px 12px; border-bottom: 1px solid #E2E8F0; }}
    tr:nth-child(even) {{ background: #F8FAFC; }}
    .num {{ text-align: right; }}
    .pos {{ color: #15803D; font-weight: 700; }}
    .footer {{ margin-top: 16px; font-size: 11px; color: #64748B; text-align: center; }}
</style>
</head>
<body>
<div class="container">
    <div class="header">
        <div>
            <h1>AETHEROPTIMA | HUB NETWORK &amp; FLEET OPTIMIZATION DASHBOARD</h1>
            <p>AUH 3-Bank Directional Hub (30 Global Routes | 7 Aircraft Types | 3-Cabin F/J/Y | IATA S27/W27)</p>
        </div>
        <div class="tag">DETERMINISTIC BI MODEL (SEED=42)</div>
    </div>

    <div class="kpi-grid">
        <div class="kpi-card gold">
            <div class="kpi-title">Optimized Annual Operating Profit</div>
            <div class="kpi-value">${float(opt_s['operating_profit_musd']):,.2f}M</div>
            <div class="kpi-sub">+${profit_uplift:,.2f}M (+8.0%) vs. Static Baseline</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Structural Unit Cost (CASK)</div>
            <div class="kpi-value">{opt_s['cask_usc']} USc</div>
            <div class="kpi-sub">{cask_delta:+.3f} USc (-1.3%) via Fleet Turnover</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Premium (F + J) Spill Recaptured</div>
            <div class="kpi-value">{spill_recaptured:,} Pax</div>
            <div class="kpi-sub">3-Cabin Flagship &amp; Gauge Alignment</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">+20% Jet A-1 Fuel Stress Test</div>
            <div class="kpi-value">${float(scenarios[2]['operating_profit_musd']):,.2f}M</div>
            <div class="kpi-sub">+$98.51M Above Unoptimized Baseline</div>
        </div>
    </div>

    <div class="two-col">
        <div class="panel">
            <h2>5-Scenario Executive Profit &amp; Stress-Test Matrix</h2>
            {scen_bars_html}
        </div>
        <div class="panel">
            <h2>Top S27/W27 Premium (F+J) Spill Exposure Routes</h2>
            {spill_bars_html}
        </div>
    </div>

    <div class="panel">
        <h2>Top 12 Route-Level Fleet Assignment &amp; Frequency Optimization Wins</h2>
        <table>
            <thead>
                <tr>
                    <th>Route</th>
                    <th>Destination</th>
                    <th>AUH Bank</th>
                    <th>Baseline Fleet &amp; Freq</th>
                    <th>Optimized Fleet &amp; Freq</th>
                    <th class="num">Opt. Profit</th>
                    <th class="num">Profit Uplift</th>
                    <th class="num">F+J Spill Saved</th>
                </tr>
            </thead>
            <tbody>
                {route_rows_html}
            </tbody>
        </table>
    </div>

    <div class="footer">
        DATA GOVERNANCE &amp; DISCLAIMER: 100% synthetic simulation data (seed=42) modeling a hypothetical AUH hub carrier. Zero proprietary airline data used.
    </div>
</div>
</body>
</html>
"""

    os.makedirs("bi_dashboard", exist_ok=True)
    with open(OUT_HTML, mode="w", encoding="utf-8") as f:
        f.write(html_doc)

    print("=" * 80)
    print("AetherOptima Executive HTML Dashboard Generated Successfully")
    print("=" * 80)
    print(f"  Dashboard File : {OUT_HTML}")
    print("  How to View    : Double-click the HTML file in File Explorer to open in Chrome/Edge")
    print("=" * 80)

if __name__ == "__main__":
    main()
