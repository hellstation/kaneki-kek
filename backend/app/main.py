from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.db import Base, engine
from app.routers.auth import router as auth_router
from app.routers.misc import router as misc_router
from app.routers.search import router as search_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(title="Kaneki-Recon", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins + ["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(search_router)
app.include_router(misc_router)


@app.get("/api/health")
async def health():
    return {"ok": True, "name": "Kaneki-Recon"}
