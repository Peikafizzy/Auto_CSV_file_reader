PRAGMA foreign_keys = ON;

-- =====================================================
-- 1. Schema migration tracking
-- =====================================================

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);


-- =====================================================
-- 2. Source file registry
-- One record per machine + original source path.
-- SHA-256 is content metadata, NOT file identity.
-- =====================================================

CREATE TABLE IF NOT EXISTS source_files (
    source_id INTEGER PRIMARY KEY AUTOINCREMENT,

    machine_id TEXT NOT NULL,
    source_path TEXT NOT NULL,
    relative_path TEXT NOT NULL,

    file_type TEXT NOT NULL CHECK (
        file_type IN (
            'csv',
            'xml',
            'log',
            'txt',
            'json',
            'parquet',
            'avro',
            'orc'
        )
    ),

    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,

    source_mtime_ns INTEGER NOT NULL,

    registered_at TEXT NOT NULL,
    last_seen_at TEXT NOT NULL,

    CONSTRAINT uq_source_file_identity
        UNIQUE (machine_id, source_path)
);

CREATE INDEX IF NOT EXISTS idx_source_machine
ON source_files(machine_id);

CREATE INDEX IF NOT EXISTS idx_source_file_type
ON source_files(file_type);


-- =====================================================
-- 3. Machine execution tracking
-- One record per machine execution attempt.
-- =====================================================

CREATE TABLE IF NOT EXISTS machine_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,

    cycle_id TEXT NOT NULL,
    machine_id TEXT NOT NULL,
    stage TEXT NOT NULL,

    started_at TEXT NOT NULL,
    finished_at TEXT,

    status TEXT NOT NULL CHECK (
        status IN ('running', 'success', 'partial', 'failed')
    ),

    files_discovered INTEGER NOT NULL DEFAULT 0
        CHECK (files_discovered >= 0),

    files_copied INTEGER NOT NULL DEFAULT 0
        CHECK (files_copied >= 0),

    files_skipped INTEGER NOT NULL DEFAULT 0
        CHECK (files_skipped >= 0),

    files_failed INTEGER NOT NULL DEFAULT 0
        CHECK (files_failed >= 0)
);

CREATE INDEX IF NOT EXISTS idx_machine_runs_machine
ON machine_runs(machine_id);

CREATE INDEX IF NOT EXISTS idx_machine_runs_cycle
ON machine_runs(cycle_id);

CREATE INDEX IF NOT EXISTS idx_machine_runs_status
ON machine_runs(status);


-- =====================================================
-- 4. Machine error tracking
-- Multiple errors can belong to one machine run.
-- =====================================================

CREATE TABLE IF NOT EXISTS machine_errors (
    error_id INTEGER PRIMARY KEY AUTOINCREMENT,

    run_id INTEGER NOT NULL,

    operation TEXT NOT NULL,
    source_path TEXT,

    error_type TEXT NOT NULL,
    error_message TEXT NOT NULL,
    traceback TEXT,

    occurred_at TEXT NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES machine_runs(run_id)
        ON DELETE RESTRICT
);

CREATE INDEX IF NOT EXISTS idx_machine_errors_run
ON machine_errors(run_id);

CREATE INDEX IF NOT EXISTS idx_machine_errors_time
ON machine_errors(occurred_at);
