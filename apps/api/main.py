from contextlib import asynccontextmanager
from fastapi import FastAPI
from apps.api.db import Base, engine
from apps.api.modules.auth import models as _auth_models  # noqa: F401
from apps.api.modules.auth.router import router as auth_router
from apps.api.modules.challenges import models as _challenge_models  # noqa: F401
from apps.api.modules.challenges.router import router as challenges_router
from apps.api.modules.fighters import models as _fighter_models  # noqa: F401
from apps.api.modules.fighters.router import router as fighters_router
from apps.api.modules.fights import models as _fight_models  # noqa: F401
from apps.api.modules.fights.router import router as fights_router
from apps.api.modules.seasons import models as _season_models  # noqa: F401
from apps.api.modules.seasons.router import router as seasons_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="FIGHTVERSE API", version="0.4.0", lifespan=lifespan)
app.include_router(auth_router)
app.include_router(fighters_router)
app.include_router(fights_router)
app.include_router(challenges_router)
app.include_router(seasons_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "fightverse-api"}
