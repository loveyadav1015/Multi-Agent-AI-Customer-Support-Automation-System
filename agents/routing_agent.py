from typing import Literal
from pydantic import BaseModel, Field

from agents.llm_client import LLMUnavailableError, call_structured_llm

DEPARTMENTS = (
    "Security / Payment Team",
    "Networking Team",
    "Installation Team",
    "Cloud Sync Team",
    "General Support",
)


class RoutingDecision(BaseModel):
    department: Literal[
        "Security / Payment Team",
        "Networking Team",
        "Installation Team",
        "Cloud Sync Team",
        "General Support",
    ]
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0 and 1.")
    reasoning: str = Field(description="Brief explanation for routing to this department.")


def route_ticket_with_meta(ticket: str) -> tuple[str, dict]:
    """Route a ticket to the best department using LLM structured output with keyword fallback."""
    system_prompt = (
        "You are an autonomous support routing agent. "
        f"Classify the ticket into exactly one of these departments: {', '.join(DEPARTMENTS)}."
    )
    try:
        decision = call_structured_llm(system_prompt, ticket, RoutingDecision)
        return decision.department, {
            "mode": "llm",
            "confidence": round(decision.confidence, 2),
            "reasoning": decision.reasoning,
        }
    except LLMUnavailableError:
        lower = ticket.lower()
        if "payment" in lower or "ssl" in lower or "tls" in lower or "billing" in lower:
            dept = "Security / Payment Team"
        elif "network" in lower or "internet" in lower or "wifi" in lower or "timeout" in lower:
            dept = "Networking Team"
        elif "install" in lower or "setup" in lower or "update" in lower:
            dept = "Installation Team"
        elif "sync" in lower or "cloud" in lower:
            dept = "Cloud Sync Team"
        else:
            dept = "General Support"
        return dept, {"mode": "fallback", "confidence": 0.65, "reasoning": "Keyword heuristic fallback"}


def route_ticket(ticket: str) -> str:
    department, _ = route_ticket_with_meta(ticket)
    return department
