"""SQLite şeması (v0). metrics ve style_rules tabloları v1'de eklenecek."""

SCHEMA = """
CREATE TABLE IF NOT EXISTS agent_runs (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at    TEXT    NOT NULL,             -- UTC ISO-8601
    finished_at   TEXT,
    mode          TEXT    NOT NULL CHECK (mode IN ('kuru', 'gercek')),
    agent         TEXT    NOT NULL,
    model         TEXT,
    params_json   TEXT,
    requested     INTEGER NOT NULL DEFAULT 0,
    produced      INTEGER NOT NULL DEFAULT 0,
    rejected      INTEGER NOT NULL DEFAULT 0,
    llm_calls     INTEGER NOT NULL DEFAULT 0,
    input_tokens  INTEGER NOT NULL DEFAULT 0,
    output_tokens INTEGER NOT NULL DEFAULT 0,
    cost_usd      REAL    NOT NULL DEFAULT 0,   -- gerçek harcama
    est_cost_usd  REAL    NOT NULL DEFAULT 0,   -- kuru moddaki tahmin
    status        TEXT    NOT NULL DEFAULT 'calisiyor'
                  CHECK (status IN ('calisiyor', 'tamam', 'kismi', 'tavan', 'hata')),
    error         TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id        INTEGER REFERENCES agent_runs(id),
    created_at    TEXT    NOT NULL,
    status        TEXT    NOT NULL DEFAULT 'taslak'
                  CHECK (status IN ('taslak', 'onaylandi', 'reddedildi', 'paylasildi')),
    pillar        TEXT,
    format        TEXT,
    hook          TEXT,
    payload_json  TEXT    NOT NULL,
    reject_reason TEXT,
    note          TEXT
);

CREATE INDEX IF NOT EXISTS idx_posts_created ON posts (created_at);
CREATE INDEX IF NOT EXISTS idx_runs_started  ON agent_runs (started_at);
"""
