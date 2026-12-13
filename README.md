# AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite

**Full-Service Hub Network Planning, Fleet Assignment & Schedule Profitability Intelligence**  
**Author:** Muhammad Asgher | [LinkedIn](https://linkedin.com) | [GitHub](https://github.com) | [Legal & Data Disclaimer](DISCLAIMER.md)

---

## Executive Summary & Reconciled Network Impact
`AetherOptima` is a zero-dependency Python, SQLite, and Power BI decision suite modeling a 30-route, 3-bank Abu Dhabi (AUH) hub network across 7 aircraft types (`A380-800`, `A350-1000`, `B787-9`, `B787-10`, `B777-300ER`, `A321neo LR`, `A320ceo`) and 3-cabin (`F/J/Y`) configurations.

| Executive KPI | Scenario A: Static Baseline | Scenario B: Optimized Plan | Strategic Variance |
| :--- | :---: | :---: | :---: |
| **Annual Operating Profit** | `$4,359.28M` | **`$4,707.83M`** | **`+$348.55M (+8.0%)` Uplift** |
| **Unit Operating Cost (CASK)** | `5.549 USc` | **`5.475 USc`** | **`-0.074 USc (-1.3%)` Reduction** |
| **Unit Operating Revenue (RASK)** | `13.147 USc` | **`12.784 USc`** | Volume-accretive gauge & freq |
| **+20% Jet A-1 Fuel Shock** | — | **`$4,457.79M`** | Beats Baseline A by **`+$98.51M`** |
| **-2 Widebody Delivery Delay** | — | **`$4,707.83M`** | Zero profit erosion |

---

## Executive BI Dashboard Preview
> **Interactive Dashboard:** Open [`bi_dashboard/AetherOptima_Executive_Dashboard.html`](bi_dashboard/AetherOptima_Executive_Dashboard.html) locally in any browser, or connect Power BI Desktop to [`bi_dashboard/star_schema/`](bi_dashboard/star_schema/) using [`bi_dashboard/PowerBI_DAX_Blueprint.md`](bi_dashboard/PowerBI_DAX_Blueprint.md).

![AetherOptima Executive Hub Network & Fleet BI Dashboard](bi_dashboard/dashboard_preview.png)

---

## 4-Pillar Airline Network Intelligence Architecture (14 Disciplines)

| Commercial & Analytical Pillar | Core Airline Methodologies & Models Covered | Module |
| :--- | :--- | :--- |
| **1. Network & Cabin Unit Economics** | ASK, RPK, LF, BELF, RASK, CASK, CASK ex-Fuel, 3-Cabin (`F/J/Y`) Segmentation & Spill Recapture, Belly Cargo (`$/kg`), AUH 3-Bank Wave Connectivity (`$85/pax` Beyond-Gateway Value), Route Lifecycle Tiers | `sql/02_commercial_kpis.sql` |
| **2. Econometric & Competitive Forecasting** | IATA Summer/Winter (`S27`/`W27`) GDP & Price Elasticity (`E_F = -0.35`, `E_J = -0.58`, `E_Y = -1.28`), QSI S-Curve Market Share (`α = 1.35`), Rolling 6-Month Backtest Validation | `src/02_demand_forecasting.py` |
| **3. Fleet Assignment, ESG & Alliance SPA** | Constrained Fleet Assignment (FAM), Fleet Turnover & CO₂ Intensity Reduction, Codeshare Feed vs. `11%` SPA Prorate Dilution, 5-Scenario Financial Stress-Testing | `src/03_fleet_assignment_esg.py` |
| **4. Executive BI & Boardroom Governance** | 7-Table Power BI Star Schema, Reconciled DAX Measures, Interactive HTML/SVG Dashboard, and [Executive Network Strategy Dossier](report/AUH_Hub_Network_and_Fleet_Optimization_Dossier.md) | `bi_dashboard/` & `report/` |

---

## Quick Reproducibility (Zero External Dependencies)
```powershell
py src/00_generate_network_data.py
py src/01_build_database.py
py src/02_demand_forecasting.py
py src/03_fleet_assignment_esg.py
py src/04_export_bi_star_schema.py
py src/05_generate_html_dashboard.py
```

*Data Governance Notice: 100% deterministic synthetic simulation data (`seed=42`) modeling a hypothetical AUH hub carrier. Zero proprietary airline data used. See [DISCLAIMER.md](DISCLAIMER.md).*
