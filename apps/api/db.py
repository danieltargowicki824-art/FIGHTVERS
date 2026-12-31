from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./fightverse_dev.db"
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def ensure_sqlite_schema(target_engine=engine) -> None:
    if not str(target_engine.url).startswith("sqlite"):
        return
    inspector = inspect(target_engine)
    if "challenges" not in inspector.get_table_names():
        return
    columns = {col["name"] for col in inspector.get_columns("challenges")}
    if "entry_fee" not in columns:
        with target_engine.begin() as conn:
            conn.execute(
                text("ALTER TABLE challenges ADD COLUMN entry_fee INTEGER NOT NULL DEFAULT 0")
            )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()