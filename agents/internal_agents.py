"""
Internal Agents — backend specialist agents not exposed to product teams.
They perform automated pre-analysis and produce structured findings that
enrich the context passed to user-facing Domain Agents.
"""
import json
from concurrent.futures import ThreadPoolExecutor, as_completed

from config import MODEL, client, DOMAINS
from skg import StandardsKnowledgeGraph

skg = StandardsKnowledgeGraph()

_INTERNAL_SYSTEM = """You are an internal AEGIS governance analyst. Analyse the given query and
produce a compact JSON report for your domain. Be precise and actionable.

Return ONLY valid JSON matching this exact schema:
{
  "domain": "<domain_key>",
  "domain_name": "<human name>",
  "risk_level": "critical|high|medium|low|info",
  "relevant": true|false,
  "relevant_controls": ["CTRL-001", ...],
  "key_concerns": ["concern 1", "concern 2", ...],
  "required_artifacts": ["artifact type", ...],
  "recommendations": ["action 1", "action 2", ...],
  "questions_for_actor": ["question 1", ...]
}

If the query is not relevant to your domain, set relevant=false and return minimal fields.
Return ONLY the JSON object, no markdown, no explanation."""


def _run_internal_agent(domain_key: str, query: str) -> dict:
    domain_info = DOMAINS[domain_key]
    standards_snippet = skg.format_domain(domain_key)[:1500]

    prompt = (
        f"Domain: {domain_info['name']}\n"
        f"Agent: {domain_info['agent_name']}\n\n"
        f"Standards reference (excerpt):\n{standards_snippet}\n\n"
        f"Actor query to analyse:\n{query}"
    )

    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": _INTERNAL_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            max_tokens=600,
            temperature=0.1,
        )
        raw = response.choices[0].message.content.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        result = json.loads(raw)
        result["domain"] = domain_key
        result["domain_name"] = domain_info["name"]
        return result
    except Exception as e:
        return {
            "domain": domain_key,
            "domain_name": domain_info["name"],
            "risk_level": "info",
            "relevant": True,
            "relevant_controls": [],
            "key_concerns": [],
            "recommendations": [],
            "questions_for_actor": [],
            "error": str(e),
        }


def run_internal_analysis(query: str, max_workers: int = 3) -> dict[str, dict]:
    """
    Run all 6 internal agents against the query in parallel batches.
    Returns a dict keyed by domain_key → analysis report.
    """
    results = {}
    domain_keys = list(DOMAINS.keys())

    # Run in batches to respect Groq rate limits
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_run_internal_agent, dk, query): dk
            for dk in domain_keys
        }
        for future in as_completed(futures):
            dk = futures[future]
            try:
                results[dk] = future.result()
            except Exception as e:
                results[dk] = {"domain": dk, "risk_level": "info", "relevant": True, "error": str(e)}

    return results


def format_internal_context(analysis: dict[str, dict]) -> str:
    """Format internal analysis as a context block for domain agents."""
    lines = ["## Internal Pre-Analysis\n"]
    for dk, report in analysis.items():
        if not report.get("relevant", True):
            continue
        lines.append(f"### {report.get('domain_name', dk)}")
        lines.append(f"Risk: **{report.get('risk_level', 'info').upper()}**")
        if report.get("relevant_controls"):
            lines.append(f"Controls: {', '.join(report['relevant_controls'])}")
        if report.get("key_concerns"):
            lines.append("Concerns:")
            for c in report["key_concerns"]:
                lines.append(f"  - {c}")
        if report.get("recommendations"):
            lines.append("Recommended actions:")
            for r in report["recommendations"]:
                lines.append(f"  - {r}")
        lines.append("")
    return "\n".join(lines)
