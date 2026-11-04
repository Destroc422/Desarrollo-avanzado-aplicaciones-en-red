"""Pure unit tests of the order request contract; no database or network."""

import pytest
from pydantic import ValidationError

from app.schemas.order import OrderCreate


@pytest.mark.parametrize(
    ("quantity", "accepted"),
    [(0, False), (1, True), (30, True), (31, False)],
    ids=["below-minimum", "minimum", "maximum", "above-maximum"],
)
def test_cp01_quantity_boundaries(order_payload, quantity, accepted):
    order_payload["items"][0]["quantity"] = quantity
    if accepted:
        assert OrderCreate.model_validate(order_payload).items[0].quantity == quantity
    else:
        with pytest.raises(ValidationError) as error:
            OrderCreate.model_validate(order_payload)
        assert error.value.errors()[0]["loc"] == ("items", 0, "quantity")


def test_cp02_empty_cart_is_rejected(order_payload):
    order_payload["items"] = []
    with pytest.raises(ValidationError) as error:
        OrderCreate.model_validate(order_payload)
    assert error.value.errors()[0]["loc"] == ("items",)
    assert error.value.errors()[0]["type"] == "too_short"


@pytest.mark.parametrize(
    ("length", "accepted"),
    [(4, False), (5, True), (250, True), (251, False)],
    ids=["below-minimum", "minimum", "maximum", "above-maximum"],
)
def test_cp03_address_boundaries(order_payload, length, accepted):
    order_payload["delivery_address"] = "A" * length
    if accepted:
        assert len(OrderCreate.model_validate(order_payload).delivery_address) == length
    else:
        with pytest.raises(ValidationError) as error:
            OrderCreate.model_validate(order_payload)
        assert error.value.errors()[0]["loc"] == ("delivery_address",)


def test_cp04_duplicate_addons_are_rejected(order_payload):
    order_payload["addon_ids"] = [1, 1]
    with pytest.raises(ValidationError) as error:
        OrderCreate.model_validate(order_payload)
    assert error.value.errors()[0]["loc"] == ("addon_ids",)
    assert "No repitas un servicio adicional" in error.value.errors()[0]["msg"]
