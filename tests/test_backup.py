import sqlite3
import pytest
from scripts.db_backup import backup_database
from scripts.db_restore import restore_database


def make_db(path):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE inventory (domain TEXT PRIMARY KEY)")
        db.execute("INSERT INTO inventory(domain) VALUES ('backup-check.example')")


def test_sqlite_backup_and_restore_round_trip(tmp_path):
    source = tmp_path / "source.sqlite3"
    make_db(source)
    backup, digest = backup_database(source, tmp_path / "backups")
    assert len(digest) == 64
    target = tmp_path / "restored.sqlite3"
    restore_database(backup, target)
    with sqlite3.connect(target) as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert db.execute("SELECT domain FROM inventory").fetchone()[0] == "backup-check.example"


def test_restore_refuses_overwrite_without_explicit_flag(tmp_path):
    source = tmp_path / "source.sqlite3"
    target = tmp_path / "target.sqlite3"
    make_db(source)
    make_db(target)
    backup, _ = backup_database(source, tmp_path / "backups")
    with pytest.raises(FileExistsError):
        restore_database(backup, target)
