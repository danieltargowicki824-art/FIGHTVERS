from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from apps.api.db import get_db
from .schemas import WalletTransactionResponse
from .service import apply_transaction

shop_router = APIRouter(prefix="/economy/shop", tags=["economy-shop"])


class ShopItem(BaseModel):
    sku: str
    name: str
    price: int = Field(gt=0)
    category: str


class ShopPurchaseRequest(BaseModel):
    account_id: int = Field(gt=0)
    sku: str = Field(min_length=1, max_length=64)
    quantity: int = Field(default=1, ge=1, le=99)
    idempotency_key: str | None = Field(default=None, max_length=128)


class ShopPurchaseResponse(BaseModel):
    sku: str
    quantity: int
    total_cost: int
    transaction: WalletTransactionResponse


CATALOG: dict[str, ShopItem] = {
    "GLOVES_T1": ShopItem(sku="GLOVES_T1", name="Sparring Gloves T1", price=250, category="gear"),
    "TONIC_SMALL": ShopItem(sku="TONIC_SMALL", name="Recovery Tonic", price=100, category="consumable"),
    "RING_PASS": ShopItem(sku="RING_PASS", name="Title Bout Pass", price=500, category="entry"),
}


@shop_router.get("/items", response_model=list[ShopItem])
def list_shop_items() -> list[ShopItem]:
    return list(CATALOG.values())


@shop_router.post("/purchase", response_model=ShopPurchaseResponse, status_code=status.HTTP_201_CREATED)
def purchase_shop_item(
    payload: ShopPurchaseRequest,
    db: Session = Depends(get_db),
) -> ShopPurchaseResponse:
    item = CATALOG.get(payload.sku)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unknown shop item")

    total_cost = item.price * payload.quantity
    tx = apply_transaction(
        db,
        account_id=payload.account_id,
        tx_type="DEBIT",
        amount=total_cost,
        reference=f"shop:{item.sku}x{payload.quantity}",
        idempotency_key=payload.idempotency_key,
    )
    return ShopPurchaseResponse(
        sku=item.sku,
        quantity=payload.quantity,
        total_cost=total_cost,
        transaction=WalletTransactionResponse.model_validate(tx, from_attributes=True),
    )