"""Independent data and lifecycle for the Unit 3 automation exercises.

Run through ``python scripts/run_unit3.py`` from the project root so imports of
app.main (including the pre-existing tests) use a temporary application database.
The HTTP fixture also overrides get_db with a fresh database for every test.
"""

from dataclasses import dataclass
from socket import AF_INET, SOCK_STREAM, socket
from threading import Event, Thread

import pytest
import requests
import uvicorn
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def order_payload():
    """Pytest constructs a new dictionary for each test and parameter value."""
    return {
        "items": [{"cocktail_id": 1, "quantity": 1}],
        "addon_ids": [],
        "delivery_address": "Calle de prueba 123",
        "payment_method": "cash_on_delivery",
    }


@dataclass
class OrderHttpContext:
    base_url: str
    client: requests.Session
    headers: dict[str, str]
    staff_headers: dict[str, str]
    product_id: int
    addon_id: int
    sessions: sessionmaker


@pytest.fixture
def order_http(tmp_path):
    """Run the actual ASGI app over HTTP without external data or fixed sleeps."""
    from app.auth import create_access_token
    from app.database.session import Base, get_db
    from app.main import app
    from app.models import CocktailModel, ServiceAddonModel, UserModel

    engine = create_engine(
        f"sqlite:///{(tmp_path / 'orders.sqlite3').as_posix()}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    with sessions() as db:
        customer = UserModel(
            username="unit3_customer",
            email="unit3@example.test",
            hashed_password="not-used-by-token-authentication",
            role="customer",
            is_active=True,
        )
        staff = UserModel(
            username="unit3_staff",
            hashed_password="not-used-by-token-authentication",
            role="admin",
            is_active=True,
        )
        product = CocktailModel(name="Mojito de prueba", price_cop=25000, is_available=True)
        addon = ServiceAddonModel(name="Entrega de prueba", price_cop=5000, is_active=True)
        db.add_all([customer, staff, product, addon])
        db.commit()
        customer_id, staff_id, product_id, addon_id = customer.id, staff.id, product.id, addon.id

    def independent_db():
        with sessions() as db:
            yield db

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = independent_db
    ready = Event()

    class SignalledServer(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets=sockets)
            if self.started:
                ready.set()

    server = SignalledServer(uvicorn.Config(app, log_level="error", access_log=False))
    listener = socket(AF_INET, SOCK_STREAM)
    listener.bind(("127.0.0.1", 0))
    port = listener.getsockname()[1]
    worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
    client = requests.Session()
    client.trust_env = False  # A configured HTTP proxy must not intercept localhost.
    try:
        worker.start()
        if not ready.wait(timeout=10):
            pytest.fail("The local API did not report successful startup within 10 seconds")
        yield OrderHttpContext(
            base_url=f"http://127.0.0.1:{port}",
            client=client,
            headers={"Authorization": f"Bearer {create_access_token(customer_id)}"},
            staff_headers={"Authorization": f"Bearer {create_access_token(staff_id)}"},
            product_id=product_id,
            addon_id=addon_id,
            sessions=sessions,
        )
    finally:
        client.close()
        server.should_exit = True
        if worker.ident is not None:
            worker.join(timeout=10)
        listener.close()
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override
        engine.dispose()
        assert not worker.is_alive(), "The local API worker did not stop cleanly"
