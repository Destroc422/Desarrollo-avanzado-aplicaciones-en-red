"""Verify the public API contracts against an isolated SQLite database."""
from base64 import b64decode
from io import BytesIO
from pathlib import Path
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import bootstrap_admin
from app.auth import create_access_token, verify_password
from app.database import session as database
from app.main import app
from app.models import UserModel
from app.routes import cocktails, external_catalog, orders, uploads


@pytest.fixture
def sessions(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'catalog.sqlite3').as_posix()}",
        connect_args={"check_same_thread": False},
    )
    database.Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False)
    monkeypatch.setattr(database, "SessionLocal", sessions)
    try:
        yield sessions
    finally:
        engine.dispose()


@pytest.fixture
def api(sessions):
    with TestClient(app, base_url="https://testserver") as client:
        yield client


@pytest.fixture
def staff_headers(sessions):
    with sessions() as db:
        staff = UserModel(username="qa_editor", hashed_password="unused-test-fixture", role="editor")
        db.add(staff)
        db.commit()
        return {"Authorization": f"Bearer {create_access_token(staff.id)}"}


@pytest.fixture
def registration():
    return {
        "username": "quality_customer",
        "email": " User@Example.Test ",
        "full_name": " Cliente de prueba ",
        "phone": "3001234567",
        "national_id": "10001234",
        "address": "Calle de prueba 123",
        "city": "Bogotá",
        "password": "test-login-password",
    }


@pytest.fixture
def product_payload():
    return {
        "name": "Tamarindo",
        "description": "Bebida de prueba",
        "category": "De la casa",
        "price_cop": 22000,
        "ingredients": [{"name": "Pulpa", "quantity": "1.5", "unit": "oz", "unit_cost_cop": 101}],
    }


def test_health_readiness_and_business_contract(api):
    health = api.get("/health", headers={"X-Request-ID": "quality-health"})
    ready = api.get("/ready")
    business = api.get("/api/v1/business-info")

    assert health.json() == {"status": "ok"}
    assert health.headers["X-Request-ID"] == "quality-health"
    assert ready.json() == {"status": "ready", "database": "connected"}
    assert UUID(ready.headers["X-Request-ID"]).version == 4
    assert business.status_code == 200
    assert business.json()["name"]


def test_registration_sets_session_and_logout_expires_it(api, registration):
    registered = api.post("/api/v1/auth/register", json=registration)
    account = api.get("/api/v1/auth/me")
    logged_out = api.post("/api/v1/auth/logout")

    assert registered.status_code == 201
    assert "HttpOnly" in registered.headers["set-cookie"]
    assert account.status_code == 200
    assert account.json() == registered.json()
    assert account.json()["email"] == "user@example.test"
    assert account.json()["full_name"] == "Cliente de prueba"
    assert account.json()["role"] == "customer"
    assert "password" not in account.json()
    assert "hashed_password" not in account.json()
    assert logged_out.status_code == 204
    assert api.get("/api/v1/auth/me").status_code == 401


def test_login_rejects_incorrect_password_and_returns_profile_for_valid_credentials(api, registration):
    registered = api.post("/api/v1/auth/register", json=registration)
    api.cookies.clear()
    credentials = {"username": registration["username"], "password": registration["password"]}

    rejected = api.post("/api/v1/auth/token", data={**credentials, "password": "incorrect-test-password"})
    accepted = api.post("/api/v1/auth/token", data=credentials)

    assert registered.status_code == 201
    assert rejected.status_code == 401
    assert "set-cookie" not in rejected.headers
    assert accepted.status_code == 200
    assert accepted.json() == registered.json()


def test_registration_rejects_equivalent_duplicate_email(api, registration):
    first = api.post("/api/v1/auth/register", json=registration)

    second = api.post(
        "/api/v1/auth/register",
        json={**registration, "username": "quality_second", "email": "USER@example.test"},
    )

    assert first.status_code == 201
    assert second.status_code == 409


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "wrongmail"), ("email", "user@example"), ("password", "é" * 37)],
)
def test_registration_reports_invalid_field(api, registration, field, value):
    response = api.post("/api/v1/auth/register", json={**registration, field: value})

    assert response.status_code == 422
    assert response.json()["detail"][0]["location"] == ["body", field]


