from __future__ import annotations

import argparse
import sqlite3
import tempfile
from pathlib import Path


def restore_database(backup: Path, destination: Path, overwrite: bool = False) -> Path:
    backup = backup.expanduser().resolve()
    destination = destination.expanduser().resolve()
    if not backup.is_file():
        raise FileNotFoundError(backup)
    if backup == destination:
        raise ValueError("Backup and destination must be different files")
    if destination.exists() and not overwrite:
        raise FileExistsError(f"Destination exists; pass --force to replace it: {destination}")
    with sqlite3.connect(f"file:{backup}?mode=ro", uri=True) as src:
        integrity = src.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise RuntimeError(f"Backup integrity check failed: {integrity}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_name = tempfile.mkstemp(prefix=".sentinel-restore-", suffix=".sqlite3", dir=destination.parent)
        import os
        os.close(fd)
        temp_path = Path(temp_name)
        try:
            with sqlite3.connect(temp_path) as dst:
                src.backup(dst)
                restored_integrity = dst.execute("PRAGMA integrity_check").fetchone()[0]
                if restored_integrity != "ok":
                    raise RuntimeError(f"Restored database integrity check failed: {restored_integrity}")
            temp_path.chmod(0o600)
            temp_path.replace(destination)
        finally:
            temp_path.unlink(missing_ok=True)
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description="Restore a verified SQLite backup")
    parser.add_argument("backup", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--force", action="store_true", help="Replace an existing destination database")
    args = parser.parse_args()
    restored = restore_database(args.backup, args.destination, overwrite=args.force)
    print(f"RESTORED={restored}")
    print("INTEGRITY=ok")


if __name__ == "__main__":
    main()
