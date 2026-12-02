"""Independent path tests, with no database or network access."""

from unittest.mock import Mock

import pytest
from sqlalchemy.orm import Session

from app.models import CocktailModel, OrderModel, UserModel
from app.schemas.order import OrderCreate
from app.services import orders


@pytest.mark.parametrize(
    ("stored", "expected"),
    [('[{"quantity": 2}]', [{"quantity": 2}]), ('{"quantity": 2}', []), ("{", [])],
    ids=["valid-list", "valid-non-list", "invalid-json"],
)
def test_wb01_decodes_only_valid_json_lists(stored, expected):
    decoded = orders._decode_snapshot(stored)

    assert decoded == expected


@pytest.mark.parametrize(
    ("stored_user_id", "viewer_role", "allowed"),
    [(None, "customer", False), (2, "admin", True), (1, "customer", True), (2, "customer", False)],
    ids=["order-absent", "staff-reads-other-order", "customer-reads-own-order", "customer-denied-other-order"],
)
def test_wb02_order_visibility_depends_on_existence_role_and_owner(monkeypatch, stored_user_id, viewer_role, allowed):
    db = object()
    order_id = 24
    stored = OrderModel(id=order_id, user_id=stored_user_id) if stored_user_id is not None else None
    viewer = UserModel(id=1, role=viewer_role)
    monkeypatch.setattr(orders.order_repository, "get_order", lambda _session, _id: stored)

    if allowed:
        visible = orders.get_order_for_user(db, order_id, viewer)

        assert visible is stored
    else:
        with pytest.raises(orders.OrderServiceError) as error:
            orders.get_order_for_user(db, order_id, viewer)

        assert error.value.status_code == 404


def test_ut18_order_creation_rolls_back_when_the_repository_cannot_save(monkeypatch, order_payload):
    db = Mock(spec=Session)
    customer = UserModel(id=1, role="customer")
    cocktail = CocktailModel(id=1, name="Mojito", price_cop=25000, is_available=True)
    payload = OrderCreate.model_validate(order_payload)
    write_error = RuntimeError("El repositorio no pudo guardar el pedido")
    monkeypatch.setattr(orders.order_repository, "get_available_cocktails", lambda _session, _ids: {1: cocktail})
    monkeypatch.setattr(orders.order_repository, "get_active_addons", lambda _session, _ids: [])
    save_order = Mock(side_effect=write_error)
    monkeypatch.setattr(orders.order_repository, "save_order", save_order)

    with pytest.raises(RuntimeError) as error:
        orders.create_order(db, customer, payload)

    assert error.value is write_error
    save_order.assert_called_once()
    db.rollback.assert_called_once_with()


def test_split_lines_cannot_exceed_the_quantity_limit_for_one_product(order_payload):
    db = Mock(spec=Session)
    customer = UserModel(id=1, role="customer")
    order_payload["items"] = [{"cocktail_id": 1, "quantity": quantity} for quantity in (15, 16)]
    payload = OrderCreate.model_validate(order_payload)

    with pytest.raises(orders.OrderServiceError) as error:
        orders.create_order(db, customer, payload)

    assert error.value.status_code == 422
    assert db.mock_calls == []


def test_past_delivery_does_not_start_an_order_write(monkeypatch, order_payload):
    db = Mock(spec=Session)
    customer = UserModel(id=1, role="customer")
    cocktail = CocktailModel(id=1, name="Mojito", price_cop=25000, is_available=True)
    order_payload["delivery_scheduled_at"] = "2000-01-01T12:00:00"
    payload = OrderCreate.model_validate(order_payload)
    monkeypatch.setattr(orders.order_repository, "get_available_cocktails", lambda _session, _ids: {1: cocktail})
    monkeypatch.setattr(orders.order_repository, "get_active_addons", lambda _session, _ids: [])

    with pytest.raises(orders.OrderServiceError) as error:
        orders.create_order(db, customer, payload)

    assert error.value.status_code == 422
    assert "debe ser futura" in error.value.detail
    assert db.mock_calls == []