def test_catalog_filters_visible_recipes_and_rounds_ingredient_cost(api, staff_headers, product_payload):
    catalog = "/api/v1/cocktails"
    created = api.post(catalog, json=product_payload, headers=staff_headers)
    hidden = api.post(
        catalog,
        json={**product_payload, "name": "Tamarindo temporal", "is_available": False},
        headers=staff_headers,
    )

    other_menu = api.post(
        catalog, json={**product_payload, "name": "Tamarindo frutal", "category": "Otro menú"}, headers=staff_headers
    )
    other_recipe = api.post(catalog, json={**product_payload, "name": "Naranjada"}, headers=staff_headers)

    public = api.get(catalog, params={"search": " TAMA ", "category": " De la casa "})
    categories = api.get(f"{catalog}/categories")
    private = api.get(f"{catalog}/admin", headers=staff_headers)

    assert created.status_code == hidden.status_code == other_menu.status_code == other_recipe.status_code == 201
    assert public.json()["total"] == 1
    assert public.json()["items"] == [created.json()]
    assert public.json()["items"][0]["estimated_cost_cop"] == 152
    assert categories.json() == ["De la casa", "Otro menú"]
    assert len(private.json()) == 4
    assert api.get(f"{catalog}/{hidden.json()['id']}").status_code == 404


def test_staff_can_edit_catalog_descriptions(api, staff_headers, product_payload):
    root = "/api/v1/cocktails"
    created = api.post(root, json=product_payload, headers=staff_headers)
    product = f"{root}/{created.json()['id']}"

    changed = api.put(
        product,
        json={
            "name": " Tamarindo suave ",
            "description": " Bebida sin alcohol ",
            "category": " Sin alcohol ",
            "instructions": " Mezclar y servir ",
            "image_alt": " Vaso con tamarindo ",
        },
        headers=staff_headers,
    )

    assert changed.status_code == 200
    assert api.get(product).json() == changed.json()
    assert changed.json()["name"] == "Tamarindo suave"
    assert changed.json()["category"] == "Sin alcohol"
    assert changed.json()["description"] == "Bebida sin alcohol"
    assert changed.json()["instructions"] == "Mezclar y servir"
    assert changed.json()["image_alt"] == "Vaso con tamarindo"


def test_registered_customer_cannot_modify_the_catalog(api, registration, product_payload):
    registered = api.post("/api/v1/auth/register", json=registration)

    response = api.post("/api/v1/cocktails", json=product_payload)

    assert registered.status_code == 201
    assert response.status_code == 403


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/cocktails/999"),
        ("PUT", "/cocktails/999"),
        ("DELETE", "/cocktails/999"),
        ("PUT", "/service-addons/999"),
        ("DELETE", "/service-addons/999"),
        ("POST", "/uploads/cocktail/999"),
        ("GET", "/orders/999/payment-config"),
    ],
)
def test_missing_resources_report_not_found(api, staff_headers, method, path):
    data = {"json": {}} if method == "PUT" else {}
    if method == "POST":
        data = {"files": {"file": ("fixture.webp", b"", "image/webp")}}

    response = api.request(method, "/api/v1" + path, headers=staff_headers, **data)

    assert response.status_code == 404


