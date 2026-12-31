from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from apps.api.db import Base

class Challenge(Base):
    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    challenger_fighter_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), nullable=False, index=True)
    challenged_fighter_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), nullable=False, index=True)
    seed: Mapped[int] = mapped_column(Integer, nullable=False, default=42)
    rounds: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    entry_fee: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    fight_id: Mapped[int | None] = mapped_column(ForeignKey("fights.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )