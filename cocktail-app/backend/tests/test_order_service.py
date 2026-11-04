import unittest

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.session import Base
from app.models import CocktailModel, ServiceAddonModel, UserModel
from app.schemas.order import OrderCreate
from app.services.orders import (
    OrderServiceError,
    create_order,
    get_order_for_user,
)


class CreateOrderServiceTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        self.Session = sessionmaker(bind=self.engine, autoflush=False, autocommit=False)
        self.db = self.Session()
        self.customer = UserModel(
            username="cliente_test",
            email="cliente@example.test",
            full_name="Cliente de prueba",
            phone="3000000000",
            national_id="12345678",
            address="Calle de prueba 123",
            city="Bogotá",
            hashed_password="hash-no-utilizado",
            role="customer",
            is_active=True,
        )
        self.product = CocktailModel(
            name="Mojito de prueba",
            description="Cóctel usado en las pruebas.",
            category="Cócteles",
            price_cop=25000,
            estimated_cost_cop=8000,
            ingredients="[]",
            instructions="Mezclar.",
            image="",
            is_available=True,
        )
        self.addon = ServiceAddonModel(
            name="Entrega prioritaria",
            description="Servicio de prueba.",
            price_cop=5000,
            is_active=True,
        )
        self.db.add_all([self.customer, self.product, self.addon])
        self.db.commit()
        self.db.refresh(self.customer)
        self.db.refresh(self.product)
        self.db.refresh(self.addon)

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_creates_order_using_database_prices(self):
        payload = OrderCreate.model_validate({
            "items": [{"cocktail_id": self.product.id, "quantity": 2}],
            "addon_ids": [self.addon.id],
            "delivery_address": "Calle de prueba 123",
        })

        result = create_order(self.db, self.customer, payload)

        self.assertEqual(result.total_cop, 55000)
        self.assertEqual(result.status, "received")
        self.assertEqual(result.payment_status, "cash_on_delivery")
        self.assertEqual(result.items[0]["unit_price_cop"], 25000)
        self.assertEqual(result.items[0]["line_total_cop"], 50000)
        self.assertEqual(result.addons[0]["price_cop"], 5000)

    def test_rejects_invalid_quantity_before_database_write(self):
        with self.assertRaises(ValidationError):
            OrderCreate.model_validate({
                "items": [{"cocktail_id": self.product.id, "quantity": -5}],
                "delivery_address": "Calle de prueba 123",
            })

        self.assertEqual(self.db.query(self._order_model()).count(), 0)

    def test_rejects_product_that_does_not_exist_or_is_unavailable(self):
        payload = OrderCreate.model_validate({
            "items": [{"cocktail_id": 987654, "quantity": 1}],
            "delivery_address": "Calle de prueba 123",
        })

        with self.assertRaises(OrderServiceError) as raised:
            create_order(self.db, self.customer, payload)

        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(self.db.query(self._order_model()).count(), 0)

    def test_missing_order_is_reported_as_not_found(self):
        with self.assertRaises(OrderServiceError) as raised:
            get_order_for_user(self.db, 987654, self.customer)

        self.assertEqual(raised.exception.status_code, 404)

    def test_customer_cannot_distinguish_another_users_order(self):
        payload = OrderCreate.model_validate({
            "items": [{"cocktail_id": self.product.id, "quantity": 1}],
            "delivery_address": "Calle de prueba 123",
        })
        created = create_order(self.db, self.customer, payload)
        other_customer = UserModel(
            username="otro_test",
            hashed_password="hash-no-utilizado",
            role="customer",
            is_active=True,
        )
        self.db.add(other_customer)
        self.db.commit()

        with self.assertRaises(OrderServiceError) as raised:
            get_order_for_user(self.db, created.id, other_customer)

        self.assertEqual(raised.exception.status_code, 404)

    @staticmethod
    def _order_model():
        from app.models.order import OrderModel

        return OrderModel


if __name__ == "__main__":
    unittest.main()