def test_staff_can_update_and_deactivate_addons(api, staff_headers):
    addons = "/api/v1/service-addons"
    main = api.post(addons, json={"name": "Empaque", "price_cop": 500}, headers=staff_headers)
    existing = api.post(addons, json={"name": "Entrega", "price_cop": 800}, headers=staff_headers)
    assert main.status_code == existing.status_code == 201
    addon = f"{addons}/{main.json()['id']}"

    duplicate = api.post(addons, json={"name": "Empaque", "price_cop": 500}, headers=staff_headers)
    conflicting_update = api.put(addon, json={"name": "Entrega"}, headers=staff_headers)
    updated = api.put(addon, json={"price_cop": 700}, headers=staff_headers)
    disabled = api.delete(addon, headers=staff_headers)

    assert duplicate.status_code == conflicting_update.status_code == 409
    assert updated.status_code == 200
    assert updated.json()["price_cop"] == 700
    assert disabled.status_code == 204
    assert api.get(addons).json() == [existing.json()]
    assert {"id": main.json()["id"], "is_active": False}.items() <= api.get(
        f"{addons}/admin", headers=staff_headers
    ).json()[0].items()


@pytest.mark.parametrize(
    ("params", "query_string"),
    [
        ({"recipe_id": "123"}, "lookup.php?i=123"),
        ({"search": " Vodka martini "}, "search.php?s=Vodka+martini"),
        ({"category": " Cocktail "}, "filter.php?c=Cocktail"),
    ],
)
def test_external_search_uses_the_selected_mode(api, monkeypatch, params, query_string):
    response_data = b'{"drinks": [{"idDrink": "123"}]}'

    def provider_response(request, timeout):
        assert request.full_url == external_catalog.COCKTAIL_DB + query_string
        assert timeout == 8
        return BytesIO(response_data)

    monkeypatch.setattr(external_catalog, "urlopen", provider_response)

    response = api.get("/api/v1/external-catalog/recipes", params=params)

    assert response.json() == {"items": [{"idDrink": "123"}]}


def test_external_search_handles_provider_unavailability(api, monkeypatch):
    def unavailable(request, timeout):
        raise TimeoutError

    monkeypatch.setattr(external_catalog, "urlopen", unavailable)

    response = api.get("/api/v1/external-catalog/recipes", params={"search": "Martini"})

    assert response.status_code == 502


@pytest.mark.parametrize("params", [{}, {"recipe_id": "three"}])
def test_external_search_requires_a_valid_search_term(api, params):
    response = api.get("/api/v1/external-catalog/recipes", params=params)

    assert response.status_code == 422


def test_replacing_and_removing_a_catalog_image_keeps_storage_in_sync(
    api, staff_headers, product_payload, monkeypatch, tmp_path
):
    image_dir = tmp_path / "images"
    monkeypatch.setattr(uploads, "UPLOAD_DIR", image_dir)
    monkeypatch.setattr(cocktails, "UPLOAD_DIR", image_dir)
    sample = b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")  # One-pixel GIF.
    catalog = "/api/v1/cocktails"
    created = api.post(catalog, json=product_payload, headers=staff_headers)
    image_endpoint = f"/api/v1/uploads/cocktail/{created.json()['id']}"
    attachment = {"file": ("fixture.gif", sample, "image/gif")}

    original = api.post(image_endpoint, files=attachment, headers=staff_headers)
    replacement = api.post(image_endpoint, files=attachment, headers=staff_headers)

    assert original.status_code == replacement.status_code == 200
    assert replacement.json()["image_url"] != original.json()["image_url"]
    assert api.get(f"{catalog}/{created.json()['id']}").json()["image"] == replacement.json()["image_url"]
    assert sorted(file.name for file in image_dir.iterdir()) == [Path(replacement.json()["image_url"]).name]
    deleted = api.delete(f"{catalog}/{created.json()['id']}", headers=staff_headers)
    assert deleted.status_code == 204
    assert list(image_dir.iterdir()) == []


@pytest.mark.parametrize(
    ("file", "expected_status"),
    [
        (("fixture.txt", b"plain text", "text/plain"), 415),
        (("fixture.webp", b"", "image/webp"), 413),
        (("fixture.webp", b"plain text", "image/webp"), 415),
    ],
)
def test_catalog_upload_validates_the_attachment(api, staff_headers, product_payload, file, expected_status):
    created = api.post("/api/v1/cocktails", json=product_payload, headers=staff_headers)

    uploaded = api.post(
        f"/api/v1/uploads/cocktail/{created.json()['id']}", files={"file": file}, headers=staff_headers
    )

    assert uploaded.status_code == expected_status


