-- Rebuild source_files to support multiple versions of one source path.
-- Existing source records and source IDs are preserved.

CREATE TABLE source_files_new (
    source_id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id TEXT NOT NULL,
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
    registered_at TEXT NOT NULL,
    source_path TEXT,
    source_mtime_ns INTEGER,
    last_seen_at TEXT
);

INSERT INTO source_files_new (
    source_id,
    machine_id,
    relative_path,
    file_type,
    size_bytes,
    sha256,
    registered_at,
    source_path,
    source_mtime_ns,
    last_seen_at
)
SELECT
    source_id,
    machine_id,
    relative_path,
    file_type,
    size_bytes,
    sha256,
    registered_at,
    source_path,
    source_mtime_ns,
    last_seen_at
FROM source_files;

DROP TABLE source_files;

ALTER TABLE source_files_new RENAME TO source_files;

-- One registry entry per machine, original source path, and content hash.
CREATE UNIQUE INDEX uq_source_file_version
ON source_files(machine_id, source_path, sha256);

CREATE INDEX idx_source_machine
ON source_files(machine_id);

CREATE INDEX idx_source_file_type
ON source_files(file_type);

CREATE INDEX idx_source_path
ON source_files(machine_id, source_path);