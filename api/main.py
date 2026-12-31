from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agents.master_agent import run_support_pipeline

app = FastAPI(
    title="Multi-Agent AI Customer Support Automation System",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


class TicketRequest(BaseModel):
    ticket: str = Field(..., min_length=3, max_length=5000, description="Customer support ticket text")


@app.get("/health")
def health():
    return {"status": "ok", "service": "Multi-Agent AI Support Backend"}


@app.post("/analyze-ticket")
def analyze_ticket(request: TicketRequest):
    ticket = request.ticket.strip()
    if not ticket:
        raise HTTPException(status_code=400, detail="Ticket text cannot be empty.")
    return run_support_pipeline(ticket)


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_frontend():
        return FileResponse(str(FRONTEND_DIR / "index.html"))
else:
    @app.get("/")
    def home():
        return {"message": "AI Support Backend Running"}
