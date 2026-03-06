from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.telegram.router import router as telegram_router
from src.routers.google_auth import router as google_auth_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    from src.scheduler.scheduler import start_scheduler, stop_scheduler
    start_scheduler()
    yield
    stop_scheduler()


app = FastAPI(title="CRM AI Automation", lifespan=lifespan)
app.include_router(telegram_router)
app.include_router(google_auth_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
