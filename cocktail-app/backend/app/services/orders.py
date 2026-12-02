import json
import secrets
from datetime import datetime, timezone

from fastapi import status
from sqlalchemy.orm import Session

from ..models.order import OrderModel
from ..models.user import UserModel
from ..repositories import orders as order_repository
from ..schemas.order import OrderCreate, OrderRead


class OrderServiceError(Exception):
    def __init__(self, status_code: int, detail: str):
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def _decode_snapshot(value: str) -> list[dict]:
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    if isinstance(parsed, list):
        return parsed
    return []


def _scheduled_time_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        # SQLite returns UTC schedule values without timezone metadata.
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def serialize_order(row: OrderModel, customer: UserModel | None = None) -> OrderRead:
    return OrderRead(
        id=row.id,
        items=_decode_snapshot(row.items_json),
        addons=_decode_snapshot(row.addons_json),
        total_cop=row.total_cop,
        payment_method=row.payment_method,
        payment_status=row.payment_status,
        status=row.status,
        delivery_address=row.delivery_address,
        delivery_scheduled_at=_scheduled_time_utc(row.delivery_scheduled_at),
        delivery_notes=row.delivery_notes,
        additional_service=row.additional_service,
        created_at=row.created_at,
        customer_username=customer.username if customer else None,
        customer_name=customer.full_name if customer else None,
        customer_email=customer.email if customer else None,
        customer_phone=customer.phone if customer else None,
    )


def create_order(db: Session, user: UserModel, payload: OrderCreate) -> OrderRead:
    quantities: dict[int, int] = {}
    for line in payload.items:
        quantities[line.cocktail_id] = quantities.get(line.cocktail_id, 0) + line.quantity
    if any(quantity > 30 for quantity in quantities.values()):
        raise OrderServiceError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "No puedes pedir más de 30 unidades del mismo producto.",
        )

    products = order_repository.get_available_cocktails(db, set(quantities))
    if len(products) != len(quantities):
        raise OrderServiceError(
            status.HTTP_409_CONFLICT,
            "Uno o más productos ya no están disponibles.",
        )

    addons = order_repository.get_active_addons(db, payload.addon_ids)
    if len(addons) != len(payload.addon_ids):
        raise OrderServiceError(
            status.HTTP_409_CONFLICT,
            "Uno o más servicios adicionales ya no están disponibles.",
        )

    scheduled = _scheduled_time_utc(payload.delivery_scheduled_at)
    if scheduled is not None and scheduled <= datetime.now(timezone.utc):
        raise OrderServiceError(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "La hora programada debe ser futura.",
        )

    item_snapshot = []
    total_cop = 0
    for product_id, quantity in quantities.items():
        product = products[product_id]
        line_total = product.price_cop * quantity
        total_cop += line_total
        item_snapshot.append({
            "cocktail_id": product.id,
            "name": product.name,
            "quantity": quantity,
            "unit_price_cop": product.price_cop,
            "line_total_cop": line_total,
        })

    addon_snapshot = []
    for addon in addons:
        total_cop += addon.price_cop
        addon_snapshot.append({"addon_id": addon.id, "name": addon.name, "price_cop": addon.price_cop})

    row = OrderModel(
        user_id=user.id,
        items_json=json.dumps(item_snapshot, ensure_ascii=False),
        addons_json=json.dumps(addon_snapshot, ensure_ascii=False),
        total_cop=total_cop,
        payment_method=payload.payment_method,
        payment_status="pending" if payload.payment_method == "wompi" else "cash_on_delivery",
        status="received",
        payment_reference="grillo-" + secrets.token_urlsafe(18),
        delivery_address=payload.delivery_address,
        delivery_scheduled_at=scheduled,
        delivery_notes=payload.delivery_notes.strip(),
        additional_service=payload.additional_service.strip(),
    )
    try:
        row = order_repository.save_order(db, row)
    except Exception:
        db.rollback()
        raise
    return serialize_order(row)


def get_order_for_user(db: Session, order_id: int, user: UserModel) -> OrderModel:
    row = order_repository.get_order(db, order_id)
    if not row or (user.role not in {"admin", "editor"} and row.user_id != user.id):
        raise OrderServiceError(status.HTTP_404_NOT_FOUND, "No se encontró el pedido.")
    return row


def update_status(db: Session, order_id: int, new_status: str) -> OrderRead:
    row = order_repository.get_order(db, order_id)
    if not row:
        raise OrderServiceError(status.HTTP_404_NOT_FOUND, "No se encontró el pedido.")
    if new_status == "confirmed" and row.payment_method == "wompi" and row.payment_status != "paid":
        raise OrderServiceError(
            status.HTTP_409_CONFLICT,
            "Confirma el pedido cuando Wompi haya aprobado el pago.",
        )
    row.status = new_status
    db.commit()
    db.refresh(row)
    customer = order_repository.get_users_by_ids(db, {row.user_id}).get(row.user_id)
    return serialize_order(row, customer)
