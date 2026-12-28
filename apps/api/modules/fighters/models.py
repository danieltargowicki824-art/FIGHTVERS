from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from apps.api.db import Base

WEIGHT_CLASSES = ("LW", "WW", "MW", "LHW", "HW")

class Fighter(Base):
    __tablename__ = "fighters"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), index=True)
    ring_name: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    weight_class: Mapped[str] = mapped_column(String(10), index=True)
    stance: Mapped[str] = mapped_column(String(16), default="ORTHODOX")
    wins: Mapped[int] = mapped_column(Integer, default=0)
    losses: Mapped[int] = mapped_column(Integer, default=0)
    draws: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))