from __future__ import annotations

import argparse
import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.engine import make_url

from app.config import settings


def sqlite_path(database_url: str) -> Path:
    url = make_url(database_url)
    if not url.drivername.startswith("sqlite") or not url.database or url.database == ":memory:":
        raise ValueError("This backup utility currently supports file-backed SQLite databases only")
    return Path(url.database).expanduser().resolve()


def backup_database(source: Path, destination_dir: Path) -> tuple[Path, str]:
    source = source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)
    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    destination = destination_dir / f"domain_sentinel_{stamp}.sqlite3"
    with sqlite3.connect(f"file:{source}?mode=ro", uri=True) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
        integrity = dst.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            destination.unlink(missing_ok=True)
            raise RuntimeError(f"SQLite integrity check failed: {integrity}")
    digest = hashlib.sha256(destination.read_bytes()).hexdigest()
    destination.chmod(0o600)
    return destination, digest


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a verified SQLite backup")
    parser.add_argument("--source", type=Path, default=sqlite_path(settings.database_url))
    parser.add_argument("--output-dir", type=Path, default=Path("backups"))
    args = parser.parse_args()
    path, digest = backup_database(args.source, args.output_dir)
    print(f"BACKUP={path}")
    print(f"SHA256={digest}")


if __name__ == "__main__":
    main()
