-- Add original source identity and change-detection metadata.
ALTER TABLE source_files
ADD COLUMN source_path TEXT;

ALTER TABLE source_files
ADD COLUMN source_mtime_ns INTEGER;

ALTER TABLE source_files
ADD COLUMN last_seen_at TEXT;

-- Preserve the existing registration timestamp as the initial last-seen value.
UPDATE source_files
SET last_seen_at = registered_at
WHERE last_seen_at IS NULL;

-- Different versions of the same source file are allowed.
-- The same content version must not be registered twice.
CREATE UNIQUE INDEX IF NOT EXISTS uq_source_file_version
ON source_files(machine_id, source_path, sha256);

CREATE INDEX IF NOT EXISTS idx_source_path
ON source_files(machine_id, source_path);


-- One execution attempt per machine per collection cycle.
CREATE TABLE IF NOT EXISTS machine_runs (
    run_id INTEGER PRIMARY KEY AUTOINCREMENT,

    cycle_id TEXT NOT NULL,
    machine_id TEXT NOT NULL,
    stage TEXT NOT NULL,

    started_at TEXT NOT NULL,
    finished_at TEXT,

    status TEXT NOT NULL
        CHECK (status IN ('running', 'success', 'partial', 'failed')),

    files_discovered INTEGER NOT NULL DEFAULT 0,
    files_copied INTEGER NOT NULL DEFAULT 0,
    files_skipped INTEGER NOT NULL DEFAULT 0,
    files_failed INTEGER NOT NULL DEFAULT 0,

    CHECK (files_discovered >= 0),
    CHECK (files_copied >= 0),
    CHECK (files_skipped >= 0),
    CHECK (files_failed >= 0)
);

CREATE INDEX IF NOT EXISTS idx_machine_runs_machine
ON machine_runs(machine_id);

CREATE INDEX IF NOT EXISTS idx_machine_runs_cycle
ON machine_runs(cycle_id);

CREATE INDEX IF NOT EXISTS idx_machine_runs_status
ON machine_runs(status);


-- Multiple errors can belong to one machine execution.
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