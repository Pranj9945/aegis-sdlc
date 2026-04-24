"""
Domain Agents — user-facing governance agents for queries, compliance, approvals,
and evidence exchange. Each agent specialises in one SDLC governance domain.
"""
import json
from typing import Optional

from config import MODEL, client, DOMAINS
from skg import StandardsKnowledgeGraph
from pkg import ProductKnowledgeGraph
from ui.console import console, domain_panel, pkg_update

skg = StandardsKnowledgeGraph()
pkg = ProductKnowledgeGraph()

_RISK_KEYWORDS = {
    "critical": ["critical", "breach", "gdpr violation", "data loss", "zero-day"],
    "high":     ["high risk", "must not", "blocked", "security gap", "non-compliant", "vulnerability"],
    "medium":   ["medium", "review required", "should", "recommend", "partial"],
    "low":      ["low risk", "informational", "optional", "nice to have"],
}


def _infer_risk(text: str) -> str:
    lower = text.lower()
    for level, keywords in _RISK_KEYWORDS.items():
        if any(kw in lower for kw in keywords):
            return level
    return "medium"


# ---------------------------------------------------------------------------
# Tool definitions (Groq/OpenAI format)
# ---------------------------------------------------------------------------

def _make_domain_tools() -> list:
    return [
        {
            "type": "function",
            "function": {
                "name": "record_control_evidence",
                "description": "Record evidence that a governance control has been satisfied.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "control_id": {"type": "string"},
                        "evidence_summary": {"type": "string"},
                        "status": {"type": "string", "enum": ["satisfied", "partial", "not_satisfied"]},
                    },
                    "required": ["control_id", "evidence_summary", "status"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "request_approval",
                "description": "Request a formal governance approval for a decision, waiver, or artifact.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "description": {"type": "string"},
                        "approval_type": {
                            "type": "string",
                            "enum": [
                                "architecture_decision", "technology_adoption",
                                "security_exception", "data_processing",
                                "waiver", "production_readiness",
                            ],
                        },
                        "justification": {"type": "string"},
                    },
                    "required": ["title", "description", "approval_type", "justification"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "log_design_decision",
                "description": "Record an Architecture Decision Record (ADR) in the PKG.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "context": {"type": "string"},
                        "decision": {"type": "string"},
                        "consequences": {"type": "string"},
                        "status": {"type": "string", "enum": ["proposed", "accepted", "deprecated", "superseded"]},
                    },
                    "required": ["title", "context", "decision", "consequences", "status"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "log_incident",
                "description": "Record a governance incident, risk finding, or compliance gap.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "severity": {"type": "string", "enum": ["critical", "high", "medium", "low"]},
                        "description": {"type": "string"},
                        "remediation": {"type": "string"},
                    },
                    "required": ["title", "severity", "description", "remediation"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "query_pkg",
                "description": "Query recent items from the Product Knowledge Graph.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "category": {
                            "type": "string",
                            "enum": [
                                "requirements", "design_decisions", "artifacts",
                                "control_evidence", "approvals", "test_results",
                                "incidents", "waivers",
                            ],
                        },
                        "n": {"type": "integer"},
                    },
                    "required": ["category"],
                },
            },
        },
    ]


def _execute_tool(name: str, args: dict, domain_key: str) -> str:
    if name == "record_control_evidence":
        item_id = pkg.add("control_evidence", {
            "control_id": args["control_id"],
            "evidence_summary": args["evidence_summary"],
            "status": args["status"],
            "domain": domain_key,
        })
        msg = f"Control {args['control_id']} evidence recorded as '{args['status']}' (ID: {item_id})"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "request_approval":
        item_id = pkg.add("approvals", {
            "title": args["title"],
            "description": args["description"],
            "approval_type": args["approval_type"],
            "justification": args["justification"],
            "status": "pending",
            "domain": domain_key,
        })
        msg = f"Approval '{args['title']}' submitted (ID: {item_id}, status: pending)"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "log_design_decision":
        item_id = pkg.add("design_decisions", {
            "title": args["title"],
            "context": args["context"],
            "decision": args["decision"],
            "consequences": args["consequences"],
            "status": args["status"],
            "domain": domain_key,
        })
        msg = f"ADR '{args['title']}' logged (ID: {item_id})"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "log_incident":
        item_id = pkg.add("incidents", {
            "title": args["title"],
            "severity": args["severity"],
            "description": args["description"],
            "remediation": args["remediation"],
            "status": "open",
            "domain": domain_key,
        })
        msg = f"Incident '{args['title']}' logged (severity: {args['severity']}, ID: {item_id})"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "query_pkg":
        items = pkg.get_recent(args["category"], args.get("n", 5))
        return json.dumps({"category": args["category"], "count": len(items), "items": items})

    return json.dumps({"error": f"Unknown tool: {name}"})


def call_domain_agent(
    domain_key: str,
    query: str,
    actor: str,
    context: Optional[str] = None,
    internal_analysis: Optional[str] = None,
) -> tuple[str, str]:
    """
    Run a Domain Agent. Returns (response_text, risk_level).
    Never streams with tools present (Groq limitation).
    Streams the final text-only response for live feel.
    """
    domain_info = DOMAINS[domain_key]
    standards_text = skg.format_domain(domain_key)
    pkg_summary = pkg.format_summary()

    internal_block = f"\n\n{internal_analysis}" if internal_analysis else ""

    system_prompt = (
        f"You are the **{domain_info['agent_name']}** — a governance specialist in "
        f"{domain_info['name']} within the AEGIS SDLC operating model.\n\n"
        "Your responsibilities:\n"
        "- Evaluate the request against your domain's standards, policies, and controls\n"
        "- Provide a clear RISK LEVEL at the start: CRITICAL / HIGH / MEDIUM / LOW / INFO\n"
        "- List specific applicable controls (with IDs) and what evidence is needed\n"
        "- Record decisions, evidence, incidents, and approvals in the PKG using your tools\n"
        "- Give the actor concrete, numbered next steps\n"
        "- Flag hard blockers that prevent progress\n\n"
        f"You are responding to a **{actor}**.\n\n"
        f"---\n\n{standards_text}{internal_block}\n\n---\n\n{pkg_summary}\n\n"
        "Format your response:\n"
        "**Risk Level:** [CRITICAL/HIGH/MEDIUM/LOW/INFO]\n"
        "**Applicable Controls:** [list]\n"
        "**Findings:** [analysis]\n"
        "**Required Evidence:** [list]\n"
        "**Next Steps:** [numbered list]\n"
        "**Blockers:** [any hard blockers or 'None']"
    )

    user_content = f"Query: {query}"
    if context:
        user_content = f"Context: {context}\n\n{user_content}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]
    tools = _make_domain_tools()
    final_text = ""

    while True:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        if finish_reason != "tool_calls" or not msg.tool_calls:
            # Final text — stream it for live feel
            stream = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                stream=True,
            )
            streamed = ""
            for chunk in stream:
                piece = chunk.choices[0].delta.content or ""
                if piece:
                    streamed += piece
            final_text = streamed or (msg.content or "")
            break

        # Execute tool calls
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in msg.tool_calls
            ],
        })
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            result = _execute_tool(tc.function.name, args, domain_key)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    risk = _infer_risk(final_text)
    return final_text, risk
