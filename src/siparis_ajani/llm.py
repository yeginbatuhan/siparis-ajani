from __future__ import annotations

import os

import httpx
from dotenv import load_dotenv
from langsmith import traceable

load_dotenv()

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
CHAT_MODEL = os.environ.get("SIPARIS_MODEL", "gemma4:12b")

_client = httpx.Client(base_url=OLLAMA_URL, timeout=300)


@traceable(run_type="llm", name="ollama_chat_tools", metadata={"ls_provider": "ollama", "ls_model_name": CHAT_MODEL})
def chat(messages: list[dict], tools: list[dict], model: str = CHAT_MODEL) -> dict:
    body = {"model": model, "stream": False, "think": False, "messages": messages, "tools": tools,
            "options": {"temperature": 0.0, "num_ctx": 8192, "num_predict": 700}}
    response = _client.post("/api/chat", json=body)
    if response.status_code == 400 and "think" in response.text.lower():
        body.pop("think")
        response = _client.post("/api/chat", json=body)
    response.raise_for_status()
    return response.json()["message"]
