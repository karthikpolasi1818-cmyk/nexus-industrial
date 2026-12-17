CREATE EXTENSION IF NOT EXISTS timescaledb;
CREATE TABLE IF NOT EXISTS equipment_dimension(
 equipment_id text PRIMARY KEY,
 label text NOT NULL,
 source text NOT NULL,
 criticality integer NOT NULL CHECK(criticality BETWEEN 1 AND 5)
);
CREATE TABLE IF NOT EXISTS sensor_samples(
 observed_at timestamptz NOT NULL,
 equipment_id text NOT NULL REFERENCES equipment_dimension(equipment_id),
 event_id text NOT NULL,
 cycle integer NOT NULL CHECK(cycle>0),
 signal text NOT NULL,
 value double precision NOT NULL,
 PRIMARY KEY(observed_at,event_id,signal)
);
SELECT create_hypertable('sensor_samples',by_range('observed_at'),if_not_exists=>true);
CREATE INDEX IF NOT EXISTS sensor_samples_equipment_idx ON sensor_samples(equipment_id,signal,observed_at DESC);
CREATE MATERIALIZED VIEW IF NOT EXISTS sensor_hourly
WITH (timescaledb.continuous) AS
SELECT time_bucket(INTERVAL '1 hour',observed_at) AS bucket,equipment_id,signal,
       avg(value) AS average,min(value) AS minimum,max(value) AS maximum,count(*) AS samples
FROM sensor_samples GROUP BY 1,2,3 WITH NO DATA;
SELECT add_continuous_aggregate_policy('sensor_hourly',
 start_offset=>INTERVAL '7 days',end_offset=>INTERVAL '1 hour',
 schedule_interval=>INTERVAL '1 hour',if_not_exists=>true);
-- No destructive retention is enabled by default.
