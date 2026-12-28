from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from apps.api.db import Base

class Fight(Base):
    __tablename__ = "fights"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fighter_a_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), index=True)
    fighter_b_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), index=True)
    winner_id: Mapped[int | None] = mapped_column(ForeignKey("fighters.id"), nullable=True)
    method: Mapped[str] = mapped_column(String(24))
    rounds: Mapped[int] = mapped_column(Integer, default=3)
    seed: Mapped[int] = mapped_column(Integer)
    summary_log: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))