from fastapi import FastAPI
from src.config import settings

app = FastAPI(title="CRM AI Automation")

@app.get("/health")
async def health():
    return {"status": "ok"}
