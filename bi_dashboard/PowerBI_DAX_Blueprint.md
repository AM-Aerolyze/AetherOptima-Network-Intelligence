# AetherOptima: Power BI Star Schema & DAX Governance Blueprint

## 1. Star Schema Data Model (`bi_dashboard/star_schema/`)
Import all 7 CSVs into Power BI Desktop (`Get Data > Text/CSV`) and configure active **One-to-Many (`1:*`)** single-direction relationships:
* `dim_routes[route_id]` (1) -> `fact_route_kpis_24m[route_id]` (*)
* `dim_routes[route_id]` (1) -> `fact_seasonal_forecasts[route_id]` (*)
* `dim_routes[route_id]` (1) -> `fact_optimized_network[route_id]` (*)
* `dim_fleet[fleet_id]` (1) -> `fact_route_kpis_24m[fleet_id]` (*)
* `dim_fleet[fleet_id]` (1) -> `fact_optimized_network[optimized_fleet_id]` (*)
* `dim_macro_periods[period_id]` (1) -> `fact_route_kpis_24m[period_id]` (*)
* `fact_risk_scenarios` (Disconnected Parameter/Benchmark Table for Scenario Cards)

## 2. Reconciled Core Airline DAX Measures
```dax
Total ASKs (M) = DIVIDE(SUM(fact_route_kpis_24m[ask_total]), 1000000, 0)
Total RPKs (M) = DIVIDE(SUM(fact_route_kpis_24m[rpk_total]), 1000000, 0)
Network Load Factor % = DIVIDE(SUM(fact_route_kpis_24m[rpk_total]), SUM(fact_route_kpis_24m[ask_total]), 0)
RASK (USc) = DIVIDE(SUM(fact_route_kpis_24m[net_operating_revenue_usd]) * 100, SUM(fact_route_kpis_24m[ask_total]), 0)
CASK (USc) = DIVIDE(SUM(fact_route_kpis_24m[total_operating_cost_usd]) * 100, SUM(fact_route_kpis_24m[ask_total]), 0)
CASK ex-Fuel (USc) = DIVIDE(SUM(fact_route_kpis_24m[cost_ex_fuel_usd]) * 100, SUM(fact_route_kpis_24m[ask_total]), 0)
Operating Profit (\$M) = DIVIDE(SUM(fact_route_kpis_24m[route_operating_profit_usd]), 1000000, 0)
Beyond-Gateway Hub Value (\$M) = DIVIDE(SUM(fact_route_kpis_24m[beyond_gateway_network_value_usd]), 1000000, 0)
Optimized Profit Uplift (\$M) = DIVIDE(SUM(fact_optimized_network[profit_uplift_usd]), 1000000, 0)
Premium Spill Recaptured (Pax) = SUM(fact_optimized_network[spilled_f_reduced]) + SUM(fact_optimized_network[spilled_j_reduced])
Net CO2 Delta (Tonnes) = SUM(fact_optimized_network[co2_delta_tonnes])
```

## 3. Three-Page Executive Dashboard Architecture
1. **Page 1 — Executive Network P&L & Hub Wave Governance:** KPI cards (`$4,707.83M` Optimized Profit, `+$348.55M` Uplift, `5.475c` CASK), AUH 3-Bank Wave Connectivity Matrix (Morning/Midday/Evening), and Route Profit vs. Beyond-Gateway Value scatter plot.
2. **Page 2 — 3-Cabin (`F/J/Y`) Yield, Spill & QSI Competitive Share:** Cabin load-factor waterfall, S27/W27 Premium Spill exposure ranking (`AUH-LHR`, `AUH-JFK`, `AUH-SYD`, `AUH-IAD`, `AUH-ORD`), and QSI S-curve frequency share vs. regional competitors.
3. **Page 3 — Constrained Fleet Assignment, ESG Turnover & Stress-Test Scenarios:** Before-vs-after gauge/frequency assignment table, fleet turnover CO2 reduction tracker, and the 5-Scenario Stress-Test bar chart (`Baseline`, `Optimized`, `+20% Fuel Shock`, `-10% Yield Drop`, `-2 Widebody Delay`).
