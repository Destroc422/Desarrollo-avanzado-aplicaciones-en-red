"""Exercise the payment lifecycle with a local provider fixture and real order storage."""

from hashlib import sha256
from urllib.parse import parse_qs, urlsplit

import pytest

from app.routes import orders as order_routes


@pytest.mark.parametrize(
    ("provider_status", "payment_status", "order_status"),
    [("APPROVED", "paid", "confirmed"), ("DECLINED", "failed", "received"), ("PENDING", "pending", "received")],
    ids=["approved", "declined", "pending"],
)
def test_checkout_and_provider_status_update_order_history(
    monkeypatch, order_http, order_payload, provider_status, payment_status, order_status
):
    provider_fixture_value = "offline-event-fixture"
    monkeypatch.setattr(order_routes, "WOMPI_PUBLIC_KEY", "offline-public-fixture")
    monkeypatch.setattr(order_routes, "WOMPI_INTEGRITY_SECRET", "offline-integrity-fixture")
    monkeypatch.setattr(order_routes, "WOMPI_EVENTS_SECRET", provider_fixture_value)
    order_payload["items"][0]["cocktail_id"] = order_http.product_id
    order_payload["payment_method"] = "wompi"
    orders_url = f"{order_http.base_url}/api/v1/orders"
    client = order_http.client

    created = client.post(orders_url, headers=order_http.headers, json=order_payload, timeout=5)
    assert created.status_code == 201, created.text
    order_id = created.json()["id"]
    config_url = f"{orders_url}/{order_id}/payment-config"
    checkout = client.get(config_url, headers=order_http.headers, timeout=5)
    assert checkout.status_code == 200, checkout.text
    config = checkout.json()
    transaction = {
        "id": "fixture-transaction-1",
        "reference": config["reference"],
        "status": provider_status,
        "amount_in_cents": config["amount_in_cents"],
        "currency": "COP",
    }
    signed_fields = ("id", "status", "amount_in_cents", "currency", "reference")
    timestamp = 1800000000
    signed_text = "".join(str(transaction[field]) for field in signed_fields)
    event = {
        "event": "transaction.updated",
        "data": {"transaction": transaction},
        "timestamp": timestamp,
        "signature": {
            "properties": [f"transaction.{field}" for field in signed_fields],
            "checksum": sha256(f"{signed_text}{timestamp}{provider_fixture_value}".encode()).hexdigest(),
        },
    }

    applied = client.post(f"{orders_url}/wompi-webhook", json=event, timeout=5)
    retry = client.post(f"{orders_url}/wompi-webhook", json=event, timeout=5)
    history = client.get(f"{orders_url}/mine", headers=order_http.headers, timeout=5)

    assert config["amount_in_cents"] == 2500000
    assert parse_qs(urlsplit(config["checkout_url"]).query)["reference"] == [transaction["reference"]]
    assert applied.status_code == retry.status_code == 200
    assert history.status_code == 200, history.text
    stored = history.json()[0]
    assert (stored["id"], stored["payment_status"], stored["status"]) == (order_id, payment_status, order_status)
    if payment_status == "paid":
        assert client.get(config_url, headers=order_http.headers, timeout=5).status_code == 409
