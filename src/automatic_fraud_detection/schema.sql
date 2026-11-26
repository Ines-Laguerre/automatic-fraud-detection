CREATE TABLE IF NOT EXISTS transactions (
    trans_num CHAR(32) PRIMARY KEY,
    api_index INTEGER NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    amt NUMERIC(12, 2) NOT NULL,
    category TEXT NOT NULL,
    merchant TEXT NOT NULL,
    state CHAR(2) NOT NULL,
    is_fraud BOOLEAN NOT NULL,
    fraud_score DOUBLE PRECISION NOT NULL,
    predicted_fraud BOOLEAN NOT NULL,
    model_version TEXT NOT NULL,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS quarantine (
    run_id TEXT NOT NULL,
    api_index INTEGER NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reason TEXT NOT NULL,
    received_columns TEXT[] NOT NULL,
    payload JSONB NOT NULL,
    PRIMARY KEY (run_id, api_index)
);

CREATE TABLE IF NOT EXISTS run_metrics (
    run_id TEXT PRIMARY KEY,
    logical_date TIMESTAMPTZ NOT NULL,
    received INTEGER NOT NULL,
    rejected INTEGER NOT NULL,
    inserted INTEGER NOT NULL,
    predicted_frauds INTEGER NOT NULL,
    duration_seconds DOUBLE PRECISION NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
