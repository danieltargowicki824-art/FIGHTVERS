from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

TxType = Literal["CREDIT", "DEBIT", "PURSE", "ENTRY_FEE"]


class WalletResponse(BaseModel):
    id: int
    account_id: int
    balance: int
    currency: str
    updated_at: datetime


class WalletAdjustRequest(BaseModel):
    account_id: int = Field(..., gt=0)
    tx_type: TxType
    amount: int = Field(..., gt=0)
    reference: str | None = Field(default=None, max_length=128)
    idempotency_key: str | None = Field(default=None, max_length=128)


class WalletTransactionResponse(BaseModel):
    id: int
    wallet_id: int
    tx_type: str
    amount: int
    balance_after: int
    reference: str | None = None
    created_at: datetime