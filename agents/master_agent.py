import time
from typing import Any

from agents.prediction_agent import predict_resolution_from_ticket
from agents.response_agent import generate_response_with_meta
from agents.routing_agent import route_ticket_with_meta
from agents.summarizer_agent import summarize_ticket_with_meta


def _record_trace(
    traces: list[dict[str, Any]],
    agent: str,
    status: str,
    start_ts: float,
    details: dict[str, Any] | None = None,
) -> None:
    traces.append(
        {
            "agent": agent,
            "status": status,
            "duration_ms": round((time.perf_counter() - start_ts) * 1000, 2),
            "details": details or {},
        }
    )


def run_support_pipeline(ticket: str) -> dict[str, Any]:
    """Stateful multi-agent orchestrator with guardrails, fallbacks, and execution traces."""
    traces: list[dict[str, Any]] = []

    # 1. Summarizer Agent
    t0 = time.perf_counter()
    try:
        summary, sum_meta = summarize_ticket_with_meta(ticket)
        _record_trace(traces, "summarizer_agent", "ok", t0, sum_meta)
    except Exception as exc:
        summary = ticket[:200]
        _record_trace(traces, "summarizer_agent", "error", t0, {"error": str(exc)})

    # 2. Routing Agent
    t0 = time.perf_counter()
    try:
        department, route_meta = route_ticket_with_meta(ticket)
        _record_trace(traces, "routing_agent", "ok", t0, route_meta)
    except Exception as exc:
        department = "General Support"
        route_meta = {"confidence": 0.0}
        _record_trace(traces, "routing_agent", "error", t0, {"error": str(exc)})

    # 3. Prediction Agent (dynamic priority + SLA)
    t0 = time.perf_counter()
    try:
        priority, prediction, pred_meta = predict_resolution_from_ticket(ticket)
        _record_trace(traces, "prediction_agent", "ok", t0, {"priority": priority, **pred_meta})
    except Exception as exc:
        priority = "medium"
        prediction = "Estimated Resolution: 1 Day"
        _record_trace(traces, "prediction_agent", "error", t0, {"error": str(exc)})

    # 4. RAG Retrieval Agent
    t0 = time.perf_counter()
    retrieved_results = []
    similar_tickets: list[str] = []
    try:
        from rag.retriever import retrieve_similar_tickets

        retrieved_results = retrieve_similar_tickets(ticket)
        similar_tickets = [getattr(r, "page_content", str(r))[:400] for r in retrieved_results]
        _record_trace(traces, "rag_retriever", "ok", t0, {"matches": len(similar_tickets)})
    except Exception as exc:
        _record_trace(traces, "rag_retriever", "error", t0, {"error": str(exc)})

    # 5. Response Generation Agent (grounded in RAG)
    t0 = time.perf_counter()
    try:
        ai_response, resp_meta = generate_response_with_meta(ticket, retrieved_results)
        _record_trace(traces, "response_agent", "ok", t0, resp_meta)
    except Exception as exc:
        ai_response = "Unable to generate automated resolution. Please escalate this ticket to support manually."
        _record_trace(traces, "response_agent", "error", t0, {"error": str(exc)})

    return {
        "summary": summary,
        "department": department,
        "confidence": route_meta.get("confidence", 0.0),
        "priority": priority,
        "estimated_resolution_time": prediction,
        "similar_tickets": similar_tickets,
        "ai_resolution": ai_response,
        "traces": traces,
    }


def master_agent(ticket: str) -> dict[str, Any]:
    result = run_support_pipeline(ticket)
    print("\n" + "=" * 60)
    print("MULTI-AGENT AI SUPPORT ANALYSIS")
    print("=" * 60)
    print(f"\n[1] Summary: {result['summary']}")
    print(f"[2] Department: {result['department']} (confidence: {result['confidence']})")
    print(f"[3] Priority: {result['priority']} | {result['estimated_resolution_time']}")
    print(f"[4] Similar Tickets Found: {len(result['similar_tickets'])}")
    print(f"\n[5] AI Resolution:\n{result['ai_resolution']}")
    print(f"\n[Traces] {len(result['traces'])} steps recorded")
    return result


if __name__ == "__main__":
    user_ticket = input("Enter customer support ticket:\n\n")
    master_agent(user_ticket)
