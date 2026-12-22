-- Version 1: intake, pages, jobs and the activity log.
-- IDs are random UUIDs stored as text. Times are UTC in ISO 8601.

CREATE TABLE imports (
    id           TEXT PRIMARY KEY,
    folder_path  TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'completed')),
    total_files  INTEGER NOT NULL DEFAULT 0 CHECK (total_files >= 0),
    created_at   TEXT NOT NULL,
    finished_at  TEXT
) STRICT;

CREATE TABLE documents (
    id                  TEXT PRIMARY KEY,
    import_id           TEXT REFERENCES imports (id),
    original_file_name  TEXT NOT NULL,
    folder_path         TEXT,
    sha256              TEXT NOT NULL CHECK (length(sha256) = 64),
    size_bytes          INTEGER NOT NULL CHECK (size_bytes >= 0),
    page_count          INTEGER CHECK (page_count >= 0),
    stored_path         TEXT,
    status              TEXT NOT NULL CHECK (status IN
                            ('queued', 'reading', 'indexed', 'needs_review', 'duplicate', 'failed')),
    failure_code        TEXT,
    failure_reason      TEXT,
    duplicate_of        TEXT REFERENCES documents (id),
    created_at          TEXT NOT NULL,

    -- A duplicate is reported as its own row, points at the first document and
    -- has no stored file. Everything else has a stored file.
    CHECK ((status = 'duplicate') = (duplicate_of IS NOT NULL)),
    CHECK ((status = 'duplicate') = (stored_path IS NULL)),
    CHECK (status <> 'failed' OR failure_reason IS NOT NULL)
) STRICT;

-- The database itself refuses a second stored copy of the same content, even if
-- two imports run at the same time.
CREATE UNIQUE INDEX one_stored_copy_per_hash ON documents (sha256) WHERE duplicate_of IS NULL;
CREATE INDEX documents_by_status ON documents (status);
CREATE INDEX documents_by_import ON documents (import_id);

CREATE TABLE pages (
    id              TEXT PRIMARY KEY,
    document_id     TEXT NOT NULL REFERENCES documents (id),
    page_number     INTEGER NOT NULL CHECK (page_number >= 1),
    status          TEXT NOT NULL CHECK (status IN ('read', 'failed')),
    text            TEXT,
    text_source     TEXT CHECK (text_source IN ('digital', 'ocr')),
    confidence      REAL CHECK (confidence BETWEEN 0 AND 1),
    engine          TEXT,
    engine_version  TEXT,
    words_json      TEXT CHECK (words_json IS NULL OR json_valid(words_json)),
    image_path      TEXT,
    image_width     INTEGER,
    image_height    INTEGER,
    error_code      TEXT,
    created_at      TEXT NOT NULL,

    UNIQUE (document_id, page_number),
    -- No page is dropped silently: it was read, or it says why not.
    CHECK (status <> 'read' OR (text IS NOT NULL AND text_source IS NOT NULL
                                AND confidence IS NOT NULL AND words_json IS NOT NULL)),
    CHECK (status <> 'failed' OR error_code IS NOT NULL)
) STRICT;

CREATE TABLE jobs (
    id             TEXT PRIMARY KEY,
    document_id    TEXT NOT NULL REFERENCES documents (id),
    status         TEXT NOT NULL DEFAULT 'queued'
                       CHECK (status IN ('queued', 'running', 'succeeded', 'failed')),
    stage          TEXT NOT NULL DEFAULT 'intake'
                       CHECK (stage IN ('intake', 'ocr', 'tagging', 'extraction', 'indexing')),
    attempts       INTEGER NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 3),
    error_code     TEXT,
    error_message  TEXT,
    created_at     TEXT NOT NULL,
    started_at     TEXT,
    updated_at     TEXT NOT NULL,
    finished_at    TEXT,

    CHECK (status <> 'failed' OR error_code IS NOT NULL)
) STRICT;

-- At start-up, jobs left as 'running' were cut off and must be queued again.
CREATE INDEX jobs_by_status ON jobs (status, created_at);
CREATE INDEX jobs_by_document ON jobs (document_id);

CREATE TABLE activity_log (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    at            TEXT NOT NULL,
    windows_user  TEXT NOT NULL,
    action        TEXT NOT NULL,
    subject_type  TEXT,
    subject_id    TEXT,
    details_json  TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(details_json))
) STRICT;

CREATE INDEX activity_by_time ON activity_log (at);

-- Entries cannot be changed. Deleting stays possible, because retention needs it.
CREATE TRIGGER activity_log_is_append_only BEFORE UPDATE ON activity_log
BEGIN
    SELECT RAISE(ABORT, 'activity log entries cannot be changed');
END;
