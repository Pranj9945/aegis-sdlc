"""
Product Agent — central governance coordinator for AEGIS SDLC.
Routes queries through internal pre-analysis and Domain Agents, then synthesises.
"""
import json

from config import MODEL, client, DOMAINS
from pkg import ProductKnowledgeGraph
from agents.domain_agents import call_domain_agent
from agents.internal_agents import run_internal_analysis, format_internal_context
from ui.console import (
    console, rule, domain_panel, synthesis_panel,
    internal_analysis_panel, pkg_update, spinner, step, warn,
)

pkg = ProductKnowledgeGraph()

_RISK_ORDER = ["critical", "high", "medium", "low", "info"]

_PRODUCT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "consult_domain_agent",
            "description": (
                "Consult a governance Domain Agent for expert guidance on a specific area. "
                "Call every domain that is touched by the request — do not skip high-risk domains."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "enum": list(DOMAINS.keys()),
                        "description": "Governance domain key",
                    },
                    "query": {
                        "type": "string",
                        "description": "Specific question for this domain agent",
                    },
                    "context": {
                        "type": "string",
                        "description": "Extra context from the actor's request relevant to this domain",
                    },
                },
                "required": ["domain", "query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_requirement",
            "description": "Record a product requirement in the Product Knowledge Graph.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "actor": {"type": "string"},
                    "priority": {"type": "string", "enum": ["critical", "high", "medium", "low"]},
                    "domains_affected": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["title", "description", "actor", "priority", "domains_affected"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "log_artifact",
            "description": "Record an SDLC artifact (document, diagram, spec) in the PKG.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "artifact_type": {
                        "type": "string",
                        "enum": [
                            "PRD", "architecture_diagram", "threat_model", "test_plan",
                            "runbook", "data_flow_diagram", "ADR", "API_spec", "other",
                        ],
                    },
                    "description": {"type": "string"},
                    "status": {"type": "string", "enum": ["draft", "in_review", "approved", "deprecated"]},
                },
                "required": ["title", "artifact_type", "description", "status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_pkg_status",
            "description": "Retrieve current state of the Product Knowledge Graph.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "enum": [
                            "requirements", "design_decisions", "artifacts",
                            "control_evidence", "approvals", "test_results",
                            "incidents", "waivers", "summary",
                        ],
                    },
                },
                "required": ["category"],
            },
        },
    },
]


def _execute_product_tool(name: str, args: dict, actor: str, internal_ctx: str, domain_results: dict) -> str:
    if name == "consult_domain_agent":
        domain = args["domain"]
        query = args["query"]
        context = args.get("context") or None
        domain_info = DOMAINS[domain]

        with spinner(f"Consulting {domain_info['agent_name']}…"):
            text, risk = call_domain_agent(
                domain_key=domain,
                query=query,
                actor=actor,
                context=context,
                internal_analysis=internal_ctx,
            )

        domain_panel(domain_info["name"], domain_info["agent_name"], text, risk)
        domain_results[domain] = (text, risk)
        return json.dumps({
            "domain": domain,
            "agent": domain_info["agent_name"],
            "risk": risk,
            "response": text[:2000],
        })

    if name == "add_requirement":
        item_id = pkg.add("requirements", {
            "title": args["title"],
            "description": args["description"],
            "actor": args["actor"],
            "priority": args["priority"],
            "domains_affected": args["domains_affected"],
            "status": "open",
        })
        msg = f"Requirement '{args['title']}' recorded (ID: {item_id})"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "log_artifact":
        item_id = pkg.add("artifacts", {
            "title": args["title"],
            "artifact_type": args["artifact_type"],
            "description": args["description"],
            "status": args["status"],
        })
        msg = f"Artifact '{args['title']}' logged (ID: {item_id})"
        pkg_update(msg)
        return json.dumps({"id": item_id, "message": msg})

    if name == "get_pkg_status":
        category = args["category"]
        if category == "summary":
            return json.dumps({"summary": pkg.summary()})
        return json.dumps({"items": pkg.get_recent(category, 10)})

    return json.dumps({"error": f"Unknown tool: {name}"})


def run_product_agent(actor: str, query: str) -> str:
    """
    Full governance session for an actor query.
    Phase 1 — internal parallel pre-analysis across all 6 domains.
    Phase 2 — LLM-orchestrated domain agent consultations (enriched with Phase 1).
    Phase 3 — synthesis panel with overall risk.
    Returns the final synthesis text.
    """
    domain_results: dict[str, tuple[str, str]] = {}

    rule(f"AEGIS Governance Session  ·  {actor}", style="cyan")

    # --- Phase 1: Internal pre-analysis ---
    with spinner("Running internal governance pre-analysis across all domains…"):
        internal = run_internal_analysis(query)

    relevant_findings = [r for r in internal.values() if r.get("relevant", True)]
    internal_analysis_panel(relevant_findings)
    internal_ctx = format_internal_context(internal)

    high_risk_domains = [
        dk for dk, r in internal.items()
        if r.get("risk_level") in ("critical", "high")
    ]
    risk_hint = (
        f"\n\n> Pre-analysis identified **HIGH/CRITICAL risk** in: {', '.join(high_risk_domains)}. "
        "Ensure these are consulted first."
    ) if high_risk_domains else ""

    # --- Phase 2: Product Agent orchestration ---
    domain_list = "\n".join(
        f"- `{key}`: {info['agent_name']} — {info['description']}"
        for key, info in DOMAINS.items()
    )
    pkg_summary = pkg.format_summary()

    system_prompt = (
        "You are the **AEGIS Product Agent** — the central governance coordinator "
        "in the AEGIS SDLC Operating Model.\n\n"
        "## Protocol\n"
        "1. Identify ALL governance domains relevant to the actor's request\n"
        "2. Call `consult_domain_agent` for each relevant domain — never skip domains flagged critical/high\n"
        "3. After all domain consultations, use `add_requirement` or `log_artifact` for any disclosed items\n"
        "4. Produce a final governance synthesis covering:\n"
        "   - Overall risk level\n"
        "   - Key blockers and compliance gaps\n"
        "   - Required evidence and approvals\n"
        "   - Prioritised next steps for the actor\n\n"
        f"**Actor:** {actor}\n\n"
        f"## Governance Domains\n{domain_list}{risk_hint}\n\n"
        f"{pkg_summary}\n\n"
        f"{internal_ctx}"
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"[{actor}] {query}"},
    ]

    step("Product Agent routing query to governance domains…")

    while True:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=_PRODUCT_TOOLS,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        finish_reason = response.choices[0].finish_reason

        if finish_reason != "tool_calls" or not msg.tool_calls:
            # Stream the final synthesis for live feel
            stream = client.chat.completions.create(
                model=MODEL,
                messages=messages,
                stream=True,
            )
            streamed = ""
            for chunk in stream:
                piece = chunk.choices[0].delta.content or ""
                streamed += piece
            final_text = streamed or (msg.content or "")
            break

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
            result = _execute_product_tool(tc.function.name, args, actor, internal_ctx, domain_results)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    # --- Phase 3: Synthesis ---
    if domain_results:
        risks = [r for _, r in domain_results.values()]
        overall_risk = min(risks, key=lambda r: _RISK_ORDER.index(r) if r in _RISK_ORDER else 4)
    else:
        overall_risk = "info"

    synthesis_panel(actor, final_text)
    return final_text
