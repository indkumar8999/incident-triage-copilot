from fastapi import FastAPI
from pydantic import BaseModel
from core.triage_engine import triage

app = FastAPI(title="Incident Triage Copilot (Local Ollama)")

class TriageRequest(BaseModel):
    text: str

@app.get("/health")
def health():
    return {"ok": True}

@app.post("/triage")
def triage_endpoint(req: TriageRequest):
    return triage(req.text)
