const API_BASE = window.API_BASE_URL || "";

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text ?? "";
    return div.innerHTML;
}

async function analyzeTicket() {
    const ticket = document.getElementById("ticket").value.trim();
    const output = document.getElementById("output");
    const btn = document.getElementById("analyzeBtn");

    if (ticket.length < 3 || ticket.length > 5000) {
        output.innerHTML = `<div class="result"><p>Please enter a support ticket between 3 and 5000 characters.</p></div>`;
        return;
    }

    btn.disabled = true;
    btn.textContent = "Analyzing...";
    output.innerHTML = `<div class="result"><p>Running multi-agent pipeline...</p></div>`;

    try {
        const response = await fetch(`${API_BASE}/analyze-ticket`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ ticket })
        });

        if (!response.ok) {
            let errMsg = `Server returned ${response.status}`;
            try {
                const errData = await response.json();
                if (errData.detail) {
                    errMsg = typeof errData.detail === "string"
                        ? errData.detail
                        : JSON.stringify(errData.detail);
                }
            } catch (_) {}
            throw new Error(errMsg);
        }

        const data = await response.json();
        const tracesHtml = (data.traces || [])
            .map(t => {
                const mode = t.details && t.details.mode ? ` (${t.details.mode})` : "";
                return `• ${escapeHtml(t.agent)}${escapeHtml(mode)}: ${escapeHtml(t.status)} in ${t.duration_ms} ms`;
            })
            .join("\n");

        const similarText = (data.similar_tickets || []).length
            ? data.similar_tickets.join("\n\n------------------------\n\n")
            : "No similar historical tickets found.";

        output.innerHTML = `
            <div class="result">
                <div class="section">
                    <div class="title">Ticket Summary</div>
                    <pre>${escapeHtml(data.summary)}</pre>
                </div>

                <div class="section">
                    <div class="title">Department Routing</div>
                    <pre>${escapeHtml(data.department)} (Confidence: ${data.confidence ?? "N/A"})</pre>
                </div>

                <div class="section">
                    <div class="title">Priority &amp; Estimated Resolution Time</div>
                    <pre>Priority: ${escapeHtml((data.priority || "medium").toUpperCase())}\n${escapeHtml(data.estimated_resolution_time)}</pre>
                </div>

                <div class="section">
                    <div class="title">AI Resolution</div>
                    <pre>${escapeHtml(data.ai_resolution)}</pre>
                </div>

                <div class="section">
                    <div class="title">Similar Historical Tickets (RAG)</div>
                    <pre>${escapeHtml(similarText)}</pre>
                </div>

                <div class="section">
                    <div class="title">Agent Execution Traces</div>
                    <pre>${tracesHtml || "No traces recorded."}</pre>
                </div>
            </div>
        `;
    } catch (err) {
        output.innerHTML = `<div class="result"><div class="title">Error</div><pre>${escapeHtml(err.message)}</pre></div>`;
    } finally {
        btn.disabled = false;
        btn.textContent = "Analyze Ticket";
    }
}
