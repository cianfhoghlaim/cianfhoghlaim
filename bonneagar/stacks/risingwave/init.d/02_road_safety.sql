-- =============================================================================
-- CIANCHOSAINT Road-Risk Streaming SQL (RisingWave init.d/02_road_safety.sql)
-- =============================================================================
-- Watermarked 15-minute H3_HEXAGON road-harm scoring pipeline matching Plan 02:
--   - ZERO PII / ANPR / individual-identifier columns (strictly H3_HEXAGON scope)
--   - Works with direct SQL inserts, Kafka/Redpanda connectors (uncommented at
--     deployment time), or local DuckDB batch fallback when RisingWave (:4566)
--     is offline (USE_LOCAL_SCRAPES=true).
--   - Idempotent DDL (IF NOT EXISTS).

CREATE SCHEMA IF NOT EXISTS road_safety;

-- Static sensor-to-H3 lookup avoids expensive runtime ST_Intersects joins
CREATE TABLE IF NOT EXISTS road_safety.dim_sensor_h3_map (
    sensor_id           VARCHAR PRIMARY KEY,
    source_family       VARCHAR NOT NULL, -- 'met_eireann' | 'tii_rwis' | 'webtris' | 'tii_loop' | 'ea_flood'
    jurisdiction        VARCHAR NOT NULL, -- 'IE' | 'NI' | 'ENG'
    native_crs_epsg     INT     NOT NULL, -- 2157 | 29903 | 27700
    h3_res9             VARCHAR NOT NULL,
    h3_res6_parent      VARCHAR NOT NULL,
    signal_phasing_mode VARCHAR NOT NULL, -- 'ROI_DIRECT_RED_TO_GREEN' | 'UK_NI_RED_AMBER_2S'
    hospital_iso_norm   DOUBLE PRECISION NOT NULL DEFAULT 0.25
);

-- Raw weather / radar / RWIS events (attach Kafka/Redpanda connector in prod if desired)
CREATE TABLE IF NOT EXISTS road_safety.rw_weather_radar_raw (
    event_id        VARCHAR,
    sensor_id       VARCHAR NOT NULL,
    h3_res9         VARCHAR NOT NULL,
    event_time      TIMESTAMPTZ NOT NULL,
    rain_mm_hr      DOUBLE PRECISION DEFAULT 0.0,
    pavement_temp_c DOUBLE PRECISION,
    wind_kmh        DOUBLE PRECISION DEFAULT 0.0,
    mu_surface_est  DOUBLE PRECISION DEFAULT 0.70,
    warning_active  BOOLEAN DEFAULT FALSE,
    WATERMARK FOR event_time AS event_time - INTERVAL '10 minutes'
);

-- Raw traffic flow & 44t HGV share (NH WebTRIS 15-min MIDAS/TMU, TII loops)
CREATE TABLE IF NOT EXISTS road_safety.rw_traffic_flows_raw (
    event_id        VARCHAR,
    sensor_id       VARCHAR NOT NULL,
    h3_res9         VARCHAR NOT NULL,
    event_time      TIMESTAMPTZ NOT NULL,
    vehicle_count   INT DEFAULT 0,
    avg_speed_kmh   DOUBLE PRECISION DEFAULT 0.0,
    hgv_pct         DOUBLE PRECISION DEFAULT 0.0,
    WATERMARK FOR event_time AS event_time - INTERVAL '10 minutes'
);

-- Raw disruption events (DATEX II v3.4, Street Manager USRN, TrafficwatchNI, EA Flood)
CREATE TABLE IF NOT EXISTS road_safety.rw_disruptions_raw (
    event_id            VARCHAR,
    source              VARCHAR NOT NULL, -- 'DATEX2' | 'STREET_MANAGER' | 'TRAFFICWATCH_NI' | 'EA_FLOOD'
    h3_res9             VARCHAR NOT NULL,
    event_time          TIMESTAMPTZ NOT NULL,
    severity_factor     DOUBLE PRECISION DEFAULT 0.5,
    is_hgv_diversion    BOOLEAN DEFAULT FALSE,
    licence_id          VARCHAR NOT NULL,
    WATERMARK FOR event_time AS event_time - INTERVAL '10 minutes'
);

