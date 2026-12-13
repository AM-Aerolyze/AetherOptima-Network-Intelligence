-- ============================================================================
-- AetherOptima: Enterprise Airline Route, Fleet and Network Optimization Suite
-- Module: sql/01_schema.sql (Phase 2 — Relational Warehouse Schema)
-- ============================================================================
-- DATA GOVERNANCE & CONFIDENTIALITY NOTICE:
-- All tables and records populated into this database represent 100% synthetic
-- simulation data (seed=42) for a hypothetical Abu Dhabi (AUH) hub carrier.
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_route_performance;
DROP TABLE IF EXISTS dim_macro_periods;
DROP TABLE IF EXISTS dim_routes;
DROP TABLE IF EXISTS dim_fleet;

CREATE TABLE dim_fleet (
    fleet_id TEXT PRIMARY KEY,
    aircraft_type TEXT NOT NULL,
    category TEXT NOT NULL,
    generation TEXT NOT NULL,
    tails_available INTEGER NOT NULL,
    seats_f INTEGER NOT NULL,
    seats_j INTEGER NOT NULL,
    seats_y INTEGER NOT NULL,
    total_seats INTEGER NOT NULL,
    max_range_km INTEGER NOT NULL,
    cruise_speed_kmh INTEGER NOT NULL,
    turnaround_mins INTEGER NOT NULL,
    max_daily_block_hrs REAL NOT NULL,
    cargo_cap_tonnes REAL NOT NULL,
    fuel_burn_kg_per_bh INTEGER NOT NULL,
    co2_kg_per_bh INTEGER NOT NULL,
    fixed_ownership_usd_per_bh REAL NOT NULL,
    crew_maint_usd_per_bh REAL NOT NULL
);

CREATE TABLE dim_routes (
    route_id TEXT PRIMARY KEY,
    origin_iata TEXT NOT NULL,
    dest_iata TEXT NOT NULL,
    dest_city TEXT NOT NULL,
    dest_country TEXT NOT NULL,
    region TEXT NOT NULL,
    distance_km INTEGER NOT NULL,
    lifecycle_stage TEXT NOT NULL,
    hub_wave_bank TEXT NOT NULL,
    assigned_fleet_id TEXT NOT NULL,
    weekly_frequency INTEGER NOT NULL,
    slot_cap_weekly INTEGER NOT NULL,
    base_y_yield_usd_rpk REAL NOT NULL,
    j_yield_multiplier REAL NOT NULL,
    f_yield_multiplier REAL NOT NULL,
    cargo_yield_usd_per_kg REAL NOT NULL,
    corporate_mix_share REAL NOT NULL,
    hub_connectivity_ratio REAL NOT NULL,
    competitor_weekly_freq INTEGER NOT NULL,
    codeshare_partner TEXT NOT NULL,
    partner_feed_share REAL NOT NULL,
    FOREIGN KEY (assigned_fleet_id) REFERENCES dim_fleet(fleet_id)
);

CREATE TABLE dim_macro_periods (
    period_id TEXT PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    period_label TEXT NOT NULL,
    iata_season TEXT NOT NULL,
    season_type TEXT NOT NULL,
    days_in_month INTEGER NOT NULL,
    uae_nonoil_gdp_pct REAL NOT NULL,
    global_trade_index REAL NOT NULL,
    jet_fuel_usd_per_kg REAL NOT NULL,
    avg_fare_index REAL NOT NULL,
    season_mult_eu_na REAL NOT NULL,
    season_mult_south_asia REAL NOT NULL,
    season_mult_mena REAL NOT NULL,
    season_mult_apac REAL NOT NULL
);

CREATE TABLE fact_route_performance (
    fact_id TEXT PRIMARY KEY,
    period_id TEXT NOT NULL,
    route_id TEXT NOT NULL,
    fleet_id TEXT NOT NULL,
    weekly_frequency INTEGER NOT NULL,
    monthly_sectors INTEGER NOT NULL,
    sector_block_hrs REAL NOT NULL,
    monthly_block_hrs REAL NOT NULL,
    seats_cap_f INTEGER NOT NULL,
    seats_cap_j INTEGER NOT NULL,
    seats_cap_y INTEGER NOT NULL,
    seats_cap_total INTEGER NOT NULL,
    unconstrained_demand_f INTEGER NOT NULL,
    unconstrained_demand_j INTEGER NOT NULL,
    unconstrained_demand_y INTEGER NOT NULL,
    pax_carried_f INTEGER NOT NULL,
    pax_carried_j INTEGER NOT NULL,
    pax_carried_y INTEGER NOT NULL,
    pax_spilled_f INTEGER NOT NULL,
    pax_spilled_j INTEGER NOT NULL,
    pax_spilled_y INTEGER NOT NULL,
    codeshare_feed_pax INTEGER NOT NULL,
    beyond_gateway_pax INTEGER NOT NULL,
    qsi_market_share REAL NOT NULL,
    ask_total INTEGER NOT NULL,
    rpk_f INTEGER NOT NULL,
    rpk_j INTEGER NOT NULL,
    rpk_y INTEGER NOT NULL,
    yield_f_usd_rpk REAL NOT NULL,
    yield_j_usd_rpk REAL NOT NULL,
    yield_y_usd_rpk REAL NOT NULL,
    rev_pax_f_usd REAL NOT NULL,
    rev_pax_j_usd REAL NOT NULL,
    rev_pax_y_usd REAL NOT NULL,
    cargo_cap_kg REAL NOT NULL,
    cargo_carried_kg REAL NOT NULL,
    rev_cargo_usd REAL NOT NULL,
    spa_prorate_dilution_usd REAL NOT NULL,
    fuel_burn_kg REAL NOT NULL,
    co2_emissions_kg REAL NOT NULL,
    cost_fuel_usd REAL NOT NULL,
    cost_ownership_usd REAL NOT NULL,
    cost_crew_maint_usd REAL NOT NULL,
    cost_nav_handling_usd REAL NOT NULL,
    FOREIGN KEY (period_id) REFERENCES dim_macro_periods(period_id),
    FOREIGN KEY (route_id) REFERENCES dim_routes(route_id),
    FOREIGN KEY (fleet_id) REFERENCES dim_fleet(fleet_id)
);

CREATE INDEX idx_fact_period ON fact_route_performance(period_id);
CREATE INDEX idx_fact_route ON fact_route_performance(route_id);
CREATE INDEX idx_fact_fleet ON fact_route_performance(fleet_id);
