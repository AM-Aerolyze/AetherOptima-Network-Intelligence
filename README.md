# AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite

**Domain:** Full-Service Hub Network Planning, Fleet Assignment & Schedule Profitability Intelligence  
**Author:** Muhammad Asgher | [LinkedIn](https://linkedin.com) | [GitHub](https://github.com)

---

## Data Governance & Confidentiality Notice
> All schedules, origin-destination (O&D) demand curves, cabin yield multipliers, load factors, block-hour cost structures, and Special Prorate Agreement (SPA) parameters in this repository represent **100% synthetic simulation data** generated via deterministic pseudo-random seeding (`seed=42`). This suite models a hypothetical Full-Service Hub Carrier operating from Abu Dhabi International Airport (AUH) using publicly available IATA/ICAO airport designators, standard OEM aircraft performance envelopes, and anonymized partner codes (`Partner_EU_1`, `Partner_IN_1`, `Partner_NA_1`). **Zero proprietary, internal, or confidential airline data is used or represented.**

---

## Executive Summary & Reconciled Network Impact
`AetherOptima` is an end-to-end, zero-dependency Python, SQLite, and Power BI decision suite engineered for full-service hub network optimization, IATA seasonal (`S27` / `W27`) capacity allocation, fleet turnover evaluation, and schedule profitability supervision.

| Commercial & Operational KPI | Scenario A: Static Baseline | Scenario B: Optimized Plan | Variance / Strategic Impact |
| :--- | :---: | :---: | :---: |
| **Annual Operating Profit** | `$4,359.28M` | **`$4,707.83M`** | **`+$348.55M (+8.0%)` Net Profit Uplift** |
| **Unit Operating Cost (CASK)** | `5.549 USc` | **`5.475 USc`** | **`-0.074 USc (-1.3%)` Structural Cost Reduction** |
| **Unit Operating Revenue (RASK)** | `13.147 USc` | **`12.784 USc`** | Volume-accretive gauge & frequency expansion |
| **+20% Jet A-1 Fuel Stress Test** | — | **`$4,457.79M`** | Outperforms unoptimized baseline by **`+$98.51M`** |
| **-2 Widebody Delivery Delay** | — | **`$4,707.83M`** | Zero profit erosion via tail pool buffer |

---

## 14 Integrated Airline Network Planning Disciplines
1. **Core Airline Unit Economics:** ASK, RPK, Load Factor (LF), Break-Even Load Factor (BELF), RASK, CASK, CASK ex-Fuel, and Route Operating Profit.
2. **3-Cabin Segmentation (`F / J / Y`):** Models dedicated First Class suites (`A380-800`, `B777-300ER`), Business Class, and Economy Class yields, demand, and cross-cabin spill recapture.
3. **Belly Cargo Payload Economics:** Models lower-deck freight capacity (`$/kg`) and enforces widebody payload floors on cargo-dense intercontinental trunks.
4. **Unconstrained Demand & Frequency Recapture:** Separates constrained boarded passengers from true market demand and models frequency-driven spill recapture.
5. **QSI & S-Curve Competitive Market Share:** Quantifies non-linear frequency share (`α = 1.35`) against regional hub competitors across 30 global routes.
6. **AUH 3-Bank Hub Wave Connectivity:** Evaluates Morning, Midday, and Evening bank synchronization and beyond-gateway network contribution (`$85/pax`).
7. **Route Lifecycle Portfolio Management:** Classifies routes into *Core Hub Trunk*, *Growth / Strategic*, and *Mature / Seasonal* tiers.
8. **IATA Seasonal (`S27` / `W27`) Econometric Forecaster:** Multi-factor GDP, global trade, and cabin price-elasticity forecasting validated via rolling 6-month backtesting.
9. **Constrained Fleet Assignment Model (FAM):** Optimizes aircraft gauge and weekly frequency across 7 fleet types (`A380-800`, `A350-1000`, `B787-9`, `B787-10`, `B777-300ER`, `A321neo LR`, `A320ceo`) subject to range, turnaround, tail count, and airport slot ceilings.
10. **Fleet Turnover & ESG Carbon Modeling:** Quantifies unit cost and CO₂ trajectory when retiring aging high-CASK frames for next-generation aircraft.
11. **Codeshare & Alliance SPA Evaluation:** Balances partner feed uplift (`Partner_EU_1`, `Partner_IN_1`, `Partner_NA_1`) against Special Prorate Agreement (`11%`) yield dilution.
12. **5-Scenario Financial Risk Stress-Test:** Benchmarks Baseline and Optimized plans against `+20%` Fuel Shock, `-10%` Yield Compression, and `-2` Widebody OEM Delivery Delay.
13. **Power BI Star Schema & DAX Governance:** Exports 7 normalized Fact and Dimension tables (`bi_dashboard/star_schema/`) with reconciled DAX measures.
14. **Executive Network Optimization Dossier:** Translates quantitative outputs into boardroom-ready fleet and schedule recommendations (`report/AUH_Hub_Network_and_Fleet_Optimization_Dossier.md`).

---

## Repository Architecture & Quick Execution
\\	ext
AetherOptima-Network-Intelligence/
├── src/
│   ├── 00_generate_network_data.py     # Phase 1: Deterministic 30-route, 7-fleet data generator (seed=42)
│   ├── 01_build_database.py            # Phase 2: SQLite warehouse & commercial KPI view builder
│   ├── 02_demand_forecasting.py        # Phase 3: IATA S27/W27 econometric & QSI S-curve forecaster
│   ├── 03_fleet_assignment_esg.py      # Phase 4: Constrained FAM, fleet turnover & 5-scenario stress-test
│   ├── 04_export_bi_star_schema.py     # Phase 5A: Power BI Star Schema CSV exporter
│   └── 05_generate_html_dashboard.py   # Phase 5B: Interactive HTML/SVG Executive Dashboard
├── sql/
│   ├── 01_schema.sql                   # Normalized relational DDL schema
│   └── 02_commercial_kpis.sql          # Airline unit economics & hub bank SQL views
├── bi_dashboard/
│   ├── star_schema/                    # 7 Power BI-ready Fact & Dimension CSVs
│   ├── PowerBI_DAX_Blueprint.md        # Reconciled DAX measures & 3-page wireframe
│   └── AetherOptima_Executive_Dashboard.html
├── report/
│   └── AUH_Hub_Network_and_Fleet_Optimization_Dossier.md
├── DISCLAIMER.md
├── .gitignore
└── README.md
Run the complete pipeline sequentially using **100% Python standard libraries** (zero third-party dependencies):
```powershell
py src/00_generate_network_data.py
py src/01_build_database.py
py src/02_demand_forecasting.py
py src/03_fleet_assignment_esg.py
py src/04_export_bi_star_schema.py
py src/05_generate_html_dashboard.py
```