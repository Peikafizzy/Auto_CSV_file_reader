CREATE TABLE IF NOT EXISTS source_files (
    source_id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL,
    relative_path TEXT NOT NULL,
    file_type TEXT NOT NULL CHECK (file_type IN ('csv', 'xml')),
    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    registered_at TEXT NOT NULL,
    source_path TEXT,
    source_mtime_ns INTEGER,
    last_seen_at TEXT
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_source_file_version
ON source_files(machine_id, source_path, sha256);

CREATE INDEX IF NOT EXISTS idx_source_machine
ON source_files(machine_id);

CREATE INDEX IF NOT EXISTS idx_source_file_type
ON source_files(file_type);

CREATE INDEX IF NOT EXISTS idx_source_path
ON source_files(machine_id, source_path);