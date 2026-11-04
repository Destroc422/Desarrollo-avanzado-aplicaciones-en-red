"""Requests-based API integration tests over an ephemeral loopback HTTP server."""

from app.models import OrderModel


def test_cp05_create_order_uses_catalog_prices(order_http):
    response = order_http.client.post(
        f"{order_http.base_url}/api/v1/orders",
        headers=order_http.headers,
        json={
            "items": [{"cocktail_id": order_http.product_id, "quantity": 2}],
            "addon_ids": [order_http.addon_id],
            "delivery_address": "Calle de prueba 123",
            "total_cop": 1,  # Untrusted extra client fields cannot set the total.
        },
        timeout=5,
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["id"] > 0
    assert created["total_cop"] == 55000  # 2 * 25000 + 5000 from the database.
    assert created["items"][0]["unit_price_cop"] == 25000
    assert created["items"][0]["line_total_cop"] == 50000
    assert created["addons"][0]["price_cop"] == 5000
    assert created["status"] == "received"
    assert created["payment_status"] == "cash_on_delivery"
    with order_http.sessions() as db:
        stored = db.query(OrderModel).one()
        assert stored.id == created["id"]
        assert stored.total_cop == 55000


def test_cp06_order_requires_session_and_does_not_write(order_http):
    response = order_http.client.post(
        f"{order_http.base_url}/api/v1/orders",
        json={
            "items": [{"cocktail_id": order_http.product_id, "quantity": 1}],
            "delivery_address": "Calle de prueba 123",
        },
        timeout=5,
    )
    assert response.status_code == 401, response.text
    assert "sesión" in response.json()["detail"].lower()
    with order_http.sessions() as db:
        assert db.query(OrderModel).count() == 0
