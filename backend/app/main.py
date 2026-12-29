from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from app.core.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    auth,
    carbon,
    carpool,
    communities,
    events,
    impact,
    recommendations,
    supporting,
)
from app.services.seed import seed_demo_data

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if settings.AUTO_SEED_DEMO_DATA:
        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "GreenCircle modular monolith API: Measure -> Identify -> Recommend -> Act -> Verify -> Reduce. "
        "Supports both COLLEGE and RESIDENTIAL communities on one shared platform."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(communities.router, prefix=prefix)
app.include_router(carbon.router, prefix=prefix)
app.include_router(recommendations.router, prefix=prefix)
app.include_router(carpool.router, prefix=prefix)
app.include_router(events.router, prefix=prefix)
app.include_router(impact.router, prefix=prefix)
app.include_router(supporting.router, prefix=prefix)


STATIC_INDEX = Path(__file__).resolve().parent / "static" / "index.html"


@app.get("/app", include_in_schema=False)
def live_app():
    return FileResponse(STATIC_INDEX)


@app.get("/")
def root():
    return RedirectResponse(url="/app")


@app.get("/api-info")
def api_info():
    return {
        "name": "GreenCircle API",
        "story": "Measure -> Identify -> Recommend -> Act -> Verify -> Reduce",
        "docs": "/docs",
        "app": "/app",
        "api_prefix": prefix,
    }


@app.get("/health")
def health():
    return {"status": "ok"}