-- 15-minute tumbling window of normalized H3_HEXAGON live conditions
CREATE MATERIALIZED VIEW IF NOT EXISTS road_safety.mv_h3_res9_live_conditions AS
WITH wx AS (
    SELECT
        window_start,
        window_end,
        h3_res9,
        MAX(rain_mm_hr)     AS max_rain_mm_hr,
        MIN(mu_surface_est) AS min_mu_surface,
        BOOL_OR(warning_active) AS any_warning
    FROM TUMBLE(road_safety.rw_weather_radar_raw, event_time, INTERVAL '15 minutes')
    GROUP BY window_start, window_end, h3_res9
),
tf AS (
    SELECT
        window_start,
        window_end,
        h3_res9,
        SUM(vehicle_count) AS total_vehicles,
        AVG(hgv_pct)       AS avg_hgv_pct,
        AVG(avg_speed_kmh) AS avg_speed_kmh
    FROM TUMBLE(road_safety.rw_traffic_flows_raw, event_time, INTERVAL '15 minutes')
    GROUP BY window_start, window_end, h3_res9
),
ds AS (
    SELECT
        window_start,
        window_end,
        h3_res9,
        MAX(severity_factor)       AS max_disruption_severity,
        BOOL_OR(is_hgv_diversion)  AS active_hgv_diversion
    FROM TUMBLE(road_safety.rw_disruptions_raw, event_time, INTERVAL '15 minutes')
    GROUP BY window_start, window_end, h3_res9
)
SELECT
    COALESCE(wx.window_start, tf.window_start, ds.window_start) AS window_start,
    COALESCE(wx.window_end,   tf.window_end,   ds.window_end)   AS window_end,
    COALESCE(wx.h3_res9,      tf.h3_res9,      ds.h3_res9)      AS h3_res9,
    'H3_HEXAGON'                                                AS entity_scope,
    COALESCE(wx.min_mu_surface, 0.70)                           AS min_mu_surface,
    COALESCE(wx.any_warning, FALSE)                             AS any_warning,
    COALESCE(tf.total_vehicles, 0)                              AS total_vehicles,
    COALESCE(tf.avg_hgv_pct, 0.0)                               AS avg_hgv_pct,
    COALESCE(tf.avg_speed_kmh, 0.0)                             AS avg_speed_kmh,
    COALESCE(ds.max_disruption_severity, 0.0)                   AS max_disruption_severity,
    COALESCE(ds.active_hgv_diversion, FALSE)                    AS active_hgv_diversion
FROM wx
FULL OUTER JOIN tf
    ON wx.window_start = tf.window_start AND wx.h3_res9 = tf.h3_res9
FULL OUTER JOIN ds
    ON COALESCE(wx.window_start, tf.window_start) = ds.window_start
   AND COALESCE(wx.h3_res9, tf.h3_res9) = ds.h3_res9;

-- 5-factor 15-minute Expected Road-Harm Score (geometric 5th-root in [0, 1])
CREATE MATERIALIZED VIEW IF NOT EXISTS road_safety.mv_h3_res9_road_harm_score AS
SELECT
    c.window_start,
    c.window_end,
    c.h3_res9,
    COALESCE(d.jurisdiction, 'BI_SHARED') AS jurisdiction,
    'H3_HEXAGON'                          AS entity_scope,
    LEAST(1.0, GREATEST(0.05, (c.total_vehicles::DOUBLE PRECISION / 500.0) * (1.0 + c.avg_hgv_pct / 100.0))) AS exposure_norm,
    LEAST(1.0, GREATEST(0.05, (0.70 / GREATEST(0.12, c.min_mu_surface)) * (GREATEST(1.0, c.avg_speed_kmh) / 100.0))) AS kinematic_overrun_norm,
    LEAST(1.0, GREATEST(0.05, GREATEST(c.max_disruption_severity, CASE WHEN c.any_warning OR c.active_hgv_diversion THEN 0.75 ELSE 0.10 END))) AS disruption_norm,
    CASE
        WHEN EXTRACT(DOW FROM c.window_start) IN (0, 5, 6)
             AND (EXTRACT(HOUR FROM c.window_start) >= 20 OR EXTRACT(HOUR FROM c.window_start) < 4)
        THEN 0.85
        ELSE 0.35
    END AS temporal_cohort_norm,
    LEAST(1.0, GREATEST(0.05, COALESCE(d.hospital_iso_norm, 0.25))) AS hospital_isolation_norm,
    POWER(
        LEAST(1.0, GREATEST(0.05, (c.total_vehicles::DOUBLE PRECISION / 500.0) * (1.0 + c.avg_hgv_pct / 100.0)))
        * LEAST(1.0, GREATEST(0.05, (0.70 / GREATEST(0.12, c.min_mu_surface)) * (GREATEST(1.0, c.avg_speed_kmh) / 100.0)))
        * LEAST(1.0, GREATEST(0.05, GREATEST(c.max_disruption_severity, CASE WHEN c.any_warning OR c.active_hgv_diversion THEN 0.75 ELSE 0.10 END)))
        * (CASE WHEN EXTRACT(DOW FROM c.window_start) IN (0, 5, 6) AND (EXTRACT(HOUR FROM c.window_start) >= 20 OR EXTRACT(HOUR FROM c.window_start) < 4) THEN 0.85 ELSE 0.35 END)
        * LEAST(1.0, GREATEST(0.05, COALESCE(d.hospital_iso_norm, 0.25))),
        0.2
    ) AS road_harm_score
FROM road_safety.mv_h3_res9_live_conditions c
LEFT JOIN road_safety.dim_sensor_h3_map d
    ON d.h3_res9 = c.h3_res9;

-- High-risk alert spikes for HITL supervisor review (zero auto-tasking)
CREATE MATERIALIZED VIEW IF NOT EXISTS road_safety.mv_h3_res9_alert_spikes AS
SELECT
    window_start,
    window_end,
    h3_res9,
    jurisdiction,
    entity_scope,
    road_harm_score,
    CASE
        WHEN road_harm_score >= 0.75 THEN 'CRITICAL'
        WHEN road_harm_score >= 0.55 THEN 'HIGH'
        WHEN road_harm_score >= 0.35 THEN 'MODERATE'
        ELSE 'LOW'
    END AS risk_band
FROM road_safety.mv_h3_res9_road_harm_score
WHERE road_harm_score >= 0.55;