def test_staff_can_confirm_and_list_a_cash_order(api, staff_headers, product_payload):
    catalog = api.post("/api/v1/cocktails", json=product_payload, headers=staff_headers)
    order = api.post(
        "/api/v1/orders",
        json={"items": [{"cocktail_id": catalog.json()["id"], "quantity": 2}], "delivery_address": "Calle 10 #6-01"},
        headers=staff_headers,
    )
    assert order.status_code == 201

    changed = api.patch(
        f"/api/v1/orders/{order.json()['id']}/status", json={"status": "confirmed"}, headers=staff_headers
    )
    listing = api.get("/api/v1/orders/admin", headers=staff_headers)
    config = api.get(f"/api/v1/orders/{order.json()['id']}/payment-config", headers=staff_headers)

    assert changed.status_code == listing.status_code == 200
    assert changed.json() == listing.json()[0]
    assert changed.json()["status"] == "confirmed"
    assert changed.json()["total_cop"] == 44000
    assert config.status_code == 409


def test_checkout_reports_when_online_payment_is_unconfigured(
    api, staff_headers, product_payload, monkeypatch
):
    monkeypatch.setattr(orders, "WOMPI_PUBLIC_KEY", "")
    catalog = api.post("/api/v1/cocktails", json=product_payload, headers=staff_headers)
    order = api.post(
        "/api/v1/orders",
        json={
            "items": [{"cocktail_id": catalog.json()["id"], "quantity": 1}],
            "delivery_address": "Calle 10 #6-01",
            "payment_method": "wompi",
        },
        headers=staff_headers,
    )
    assert order.status_code == 201
    url = f"/api/v1/orders/{order.json()['id']}"

    config = api.get(f"{url}/payment-config", headers=staff_headers)
    changed = api.patch(f"{url}/status", json={"status": "confirmed"}, headers=staff_headers)

    assert config.status_code == 503
    assert changed.status_code == 409


def test_local_bootstrap_creates_or_promotes_only_the_selected_admin(sessions, monkeypatch):
    monkeypatch.setattr(bootstrap_admin, "engine", sessions.kw["bind"])
    monkeypatch.setattr(bootstrap_admin, "SessionLocal", sessions)
    usernames = iter(["new_admin", "existing_customer"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(usernames))
    monkeypatch.setattr(bootstrap_admin, "getpass", lambda prompt: "local-test-password")
    with sessions() as db:
        db.add(
            UserModel(
                username="existing_customer",
                hashed_password="old-fixture",
                role="customer",
                is_active=False,
            )
        )
        db.add(UserModel(username="other_customer", hashed_password="unrelated-fixture"))
        db.commit()

    bootstrap_admin.main()
    bootstrap_admin.main()

    with sessions() as db:
        accounts = {user.username: user for user in db.query(UserModel).all()}
        for name in ("new_admin", "existing_customer"):
            assert accounts[name].role == "admin"
            assert accounts[name].is_active
            assert verify_password("local-test-password", accounts[name].hashed_password)
        assert accounts["other_customer"].role == "customer"


@pytest.mark.parametrize(
    ("username", "passwords"),
    [
        ("ab", ()),
        ("qa_admin", ("short", "short")),
        ("qa_admin", ("local-test-password", "different-password")),
    ],
    ids=["username-too-short", "password-too-short", "different-confirmation"],
)
def test_local_bootstrap_rejects_invalid_credentials(sessions, monkeypatch, username, passwords):
    monkeypatch.setattr(bootstrap_admin, "SessionLocal", sessions)
    monkeypatch.setattr("builtins.input", lambda prompt: username)
    responses = iter(passwords)
    monkeypatch.setattr(bootstrap_admin, "getpass", lambda prompt: next(responses))

    with pytest.raises(SystemExit):
        bootstrap_admin.main()

    with sessions() as db:
        assert db.query(UserModel).count() == 0
