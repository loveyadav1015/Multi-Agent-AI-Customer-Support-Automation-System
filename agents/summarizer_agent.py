import re
from pydantic import BaseModel, Field

from agents.llm_client import LLMUnavailableError, call_structured_llm


class TicketSummary(BaseModel):
    summary: str = Field(description="Concise 1-2 sentence summary of the customer issue.")
    key_symptoms: list[str] = Field(default_factory=list, description="Key symptoms or error indicators.")
    affected_component: str = Field(default="General", description="Affected product or system component.")


def summarize_ticket_with_meta(ticket_text: str) -> tuple[str, dict]:
    """Summarize the ticket using an LLM with structured output, falling back to regex extraction."""
    system_prompt = (
        "You are a senior customer support triage analyst. "
        "Summarize the customer's support ticket clearly and concisely."
    )
    try:
        result = call_structured_llm(system_prompt, ticket_text, TicketSummary)
        return result.summary, {
            "mode": "llm",
            "key_symptoms": result.key_symptoms,
            "affected_component": result.affected_component,
        }
    except LLMUnavailableError:
        cleaned = re.sub(r"\s+", " ", ticket_text).strip()
        sentences = [s.strip() for s in cleaned.split(".") if s.strip()]
        summary = ". ".join(sentences[:2]) + ("." if sentences[:2] else "")
        return summary or cleaned[:200], {"mode": "fallback"}


def summarize_ticket(ticket_text: str) -> str:
    summary, _ = summarize_ticket_with_meta(ticket_text)
    return summary
