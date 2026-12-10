CREATE TABLE IF NOT EXISTS source_files (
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
        ),    size_bytes INTEGER NOT NULL,
    sha256 TEXT NOT NULL,
    registered_at TEXT NOT NULL
);
