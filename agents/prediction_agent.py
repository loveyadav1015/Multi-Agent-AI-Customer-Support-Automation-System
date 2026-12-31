import re
from typing import Literal
from pydantic import BaseModel, Field

from agents.llm_client import LLMUnavailableError, call_structured_llm

PRIORITY_SLA = {
    "critical": "Estimated Resolution: 1 Hour",
    "high": "Estimated Resolution: 3 Hours",
    "medium": "Estimated Resolution: 1 Day",
    "low": "Estimated Resolution: 2 Days",
}


class PredictionResult(BaseModel):
    priority: Literal["critical", "high", "medium", "low"]
    estimated_resolution_time: str = Field(description="Human-readable SLA estimate, e.g. 'Estimated Resolution: 3 Hours'")
    reasoning: str = Field(description="Why this priority and SLA were assigned.")


def predict_resolution_from_ticket(ticket: str) -> tuple[str, str, dict]:
    """Dynamically infer ticket priority and SLA using LLM structured output with heuristic fallback."""
    system_prompt = (
        "You are an SLA & Incident Priority Prediction Agent. "
        "Analyze the ticket urgency, business impact, and severity to assign priority "
        "(critical, high, medium, low) and estimated resolution time."
    )
    try:
        result = call_structured_llm(system_prompt, ticket, PredictionResult)
        return result.priority, result.estimated_resolution_time, {
            "mode": "llm",
            "reasoning": result.reasoning,
        }
    except LLMUnavailableError:
        lower = ticket.lower()
        if any(w in lower for w in ("outage", "payment", "security", "crash", "data loss")) or re.search(r"\bdown\b", lower):
            priority = "critical"
        elif any(w in lower for w in ("fail", "error", "blocked", "unable", "urgent")):
            priority = "high"
        elif any(w in lower for w in ("slow", "intermittent", "sync")):
            priority = "medium"
        else:
            priority = "low"
        return priority, PRIORITY_SLA[priority], {
            "mode": "fallback",
            "reasoning": "Urgency keyword heuristic fallback",
        }


def predict_resolution_time(priority: str) -> str:
    return PRIORITY_SLA.get(priority.lower(), "Estimated Resolution: 2 Days")
