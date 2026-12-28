from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from apps.api.db import Base

BODY_PARTS = ("HEAD", "TORSO", "ARM_L", "ARM_R", "LEG_L", "LEG_R")

TRAINING_PROFILES: dict[str, dict] = {
    "TECHNICAL":    {"duration_s": 60,  "stamina": 15.0, "fatigue": 6.0,   "exp": 25, "skill": "technical_skill",  "skill_gain": 1.0, "injury_risk": 0.03},
    "STRENGTH":     {"duration_s": 75,  "stamina": 22.0, "fatigue": 10.0,  "exp": 30, "skill": "strength_skill",   "skill_gain": 1.0, "injury_risk": 0.06},
    "CONDITIONING": {"duration_s": 75,  "stamina": 20.0, "fatigue": 9.0,   "exp": 30, "skill": "conditioning",     "skill_gain": 1.2, "injury_risk": 0.04},
    "SPEED":        {"duration_s": 60,  "stamina": 16.0, "fatigue": 7.0,   "exp": 25, "skill": "speed_skill",      "skill_gain": 1.0, "injury_risk": 0.04},
    "ENDURANCE":    {"duration_s": 90,  "stamina": 25.0, "fatigue": 11.0,  "exp": 35, "skill": "endurance_skill",  "skill_gain": 1.1, "injury_risk": 0.05},
    "MENTAL":       {"duration_s": 45,  "stamina": 8.0,  "fatigue": 2.0,   "exp": 20, "skill": "mental_skill",     "skill_gain": 1.0, "injury_risk": 0.01},
    "SPARRING":     {"duration_s": 120, "stamina": 35.0, "fatigue": 18.0,  "exp": 55, "skill": "technical_skill",  "skill_gain": 1.5, "injury_risk": 0.18},
    "REST":         {"duration_s": 30,  "stamina": 0.0,  "fatigue": -8.0,  "exp": 5,  "skill": None,               "skill_gain": 0.0, "injury_risk": 0.0},
    "RECOVERY":     {"duration_s": 60,  "stamina": 0.0,  "fatigue": -14.0, "exp": 10, "skill": None,               "skill_gain": 0.0, "injury_risk": 0.0},
}


class FighterPhysiology(Base):
    __tablename__ = "fighter_physiology"
    fighter_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), primary_key=True)
    stamina_current: Mapped[float] = mapped_column(Float, default=100.0)
    stamina_max: Mapped[float] = mapped_column(Float, default=100.0)
    bonus_stamina_capacity: Mapped[float] = mapped_column(Float, default=0.0)
    last_stamina_tick_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    fatigue: Mapped[float] = mapped_column(Float, default=0.0)
    conditioning: Mapped[float] = mapped_column(Float, default=50.0)
    level: Mapped[int] = mapped_column(Integer, default=1)
    exp: Mapped[int] = mapped_column(Integer, default=0)
    technical_skill: Mapped[float] = mapped_column(Float, default=10.0)
    strength_skill: Mapped[float] = mapped_column(Float, default=10.0)
    speed_skill: Mapped[float] = mapped_column(Float, default=10.0)
    endurance_skill: Mapped[float] = mapped_column(Float, default=10.0)
    mental_skill: Mapped[float] = mapped_column(Float, default=10.0)


class FighterInjury(Base):
    __tablename__ = "fighter_injuries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fighter_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), index=True)
    body_part: Mapped[str] = mapped_column(String(16), index=True)
    severity: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(16), default="ACTIVE")
    remaining_seconds: Mapped[int] = mapped_column(Integer, default=300)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    healed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TrainingSession(Base):
    __tablename__ = "training_sessions"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_training_idempotency"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fighter_id: Mapped[int] = mapped_column(ForeignKey("fighters.id"), index=True)
    training_type: Mapped[str] = mapped_column(String(24), index=True)
    status: Mapped[str] = mapped_column(String(16), default="IN_PROGRESS")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_seconds: Mapped[int] = mapped_column(Integer)
    stamina_cost: Mapped[float] = mapped_column(Float)
    fatigue_delta: Mapped[float] = mapped_column(Float)
    exp_gain: Mapped[int] = mapped_column(Integer)
    injury_triggered: Mapped[bool] = mapped_column(Boolean, default=False)
    idempotency_key: Mapped[str] = mapped_column(String(128))
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
