"""The database, created from nothing, and the rules it enforces itself."""

import sqlite3
from uuid import uuid4

import pytest

from app import config, database

NOW = "2026-12-22T09:00:00Z"


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "new.db"
    database.migrate(path)
    connection = database.connect(path)
    yield connection
    connection.close()


def add_document(db, sha256="a" * 64, status="queued", stored_path="originals/a.pdf", duplicate_of=None):
    document_id = str(uuid4())
    db.execute(
        "INSERT INTO documents (id, original_file_name, sha256, size_bytes, stored_path, status,"
        " duplicate_of, created_at) VALUES (?, 'a.pdf', ?, 1, ?, ?, ?, ?)",
        (document_id, sha256, stored_path, status, duplicate_of, NOW),
    )
    return document_id


def test_created_from_empty(db):
    tables = {r["name"] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert {"documents", "pages", "jobs", "imports", "activity_log"} <= tables
    assert db.execute("PRAGMA user_version").fetchone()[0] == 1
    assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_migrating_twice_keeps_the_data(tmp_path):
    path = tmp_path / "new.db"
    database.migrate(path)
    connection = database.connect(path)
    add_document(connection)
    connection.close()
    assert database.migrate(path) == 1
    connection = database.connect(path)
    assert connection.execute("SELECT count(*) FROM documents").fetchone()[0] == 1
    connection.close()


def test_a_broken_migration_leaves_nothing_behind(tmp_path, monkeypatch):
    scripts = tmp_path / "migrations"
    scripts.mkdir()
    (scripts / "001_bad.sql").write_text("CREATE TABLE half (id TEXT); CREATE TABLE oops (;")
    monkeypatch.setattr(database, "MIGRATIONS", scripts)
    path = tmp_path / "new.db"
    with pytest.raises(sqlite3.Error):
        database.migrate(path)
    connection = database.connect(path)
    assert connection.execute("SELECT count(*) FROM sqlite_master").fetchone()[0] == 0
    assert connection.execute("PRAGMA user_version").fetchone()[0] == 0
    connection.close()


def test_starting_the_app_creates_the_database(client, tmp_path):
    assert (tmp_path / "data" / database.FILE_NAME).is_file()


def test_same_content_cannot_be_stored_twice(db):
    first = add_document(db)
    with pytest.raises(sqlite3.IntegrityError):
        add_document(db, stored_path="originals/b.pdf")
    add_document(db, status="duplicate", stored_path=None, duplicate_of=first)
    add_document(db, status="duplicate", stored_path=None, duplicate_of=first)


def test_a_duplicate_cannot_have_a_stored_file(db):
    first = add_document(db)
    with pytest.raises(sqlite3.IntegrityError):
        add_document(db, status="duplicate", stored_path="originals/b.pdf", duplicate_of=first)


def test_a_failed_document_must_say_why(db):
    with pytest.raises(sqlite3.IntegrityError):
        add_document(db, status="failed")


def test_a_job_stops_at_three_attempts_and_needs_a_real_document(db):
    add_job = (
        "INSERT INTO jobs (id, document_id, attempts, created_at, updated_at) VALUES (?, ?, ?, ?, ?)"
    )
    document_id = add_document(db)
    db.execute(add_job, (str(uuid4()), document_id, 3, NOW, NOW))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(add_job, (str(uuid4()), document_id, 4, NOW, NOW))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(add_job, (str(uuid4()), str(uuid4()), 0, NOW, NOW))


def test_activity_entries_cannot_be_changed(db):
    db.execute(
        "INSERT INTO activity_log (at, windows_user, action) VALUES (?, 'user', 'test')", (NOW,)
    )
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("UPDATE activity_log SET action = 'changed'")


def test_data_folder_must_be_outside_the_code(monkeypatch):
    monkeypatch.setenv("DOCINTEL_DATA_DIR", str(config.PROJECT_ROOT / "data"))
    with pytest.raises(RuntimeError):
        config.data_dir()
