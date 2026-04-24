"""
SDLC Pipeline Gates — formal governance checkpoints at each development stage.
Each gate evaluates PKG evidence against required controls before the team
can progress to the next stage.
"""
import json
from config import MODEL, client

GATES = {
    "requirements": {
        "label": "Requirements Gate",
        "description": "Validate that requirements are complete and governance-reviewed",
        "required_pkg": {
            "requirements": 1,
        },
        "required_controls": ["DATA-001", "DATA-004", "UX-001"],
        "required_approvals": [],
    },
    "design": {
        "label": "Design Gate",
        "description": "Validate architecture decisions, threat model, and data flows are approved",
        "required_pkg": {
            "requirements": 1,
            "design_decisions": 1,
            "artifacts": 1,
        },
        "required_controls": ["EA-001", "EA-002", "SEC-001", "DATA-004", "UX-002"],
        "required_approvals": ["architecture_decision"],
    },
    "development": {
        "label": "Development Gate",
        "description": "Validate code quality, SAST scan, and secrets hygiene before code freeze",
        "required_pkg": {
            "design_decisions": 1,
            "artifacts": 1,
        },
        "required_controls": ["SEC-001", "SEC-002", "SEC-004", "EA-003"],
        "required_approvals": [],
    },
    "testing": {
        "label": "Testing Gate",
        "description": "Validate test coverage, accessibility audit, and performance targets met",
        "required_pkg": {
            "test_results": 1,
        },
        "required_controls": ["UX-003", "UX-004", "SRE-001", "SRE-002", "SEC-002"],
        "required_approvals": [],
    },
    "release": {
        "label": "Release Gate",
        "description": "Full production readiness — all controls satisfied, approvals in place",
        "required_pkg": {
            "requirements": 1,
            "design_decisions": 1,
            "artifacts": 1,
            "control_evidence": 3,
            "test_results": 1,
        },
        "required_controls": [
            "EA-001", "EA-002", "SEC-001", "SEC-002", "SEC-003", "SEC-004",
            "DATA-001", "DATA-002", "DATA-003", "UX-001", "UX-003", "UX-004",
            "SRE-001", "SRE-002", "SRE-003", "AUD-001", "AUD-002",
        ],
        "required_approvals": ["architecture_decision", "production_readiness"],
    },
}


def evaluate_gate(gate_key: str, pkg_data: dict) -> dict:
    """
    Evaluate a single SDLC gate against current PKG state.
    Returns a result dict with status, controls_met, blockers.
    """
    gate = GATES.get(gate_key)
    if not gate:
        return {"stage": gate_key, "status": "unknown", "blockers": [f"Unknown gate: {gate_key}"]}

    blockers = []
    controls_met = 0

    # Check PKG category minimums
    for category, minimum in gate["required_pkg"].items():
        count = len(pkg_data.get(category, []))
        if count < minimum:
            blockers.append(f"Need ≥{minimum} {category.replace('_', ' ')} in PKG (have {count})")

    # Check satisfied controls in control_evidence
    evidenced = {
        e["control_id"]
        for e in pkg_data.get("control_evidence", [])
        if e.get("status") == "satisfied"
    }
    for ctrl in gate["required_controls"]:
        if ctrl in evidenced:
            controls_met += 1
        else:
            blockers.append(f"Control not evidenced: {ctrl}")

    # Check required approvals
    approved_types = {
        a["approval_type"]
        for a in pkg_data.get("approvals", [])
        if a.get("status") == "approved"
    }
    for approval_type in gate["required_approvals"]:
        if approval_type not in approved_types:
            blockers.append(f"Missing approval: {approval_type.replace('_', ' ')}")

    status = "passed" if not blockers else "failed"

    return {
        "stage": gate["label"],
        "gate_key": gate_key,
        "description": gate["description"],
        "status": status,
        "controls_met": controls_met,
        "controls_total": len(gate["required_controls"]),
        "blockers": blockers[:8],
    }


def evaluate_all_gates(pkg_data: dict) -> list[dict]:
    return [evaluate_gate(gk, pkg_data) for gk in GATES]


def get_current_stage(gate_results: list[dict]) -> str:
    """Return the furthest passed gate, or 'not started'."""
    for g in reversed(gate_results):
        if g["status"] == "passed":
            return g["stage"]
    return "Not started"


def generate_readiness_report(pkg_data: dict) -> str:
    """Ask LLM to produce a production readiness report from PKG state."""
    gate_results = evaluate_all_gates(pkg_data)
    gate_json = json.dumps(gate_results, indent=2)
    pkg_summary = {cat: len(items) for cat, items in pkg_data.items()}

    prompt = (
        "You are an AEGIS governance auditor. Based on the SDLC gate evaluation results and PKG summary below, "
        "produce a concise Production Readiness Report. Include:\n"
        "1. Overall readiness assessment (Ready / Not Ready / Conditional)\n"
        "2. Current SDLC stage\n"
        "3. Critical blockers that must be resolved before release\n"
        "4. Recommended next actions (prioritised)\n"
        "5. Risk summary\n\n"
        f"PKG Summary: {json.dumps(pkg_summary)}\n\n"
        f"Gate Results:\n{gate_json}"
    )

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1200,
    )
    return response.choices[0].message.content.strip()
