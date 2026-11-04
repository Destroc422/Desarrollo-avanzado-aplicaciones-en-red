import json
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.auth import create_access_token
from app.database.session import Base, engine as app_engine, get_db
from app.main import app
from app.models import CocktailModel, UserModel


class OrderApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=cls.engine)
        cls.Session = sessionmaker(bind=cls.engine, autoflush=False, autocommit=False)
        cls.client = TestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(get_db, None)
        cls.client.close()
        cls.engine.dispose()
        app_engine.dispose()

    def setUp(self):
        Base.metadata.drop_all(bind=self.engine)
        Base.metadata.create_all(bind=self.engine)
        db = self.Session()
        self.customer = UserModel(
            username="api_customer",
            email="api-customer@example.test",
            full_name="Cliente API",
            phone="3000000000",
            national_id="12345678",
            address="Calle de prueba 123",
            city="Bogotá",
            hashed_password="not-used-by-token-auth",
            role="customer",
            is_active=True,
        )
        self.product = CocktailModel(
            name="Producto API",
            description="Cóctel de integración.",
            category="Cócteles",
            price_cop=25000,
            estimated_cost_cop=8000,
            ingredients="[]",
            instructions="Mezclar.",
            image="",
            is_available=True,
        )
        db.add_all([self.customer, self.product])
        db.commit()
        db.refresh(self.customer)
        db.refresh(self.product)
        self.customer_id = self.customer.id
        self.product_id = self.product.id
        db.close()

        def override_get_db():
            session = self.Session()
            try:
                yield session
            finally:
                session.close()

        app.dependency_overrides[get_db] = override_get_db
        self.headers = {"Authorization": f"Bearer {create_access_token(self.customer_id)}"}

    def tearDown(self):
        app.dependency_overrides.pop(get_db, None)

    def test_order_request_returns_created_and_server_calculated_total(self):
        response = self.client.post(
            "/api/v1/orders",
            headers=self.headers,
            json={
                "items": [{"cocktail_id": self.product_id, "quantity": 2}],
                "delivery_address": "Calle de prueba 123",
            },
        )

        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["total_cop"], 50000)
        self.assertEqual(response.json()["items"][0]["unit_price_cop"], 25000)

    def test_invalid_request_returns_422_and_does_not_create_order(self):
        response = self.client.post(
            "/api/v1/orders",
            headers=self.headers,
            json={
                "items": [{"cocktail_id": self.product_id, "quantity": -5}],
                "delivery_address": "Calle de prueba 123",
            },
        )

        self.assertEqual(response.status_code, 422, response.text)
        db = self.Session()
        try:
            from app.models import OrderModel

            self.assertEqual(db.query(OrderModel).count(), 0)
        finally:
            db.close()

    def test_missing_product_returns_404(self):
        response = self.client.get("/api/v1/cocktails/987654")

        self.assertEqual(response.status_code, 404, response.text)

    def test_order_creation_requires_authentication(self):
        response = self.client.post(
            "/api/v1/orders",
            json={
                "items": [{"cocktail_id": self.product_id, "quantity": 1}],
                "delivery_address": "Calle de prueba 123",
            },
        )

        self.assertEqual(response.status_code, 401, response.text)

    def test_customer_cannot_use_staff_catalog_mutation(self):
        response = self.client.post(
            "/api/v1/cocktails",
            headers=self.headers,
            json={
                "name": "Nuevo producto",
                "description": "Descripción válida.",
                "category": "Cócteles",
                "price_cop": 10000,
                "ingredients": [{"name": "Limón", "quantity": 1, "unit": "unidad", "unit_cost_cop": 500}],
            },
        )

        self.assertEqual(response.status_code, 403, response.text)

    def test_request_logs_include_correlation_and_anonymous_actor_id(self):
        with self.assertLogs("app.http", level="INFO") as captured:
            response = self.client.get(
                "/api/v1/auth/me",
                headers={**self.headers, "X-Request-ID": "test-request-123"},
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.headers["X-Request-ID"], "test-request-123")
        entry = json.loads(captured.records[-1].getMessage())
        self.assertEqual(entry["request_id"], "test-request-123")
        self.assertEqual(entry["method"], "GET")
        self.assertEqual(entry["path"], "/api/v1/auth/me")
        self.assertEqual(entry["status"], 200)
        self.assertGreaterEqual(entry["duration_ms"], 0)
        self.assertNotEqual(entry["actor_id"], str(self.customer_id))
        self.assertEqual(len(entry["actor_id"]), 16)


if __name__ == "__main__":
    unittest.main()
