from pydantic import BaseModel, Field

from agents.llm_client import LLMUnavailableError, call_structured_llm


class GroundedResponse(BaseModel):
    diagnosis: str = Field(description="Root-cause diagnosis grounded in the ticket and historical context.")
    recommended_actions: list[str] = Field(description="Actionable troubleshooting steps for the user or agent.")
    grounded_in_rag: bool = Field(description="Whether historical tickets informed this response.")


def _format_rag_context(retrieved_results: list) -> str:
    if not retrieved_results:
        return "No similar historical tickets found."
    snippets = []
    for idx, doc in enumerate(retrieved_results[:3], start=1):
        content = getattr(doc, "page_content", str(doc))
        snippets.append(f"[Historical Ticket {idx}]\n{content[:500]}")
    return "\n\n".join(snippets)


def generate_response_with_meta(ticket: str, retrieved_results: list) -> tuple[str, dict]:
    """Generate a RAG-grounded resolution using the LLM, with deterministic fallback."""
    rag_context = _format_rag_context(retrieved_results)
    system_prompt = (
        "You are an expert AI Customer Support Resolution Agent. "
        "Use the provided historical support tickets (RAG context) to ground your diagnosis "
        "and provide clear, actionable resolution steps."
    )
    user_prompt = f"Customer Ticket:\n{ticket}\n\nRetrieved Historical Context:\n{rag_context}"

    try:
        res = call_structured_llm(system_prompt, user_prompt, GroundedResponse)
        actions_md = "\n".join(f"- {step}" for step in res.recommended_actions)
        formatted = f"{res.diagnosis}\n\nRecommended Actions:\n{actions_md}"
        return formatted, {
            "mode": "llm",
            "grounded_in_rag": res.grounded_in_rag,
            "retrieved_count": len(retrieved_results),
        }
    except LLMUnavailableError:
        lower = ticket.lower()
        if "payment" in lower or "ssl" in lower:
            base = (
                "The issue appears related to payment gateway authentication or SSL/TLS configuration.\n\n"
                "Recommended Actions:\n"
                "- Verify SSL certificate validity and chain\n"
                "- Ensure server supports TLS 1.2/1.3\n"
                "- Restart payment gateway service and verify API keys"
            )
        elif "install" in lower or "update" in lower:
            base = (
                "The software installation issue may be caused by antivirus conflicts or corrupted setup files.\n\n"
                "Recommended Actions:\n"
                "- Temporarily disable antivirus and retry installation\n"
                "- Download the latest installer package\n"
                "- Restart the system before reinstalling"
            )
        elif "network" in lower or "internet" in lower:
            base = (
                "The issue appears related to network permissions or connectivity configuration.\n\n"
                "Recommended Actions:\n"
                "- Verify firewall and network permissions\n"
                "- Clear application cache and restart router/device\n"
                "- Re-authenticate into the application"
            )
        elif "sync" in lower:
            base = (
                "The synchronization issue may be caused by expired sync tokens or stale local cache.\n\n"
                "Recommended Actions:\n"
                "- Force a full synchronization\n"
                "- Re-login on all connected devices\n"
                "- Clear sync cache and update to the latest version"
            )
        else:
            base = (
                "The issue has been analyzed and routed for resolution.\n\n"
                "Recommended Actions:\n"
                "- Restart the affected service and verify configuration\n"
                "- Collect application logs for further inspection\n"
                "- Escalate to engineering if the issue persists"
            )

        if retrieved_results:
            base += f"\n\n[{len(retrieved_results)} similar historical ticket(s) were retrieved, though fallback advice was generated from ticket keywords.]"

        return base, {
            "mode": "fallback",
            "grounded_in_rag": False,
            "retrieved_count": len(retrieved_results),
        }


def generate_response(ticket: str, retrieved_results: list) -> str:
    response, _ = generate_response_with_meta(ticket, retrieved_results)
    return response
