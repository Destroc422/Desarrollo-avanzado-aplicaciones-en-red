from sqlalchemy.orm import Session

from ..models.cocktail import CocktailModel
from ..models.order import OrderModel
from ..models.service_addon import ServiceAddonModel
from ..models.user import UserModel


def get_available_cocktails(db: Session, cocktail_ids: set[int]) -> dict[int, CocktailModel]:
    if not cocktail_ids:
        return {}
    rows = (
        db.query(CocktailModel)
        .filter(CocktailModel.id.in_(cocktail_ids), CocktailModel.is_available.is_(True))
        .all()
    )
    return {row.id: row for row in rows}


def get_active_addons(db: Session, addon_ids: list[int]) -> list[ServiceAddonModel]:
    if not addon_ids:
        return []
    return (
        db.query(ServiceAddonModel)
        .filter(ServiceAddonModel.id.in_(addon_ids), ServiceAddonModel.is_active.is_(True))
        .all()
    )


def save_order(db: Session, order: OrderModel) -> OrderModel:
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def get_order(db: Session, order_id: int) -> OrderModel | None:
    return db.query(OrderModel).filter(OrderModel.id == order_id).first()


def get_order_by_payment_reference(db: Session, reference: str | None) -> OrderModel | None:
    if not reference:
        return None
    return db.query(OrderModel).filter(OrderModel.payment_reference == reference).first()


def list_orders_for_user(db: Session, user_id: int) -> list[OrderModel]:
    return (
        db.query(OrderModel)
        .filter(OrderModel.user_id == user_id)
        .order_by(OrderModel.created_at.desc())
        .all()
    )


def list_recent_orders(db: Session, limit: int = 500) -> list[OrderModel]:
    return db.query(OrderModel).order_by(OrderModel.created_at.desc()).limit(limit).all()


def get_users_by_ids(db: Session, user_ids: set[int]) -> dict[int, UserModel]:
    if not user_ids:
        return {}
    rows = db.query(UserModel).filter(UserModel.id.in_(user_ids)).all()
    return {row.id: row for row in rows}
