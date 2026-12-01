import unittest

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.pool import StaticPool

from app.database.migrations import upgrade_database


class AlembicMigrationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", poolclass=StaticPool)

    def tearDown(self):
        self.engine.dispose()

    def test_migrates_a_fresh_database_and_records_revision(self):
        upgrade_database(self.engine)

        inspector = inspect(self.engine)
        self.assertIn("users", inspector.get_table_names())
        self.assertIn("cocktails", inspector.get_table_names())
        self.assertIn("orders", inspector.get_table_names())
        cocktail_columns = {column["name"] for column in inspector.get_columns("cocktails")}
        self.assertIn("image_alt", cocktail_columns)
        with self.engine.connect() as connection:
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
        self.assertEqual(revision, "20261110_0002")

    def test_migrates_legacy_sqlite_without_losing_accounts(self):
        with self.engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TABLE users (id INTEGER PRIMARY KEY, username VARCHAR NOT NULL, "
                "hashed_password VARCHAR NOT NULL, role VARCHAR DEFAULT 'admin')"
            )
            connection.exec_driver_sql(
                "CREATE TABLE cocktails (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL, "
                "description TEXT, ingredients TEXT, image VARCHAR)"
            )
            connection.exec_driver_sql(
                "INSERT INTO users (username, hashed_password, role) VALUES ('old_admin', 'hash', 'admin')"
            )
            connection.exec_driver_sql(
                "INSERT INTO cocktails (name, description, ingredients, image) "
                "VALUES ('Old product', 'Legacy record', 'Rum', '')"
            )

        upgrade_database(self.engine)

        inspector = inspect(self.engine)
        user_columns = {column["name"] for column in inspector.get_columns("users")}
        cocktail_columns = {column["name"] for column in inspector.get_columns("cocktails")}
        self.assertIn("email", user_columns)
        self.assertIn("price_cop", cocktail_columns)
        with self.engine.connect() as connection:
            role = connection.execute(text("SELECT role FROM users WHERE username = 'old_admin'")).scalar_one()
            name, image_alt = connection.execute(text("SELECT name, image_alt FROM cocktails WHERE id = 1")).one()
        self.assertEqual(role, "customer")
        self.assertEqual(name, "Old product")
        self.assertEqual(image_alt, "")


if __name__ == "__main__":
    unittest.main()
