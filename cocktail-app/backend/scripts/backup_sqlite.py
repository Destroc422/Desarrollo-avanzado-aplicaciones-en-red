"""Create or restore a SQLite and uploads archive without replacing live data."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import sqlite3
import tempfile
from urllib.parse import unquote
import zipfile

from app.core.config import BACKEND_DIR, DATABASE_URL, UPLOAD_DIR


BACKUP_PREFIX = "elgrillo-backup-"


def _database_path() -> Path:
    prefix = "sqlite:///"
    if not DATABASE_URL.startswith(prefix):
        raise SystemExit("Este script solo respalda SQLite. Usa la herramienta de backup configurada para tu base PostgreSQL.")
    database = unquote(DATABASE_URL[len(prefix):])
    path = Path(database)
    return path.resolve() if path.is_absolute() else (BACKEND_DIR / path).resolve()


def create_backup(output_dir: Path, retention_days: int) -> Path:
    database = _database_path()
    if not database.is_file():
        raise SystemExit(f"No se encontró la base de datos configurada: {database}")
    output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive_path = output_dir / f"{BACKUP_PREFIX}{timestamp}.zip"

    with tempfile.TemporaryDirectory(prefix="grillo-backup-", dir=output_dir) as temporary:
        snapshot = Path(temporary) / "cocktails.db"
        source = sqlite3.connect(str(database))
        destination = sqlite3.connect(str(snapshot))
        try:
            source.backup(destination)
            check = destination.execute("PRAGMA integrity_check").fetchone()[0]
            if check != "ok":
                raise RuntimeError(f"La verificación de la copia de SQLite falló: {check}")
            destination.commit()
        finally:
            source.close()
            destination.close()

        temporary_archive = Path(temporary) / archive_path.name
        with zipfile.ZipFile(temporary_archive, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(snapshot, "cocktails.db")
            if UPLOAD_DIR.exists():
                for item in UPLOAD_DIR.rglob("*"):
                    if item.is_file() and not item.is_symlink():
                        archive.write(item, Path("uploads") / item.relative_to(UPLOAD_DIR))
        shutil.move(str(temporary_archive), archive_path)

    cutoff = datetime.now(timezone.utc) - timedelta(days=max(retention_days, 1))
    for old_archive in output_dir.glob(f"{BACKUP_PREFIX}*.zip"):
        if old_archive == archive_path:
            continue
        modified = datetime.fromtimestamp(old_archive.stat().st_mtime, timezone.utc)
        if modified < cutoff:
            old_archive.unlink()
    return archive_path


def restore_backup(archive_path: Path, destination: Path) -> Path:
    if destination.exists() and any(destination.iterdir()):
        raise SystemExit("La carpeta de restauración debe estar vacía para conservar sus archivos.")
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        names = archive.namelist()
        if "cocktails.db" not in names:
            raise SystemExit("El archivo no contiene la base de datos esperada.")
        for name in names:
            target = (destination / name).resolve()
            if not target.is_relative_to(destination.resolve()):
                raise SystemExit("El archivo contiene una ruta de extracción no válida.")
        archive.extractall(destination)
    restored_database = destination / "cocktails.db"
    with closing(sqlite3.connect(str(restored_database))) as database:
        check = database.execute("PRAGMA integrity_check").fetchone()[0]
    if check != "ok":
        raise SystemExit(f"La base restaurada no pasó integridad: {check}")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=BACKEND_DIR / "backups")
    parser.add_argument("--retention-days", type=int, default=30)
    parser.add_argument("--restore", type=Path, help="Extrae una copia existente a una carpeta nueva/vacía.")
    parser.add_argument("--restore-to", type=Path, help="Carpeta destino para --restore.")
    arguments = parser.parse_args()

    if arguments.restore:
        if not arguments.restore_to:
            parser.error("--restore requiere --restore-to")
        restored = restore_backup(arguments.restore, arguments.restore_to)
        print(f"Copia restaurada y verificada en: {restored}")
        return
    if arguments.retention_days < 1:
        parser.error("--retention-days debe ser al menos 1")
    print(f"Copia creada: {create_backup(arguments.output_dir, arguments.retention_days)}")


if __name__ == "__main__":
    main()
