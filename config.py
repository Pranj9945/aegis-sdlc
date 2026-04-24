import os
from groq import Groq

MODEL = "llama-3.3-70b-versatile"
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

ACTORS = ["UX Researcher", "Business Analyst", "Architect", "Developer", "DevOps"]

DOMAINS = {
    "enterprise_architecture": {
        "name": "Enterprise Architecture",
        "agent_name": "EA Agent",
        "description": "Architecture patterns, integration design, system boundaries, tech stack decisions, ADRs",
    },
    "cybersecurity": {
        "name": "Cybersecurity",
        "agent_name": "Security Agent",
        "description": "Security controls, threat modeling, vulnerability assessment, secrets management, SAST/DAST",
    },
    "data_privacy": {
        "name": "Data & Privacy",
        "agent_name": "Data Agent",
        "description": "Data governance, GDPR/CCPA compliance, PII classification, data retention, consent",
    },
    "ux_design": {
        "name": "UX & Design",
        "agent_name": "UX Agent",
        "description": "Accessibility (WCAG), design system compliance, usability, responsive design",
    },
    "reliability_engineering": {
        "name": "Reliability Engineering",
        "agent_name": "SRE Agent",
        "description": "SLOs, reliability targets, runbooks, incident response, disaster recovery",
    },
    "compliance_audit": {
        "name": "Compliance & Audit",
        "agent_name": "Audit Agent",
        "description": "SOC 2, ISO 27001, change management, audit trails, waivers, risk register",
    },
}
