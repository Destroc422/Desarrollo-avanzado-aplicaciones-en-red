"""HTTP regressions through the routes, domain, and isolated SQLite database."""

from datetime import datetime, timedelta, timezone

from app.models import OrderModel


def test_reg01_catalog_update_persists_ingredients_and_recalculates_cost(order_http):
    url = f"{order_http.base_url}/api/v1/cocktails/{order_http.product_id}"
    ingredient = {"name": "Limón", "quantity": "1.5", "unit": "unidad", "unit_cost_cop": 700}

    updated = order_http.client.put(
        url, headers=order_http.staff_headers, json={"ingredients": [ingredient]}, timeout=5
    )
    assert updated.status_code == 200, updated.text
    fetched = order_http.client.get(url, timeout=5)

    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["ingredients"] == [ingredient]
    assert fetched.json()["estimated_cost_cop"] == 1050


def test_reg02_blank_address_is_rejected_before_persistence(order_http, order_payload):
    order_payload["items"][0]["cocktail_id"] = order_http.product_id
    order_payload["delivery_address"] = "     "

    response = order_http.client.post(
        f"{order_http.base_url}/api/v1/orders",
        headers=order_http.headers,
        json=order_payload,
        timeout=5,
    )

    assert response.status_code == 422, response.text
    assert response.json()["detail"][0]["location"] == ["body", "delivery_address"]
    with order_http.sessions() as db:
        assert db.query(OrderModel).count() == 0


def test_reg03_scheduled_delivery_preserves_instant_in_order_history(order_http, order_payload):
    order_payload["items"][0]["cocktail_id"] = order_http.product_id
    bogota_offset = timezone(timedelta(hours=-5))
    scheduled = (datetime.now(bogota_offset) + timedelta(days=7)).replace(microsecond=0)
    order_payload["delivery_scheduled_at"] = scheduled.isoformat()
    orders_url = f"{order_http.base_url}/api/v1/orders"

    created = order_http.client.post(orders_url, headers=order_http.headers, json=order_payload, timeout=5)
    history = order_http.client.get(f"{orders_url}/mine", headers=order_http.headers, timeout=5)

    assert created.status_code == 201, created.text
    assert history.status_code == 200, history.text
    order = history.json()[0]
    assert order["id"] == created.json()["id"]
    assert datetime.fromisoformat(created.json()["delivery_scheduled_at"]) == scheduled
    assert datetime.fromisoformat(order["delivery_scheduled_at"]) == scheduled
