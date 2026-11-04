import hashlib
import hmac
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..auth import get_current_user, require_staff
from ..core.config import (
    FRONTEND_URL,
    WOMPI_ENVIRONMENT,
    WOMPI_EVENTS_SECRET,
    WOMPI_INTEGRITY_SECRET,
    WOMPI_PUBLIC_KEY,
)
from ..database.session import get_db
from ..models.order import OrderModel
from ..models.user import UserModel
from ..schemas.order import OrderCreate, OrderRead, OrderStatusUpdate
from ..repositories import orders as order_repository
from ..services.orders import (
    OrderServiceError,
    create_order as create_order_use_case,
    get_order_for_user,
    serialize_order,
    update_status as update_order_status_use_case,
)


router = APIRouter(prefix="/orders", tags=["orders"])
_CHECKOUT_BASE = "https://checkout.wompi.co/p/"


def _raise_http_error(error: OrderServiceError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.detail)


@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    try:
        return create_order_use_case(db, user, payload)
    except OrderServiceError as error:
        raise _raise_http_error(error) from error


@router.get("/mine", response_model=list[OrderRead])
def list_my_orders(db: Session = Depends(get_db), user: UserModel = Depends(get_current_user)):
    return [serialize_order(row) for row in order_repository.list_orders_for_user(db, user.id)]


@router.get("/admin", response_model=list[OrderRead])
def list_all_orders(
    db: Session = Depends(get_db),
    staff: UserModel = Depends(require_staff),
):
    rows = order_repository.list_recent_orders(db)
    users = order_repository.get_users_by_ids(db, {row.user_id for row in rows})
    return [serialize_order(row, users.get(row.user_id)) for row in rows]


@router.get("/{order_id}/payment-config")
def payment_config(
    order_id: int,
    db: Session = Depends(get_db),
    user: UserModel = Depends(get_current_user),
):
    try:
        row = get_order_for_user(db, order_id, user)
    except OrderServiceError as error:
        raise _raise_http_error(error) from error
    if row.payment_method != "wompi":
        raise HTTPException(status_code=409, detail="Este pedido no usa pago en línea.")
    if row.payment_status == "paid":
        raise HTTPException(status_code=409, detail="El pedido ya aparece pagado.")
    if not WOMPI_PUBLIC_KEY or not WOMPI_INTEGRITY_SECRET:
        raise HTTPException(status_code=503, detail="El pago en línea aún no está configurado.")
    amount_in_cents = row.total_cop * 100
    signature_source = f"{row.payment_reference}{amount_in_cents}COP{WOMPI_INTEGRITY_SECRET}"
    integrity = hashlib.sha256(signature_source.encode("utf-8")).hexdigest()
    params = {
        "public-key": WOMPI_PUBLIC_KEY,
        "currency": "COP",
        "amount-in-cents": amount_in_cents,
        "reference": row.payment_reference,
        "signature:integrity": integrity,
        "redirect-url": f"{FRONTEND_URL}/?pedido={row.id}",
    }
    return {
        "public_key": WOMPI_PUBLIC_KEY,
        "currency": "COP",
        "amount_in_cents": amount_in_cents,
        "reference": row.payment_reference,
        "integrity_signature": integrity,
        "checkout_url": _CHECKOUT_BASE + "?" + urlencode(params),
        "environment": WOMPI_ENVIRONMENT,
        "payment_status": row.payment_status,
    }


def _nested_value(root: dict, dotted_path: str):
    current = root
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


@router.post("/wompi-webhook", status_code=status.HTTP_200_OK)
async def wompi_webhook(request: Request, db: Session = Depends(get_db)):
    if not WOMPI_EVENTS_SECRET:
        raise HTTPException(status_code=503, detail="El receptor de eventos de pago no está configurado.")
    try:
        event = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="El evento recibido no es válido.")
    if event.get("event") != "transaction.updated":
        return {"received": True}

    data = event.get("data") or {}
    transaction = data.get("transaction") or {}
    signature = event.get("signature") or {}
    properties = signature.get("properties")
    timestamp = event.get("timestamp")
    checksum = signature.get("checksum") or request.headers.get("X-Event-Checksum")
    if not isinstance(properties, list) or not timestamp or not checksum:
        raise HTTPException(status_code=400, detail="El evento no incluye una firma completa.")
    signed_values = []
    for prop in properties:
        if not isinstance(prop, str):
            raise HTTPException(status_code=400, detail="La firma del evento no es válida.")
        value = _nested_value(data, prop)
        if value is None:
            raise HTTPException(status_code=400, detail="La firma del evento no es válida.")
        signed_values.append(str(value))
    source = "".join(signed_values) + str(timestamp) + WOMPI_EVENTS_SECRET
    expected = hashlib.sha256(source.encode("utf-8")).hexdigest()
    if not hmac.compare_digest(expected.lower(), str(checksum).lower()):
        raise HTTPException(status_code=401, detail="La firma del evento de pago no es válida.")

    reference = transaction.get("reference")
    row = order_repository.get_order_by_payment_reference(db, reference)
    if not row:
        return {"received": True}
    if row.payment_transaction_id and row.payment_transaction_id != str(transaction.get("id", "")):
        raise HTTPException(status_code=409, detail="El pedido ya tiene una transacción asociada.")
    transaction_amount = transaction.get("amount_in_cents")
    transaction_currency = transaction.get("currency")
    if transaction_amount != row.total_cop * 100 or transaction_currency != "COP":
        raise HTTPException(status_code=409, detail="El valor de la transacción no coincide con el pedido.")
    row.payment_transaction_id = str(transaction.get("id") or "") or None
    transaction_status = str(transaction.get("status", "")).upper()
    if transaction_status == "APPROVED":
        row.payment_status = "paid"
        if row.status == "received":
            row.status = "confirmed"
    elif transaction_status in {"DECLINED", "ERROR", "VOIDED"}:
        row.payment_status = "failed"
    db.commit()
    return {"received": True}


@router.patch("/{order_id}/status", response_model=OrderRead)
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdate,
    db: Session = Depends(get_db),
    staff: UserModel = Depends(require_staff),
):
    try:
        return update_order_status_use_case(db, order_id, payload.status)
    except OrderServiceError as error:
        raise _raise_http_error(error) from error
