-- ============================================================================
-- AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
-- Module: sql/02_commercial_kpis.sql (Phase 2 — Commercial & Network KPI Views)
-- ============================================================================

DROP VIEW IF EXISTS vw_route_month_kpis;
DROP VIEW IF EXISTS vw_network_route_summary;
DROP VIEW IF EXISTS vw_hub_bank_summary;

CREATE VIEW vw_route_month_kpis AS
SELECT
    f.fact_id,
    f.period_id,
    m.year,
    m.month,
    m.period_label,
    m.iata_season,
    m.season_type,
    f.route_id,
    r.dest_iata,
    r.dest_city,
    r.region,
    r.distance_km,
    r.lifecycle_stage,
    r.hub_wave_bank,
    r.codeshare_partner,
    f.fleet_id,
    fl.aircraft_type,
    fl.generation AS fleet_generation,
    f.weekly_frequency,
    f.monthly_sectors,
    f.monthly_block_hrs,
    f.seats_cap_f,
    f.seats_cap_j,
    f.seats_cap_y,
    f.seats_cap_total,
    f.pax_carried_f,
    f.pax_carried_j,
    f.pax_carried_y,
    (f.pax_carried_f + f.pax_carried_j + f.pax_carried_y) AS pax_carried_total,
    f.pax_spilled_f,
    f.pax_spilled_j,
    f.pax_spilled_y,
    (f.pax_spilled_f + f.pax_spilled_j + f.pax_spilled_y) AS pax_spilled_total,
    f.codeshare_feed_pax,
    f.beyond_gateway_pax,
    f.qsi_market_share,
    f.ask_total,
    (f.rpk_f + f.rpk_j + f.rpk_y) AS rpk_total,
    -- Cabin & Overall Load Factors (%)
    ROUND(CASE WHEN f.seats_cap_f > 0 THEN (f.pax_carried_f * 100.0) / f.seats_cap_f ELSE 0 END, 2) AS lf_f_pct,
    ROUND(CASE WHEN f.seats_cap_j > 0 THEN (f.pax_carried_j * 100.0) / f.seats_cap_j ELSE 0 END, 2) AS lf_j_pct,
    ROUND(CASE WHEN f.seats_cap_y > 0 THEN (f.pax_carried_y * 100.0) / f.seats_cap_y ELSE 0 END, 2) AS lf_y_pct,
    ROUND(((f.rpk_f + f.rpk_j + f.rpk_y) * 100.0) / f.ask_total, 2) AS pax_load_factor_pct,
    -- Revenue Breakdown (USD)
    (f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd) AS rev_pax_total_usd,
    f.rev_pax_f_usd,
    f.rev_pax_j_usd,
    f.rev_pax_y_usd,
    f.rev_cargo_usd,
    ROUND((f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd + f.rev_cargo_usd - f.spa_prorate_dilution_usd), 2) AS net_operating_revenue_usd,
    -- Operating Costs Breakdown (USD)
    f.cost_fuel_usd,
    (f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd) AS cost_ex_fuel_usd,
    ROUND((f.cost_fuel_usd + f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd), 2) AS total_operating_cost_usd,
    -- Route Operating Margin & Beyond-Gateway Hub Network Contribution (USD)
    ROUND((f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd + f.rev_cargo_usd - f.spa_prorate_dilution_usd)
          - (f.cost_fuel_usd + f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd), 2) AS route_operating_profit_usd,
    ROUND(f.beyond_gateway_pax * 85.0, 2) AS beyond_gateway_network_value_usd,
    -- Unit Economics (US Cents per ASK / RPK)
    ROUND(((f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd + f.rev_cargo_usd - f.spa_prorate_dilution_usd) * 100.0) / f.ask_total, 4) AS rask_usc,
    ROUND(((f.cost_fuel_usd + f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd) * 100.0) / f.ask_total, 4) AS cask_usc,
    ROUND(((f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd) * 100.0) / f.ask_total, 4) AS cask_ex_fuel_usc,
    ROUND(((f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd) * 100.0) / NULLIF((f.rpk_f + f.rpk_j + f.rpk_y), 0), 4) AS blended_pax_yield_usc,
    -- Break-Even Load Factor (BELF %)
    ROUND(
        (
            ((f.cost_fuel_usd + f.cost_ownership_usd + f.cost_crew_maint_usd + f.cost_nav_handling_usd) * 100.0 / f.ask_total)
            / NULLIF(((f.rev_pax_f_usd + f.rev_pax_j_usd + f.rev_pax_y_usd) * 100.0 / NULLIF((f.rpk_f + f.rpk_j + f.rpk_y), 0)), 0)
        ) * 100.0,
        2
    ) AS belf_pct,
    f.fuel_burn_kg,
    f.co2_emissions_kg
FROM fact_route_performance f
JOIN dim_routes r ON f.route_id = r.route_id
JOIN dim_fleet fl ON f.fleet_id = fl.fleet_id
JOIN dim_macro_periods m ON f.period_id = m.period_id;

CREATE VIEW vw_network_route_summary AS
SELECT
    route_id,
    dest_city,
    region,
    distance_km,
    lifecycle_stage,
    hub_wave_bank,
    aircraft_type,
    ROUND(AVG(weekly_frequency), 1) AS avg_weekly_freq,
    SUM(pax_carried_total) AS total_pax_24m,
    SUM(pax_spilled_f) AS total_spilled_f_24m,
    SUM(pax_spilled_j) AS total_spilled_j_24m,
    ROUND(AVG(pax_load_factor_pct), 2) AS avg_lf_pct,
    ROUND(AVG(belf_pct), 2) AS avg_belf_pct,
    ROUND(AVG(rask_usc), 3) AS avg_rask_usc,
    ROUND(AVG(cask_usc), 3) AS avg_cask_usc,
    ROUND(SUM(net_operating_revenue_usd) / 1000000.0, 2) AS total_net_rev_musd,
    ROUND(SUM(route_operating_profit_usd) / 1000000.0, 2) AS total_op_profit_musd,
    ROUND(SUM(beyond_gateway_network_value_usd) / 1000000.0, 2) AS beyond_gateway_val_musd
FROM vw_route_month_kpis
GROUP BY route_id, dest_city, region, distance_km, lifecycle_stage, hub_wave_bank, aircraft_type;

CREATE VIEW vw_hub_bank_summary AS
SELECT
    hub_wave_bank,
    COUNT(DISTINCT route_id) AS active_routes,
    SUM(pax_carried_total) AS total_pax,
    SUM(beyond_gateway_pax) AS connecting_pax,
    ROUND((SUM(beyond_gateway_pax) * 100.0) / SUM(pax_carried_total), 2) AS hub_connectivity_pct,
    ROUND(SUM(net_operating_revenue_usd) / 1000000.0, 2) AS net_rev_musd,
    ROUND(SUM(route_operating_profit_usd) / 1000000.0, 2) AS op_profit_musd
FROM vw_route_month_kpis
GROUP BY hub_wave_bank;
