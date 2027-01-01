from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .graph import run
from .store import ORDERS

app = FastAPI(title="Sipariş Ajanı")
app.add_middleware(CORSMiddleware, allow_origins=["https://yeginbatuhan.github.io"], allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type"])


class RunRequest(BaseModel):
    request: str = Field(min_length=3, max_length=500)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/orders")
def orders() -> dict:
    return {key: {"status": value["status"], "items": [item["sku"] for item in value["items"]]}
            for key, value in ORDERS.items()}


@app.post("/api/run")
def run_agent(body: RunRequest) -> dict:
    return run(body.request.strip(), guarded=True, source="web-demo")
