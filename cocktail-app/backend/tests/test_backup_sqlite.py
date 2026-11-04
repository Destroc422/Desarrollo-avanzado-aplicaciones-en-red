import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from scripts import backup_sqlite


class SqliteBackupTests(unittest.TestCase):
    def test_backup_and_restore_preserve_database_and_uploads(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            database_path = root / "cocktails.db"
            uploads_path = root / "uploads"
            uploads_path.mkdir()
            (uploads_path / "drink.jpg").write_bytes(b"test-image")
            with closing(sqlite3.connect(database_path)) as database:
                database.execute("CREATE TABLE sample (value TEXT NOT NULL)")
                database.execute("INSERT INTO sample(value) VALUES ('persisted')")
                database.commit()

            with (
                patch.object(backup_sqlite, "DATABASE_URL", "sqlite:///./cocktails.db"),
                patch.object(backup_sqlite, "BACKEND_DIR", root),
                patch.object(backup_sqlite, "UPLOAD_DIR", uploads_path),
            ):
                archive = backup_sqlite.create_backup(root / "backups", retention_days=30)
                restore_to = root / "restored"
                backup_sqlite.restore_backup(archive, restore_to)

            with closing(sqlite3.connect(restore_to / "cocktails.db")) as restored:
                value = restored.execute("SELECT value FROM sample").fetchone()[0]
            self.assertEqual(value, "persisted")
            self.assertEqual((restore_to / "uploads" / "drink.jpg").read_bytes(), b"test-image")


if __name__ == "__main__":
    unittest.main()
