"""Standards Knowledge Graph — central source of policies, standards, and controls."""
import json
from pathlib import Path

SKG_FILE = Path(__file__).parent / "aegis_data" / "skg.json"

_DEFAULT_SKG = {
    "enterprise_architecture": {
        "standards": [
            "TOGAF Architecture Framework compliance required for all major systems",
            "Microservices must expose health endpoints at /health and /ready",
            "All services must implement circuit breaker pattern for external dependencies",
            "API versioning required: /v1/, /v2/ prefix pattern",
            "Event-driven architecture preferred for async workflows",
            "Data contracts must be documented in Architecture Decision Records (ADRs)",
            "Maximum 3 hops for synchronous service-to-service calls",
        ],
        "policies": [
            "Architecture Review Board (ARB) approval required for new technology adoption",
            "All architectural decisions must have a documented ADR within 5 business days",
            "Legacy system decommission plans required when introducing replacements",
            "Shared services must have published SLAs before onboarding consumers",
        ],
        "controls": [
            "EA-001: Technology radar alignment verified",
            "EA-002: ADR documentation completeness check",
            "EA-003: Integration pattern compliance review",
            "EA-004: API design standards sign-off",
            "EA-005: Dependency map current and approved",
        ],
    },
    "cybersecurity": {
        "standards": [
            "OWASP Top 10 vulnerabilities must be mitigated before release",
            "All data in transit must use TLS 1.2 or higher",
            "All data at rest must be encrypted using AES-256",
            "Multi-factor authentication required for all admin and privileged access",
            "Principle of least privilege applied to all service accounts and IAM roles",
            "SAST and DAST scans required in CI/CD pipeline — zero critical findings allowed",
            "Secrets must never be stored in source code or container images",
            "Software Bill of Materials (SBOM) required for all production containers",
        ],
        "policies": [
            "Security review required for all external-facing components before launch",
            "Critical vulnerabilities patched within 24 hours of disclosure",
            "High vulnerabilities patched within 7 days",
            "Penetration testing required annually for production systems",
            "Security training mandatory for all engineers annually",
            "Incident response plan exercised quarterly",
        ],
        "controls": [
            "SEC-001: SAST scan results reviewed and signed off",
            "SEC-002: Dependency vulnerability check — no critical/high unmitigated",
            "SEC-003: Authentication and authorisation mechanism reviewed",
            "SEC-004: Secrets management verification (no hardcoded credentials)",
            "SEC-005: Network security configuration (firewall, WAF, segmentation)",
            "SEC-006: SBOM generated and stored",
        ],
    },
    "data_privacy": {
        "standards": [
            "GDPR compliance required for all EU personal data processing",
            "CCPA compliance required for California residents' data",
            "Data minimisation: collect only what is necessary and documented",
            "Data retention policies must be documented and technically enforced",
            "PII must be identified, classified, and catalogued in the data inventory",
            "Right to erasure (RTBF) must be technically implementable",
            "Pseudonymisation or anonymisation required where possible",
        ],
        "policies": [
            "Privacy Impact Assessment (PIA) required for any new personal data collection",
            "Data Processing Agreements (DPAs) required with all third-party processors",
            "Data breach notification within 72 hours of confirmed discovery",
            "Consent management must be granular, documented, and withdrawable",
            "Cross-border data transfers require approved legal mechanisms (SCCs, adequacy)",
        ],
        "controls": [
            "DATA-001: PII data classification completed and reviewed",
            "DATA-002: Retention policy documented and enforced in system",
            "DATA-003: Consent mechanism design verified",
            "DATA-004: Data flow diagram current and approved",
            "DATA-005: Third-party DPA in place and signed",
            "DATA-006: PIA completed and filed",
        ],
    },
    "ux_design": {
        "standards": [
            "WCAG 2.1 Level AA accessibility compliance required for all user interfaces",
            "Design system components must be used; custom UI requires design team sign-off",
            "Mobile-first responsive design required for all customer-facing surfaces",
            "User research must support all major feature decisions (minimum 5 participants)",
            "Colour contrast ratio minimum 4.5:1 for normal text, 3:1 for large text",
            "Keyboard navigation must work for all interactive elements",
            "Error messages must be human-readable, specific, and actionable",
        ],
        "policies": [
            "UX review required for all user-facing changes before development starts",
            "Accessibility audit required before every production release",
            "A/B testing requires analytics and UX team approval",
            "User journey maps must be maintained for all core flows",
            "Usability testing required before major releases (minimum 5 participants)",
        ],
        "controls": [
            "UX-001: WCAG 2.1 AA compliance check completed",
            "UX-002: Design system adherence verified",
            "UX-003: Usability test conducted and results documented",
            "UX-004: Accessibility audit passed (no critical issues)",
            "UX-005: Responsive design verified across breakpoints",
        ],
    },
    "reliability_engineering": {
        "standards": [
            "99.9% availability SLO for Tier 1 production services (≤8.7h downtime/year)",
            "99.5% availability SLO for Tier 2 production services (≤43.8h downtime/year)",
            "P95 API latency target: ≤ 200ms; P99 ≤ 500ms",
            "Error budget policy must be defined, monitored, and enforced",
            "Runbooks required for all production services before launch",
            "Chaos engineering baseline tests required quarterly for Tier 1 services",
            "Automated rollback capability required for all deployments",
        ],
        "policies": [
            "SLO review required before any new service moves to production",
            "Blameless post-mortems required for all SEV1 and SEV2 incidents within 5 days",
            "On-call rotation with documented escalation paths for all production services",
            "Capacity planning review required quarterly",
            "Disaster recovery drill required annually with documented RTO/RPO",
        ],
        "controls": [
            "SRE-001: SLO definition and baseline metrics established",
            "SRE-002: Runbook completeness and accuracy verified",
            "SRE-003: Monitoring, alerting, and dashboards configured",
            "SRE-004: Incident response plan documented and tested",
            "SRE-005: DR plan documented, tested, and RTO/RPO validated",
            "SRE-006: Load test results meeting capacity targets",
        ],
    },
    "compliance_audit": {
        "standards": [
            "SOC 2 Type II controls must be maintained and evidence collected continuously",
            "ISO 27001 Annex A controls alignment required",
            "Change management process (CAB) must be followed for all production changes",
            "Audit trails must be immutable, tamper-evident, and retained for 7 years",
            "Segregation of duties required for all financial and privileged controls",
            "Risk register must be maintained, reviewed, and updated quarterly",
        ],
        "policies": [
            "All production changes require Change Advisory Board (CAB) approval",
            "Audit log reviews conducted monthly by compliance team",
            "Internal audit cycle: annual, covering all in-scope systems",
            "External audit: annually by certified independent auditor",
            "Control waivers require CISO and Business Owner sign-off with time-bound remediation plan",
            "Third-party risk assessments required annually for critical vendors",
        ],
        "controls": [
            "AUD-001: Change management compliance verified (CAB approval on record)",
            "AUD-002: Audit trail integrity confirmed (immutability test passed)",
            "AUD-003: Control effectiveness evidence collected and mapped to SOC 2 / ISO 27001",
            "AUD-004: Risk register current, reviewed, and treatment plans actioned",
            "AUD-005: Waiver documentation complete, approved, and time-bound",
            "AUD-006: Third-party vendor risk assessment on file",
        ],
    },
}


class StandardsKnowledgeGraph:
    """Central source of policies, standards, and controls used to guide SDLC governance."""

    def __init__(self):
        SKG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if not SKG_FILE.exists():
            with open(SKG_FILE, "w") as f:
                json.dump(_DEFAULT_SKG, f, indent=2)
        with open(SKG_FILE) as f:
            self.data = json.load(f)

    def get_domain(self, domain: str) -> dict:
        return self.data.get(domain, {})

    def format_domain(self, domain: str) -> str:
        d = self.get_domain(domain)
        if not d:
            return f"No standards found for: {domain}"
        lines = [f"# {domain.replace('_', ' ').title()} — Standards & Controls"]
        for section, items in d.items():
            lines.append(f"\n## {section.replace('_', ' ').title()}")
            for item in items:
                lines.append(f"- {item}")
        return "\n".join(lines)

    def format_all(self) -> str:
        sections = []
        for domain in self.data:
            sections.append(self.format_domain(domain))
        return "\n\n---\n\n".join(sections)
