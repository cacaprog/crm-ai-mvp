from fastapi import FastAPI
from src.telegram.router import router as telegram_router

app = FastAPI(title="CRM AI Automation")
app.include_router(telegram_router)

@app.get("/health")
async def health():
    return {"status": "ok"}
