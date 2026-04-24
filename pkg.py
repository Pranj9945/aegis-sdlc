"""Product Knowledge Graph — composite repository of product knowledge across the SDLC."""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

PKG_FILE = Path(__file__).parent / "aegis_data" / "pkg.json"

CATEGORIES = [
    "requirements",
    "design_decisions",
    "artifacts",
    "control_evidence",
    "approvals",
    "test_results",
    "incidents",
    "waivers",
]


class ProductKnowledgeGraph:
    """Evolving repository of product knowledge — requirements, decisions, evidence, and more."""

    def __init__(self):
        PKG_FILE.parent.mkdir(parents=True, exist_ok=True)
        if not PKG_FILE.exists():
            self._initialize()
        with open(PKG_FILE) as f:
            self.data = json.load(f)

    def _initialize(self):
        with open(PKG_FILE, "w") as f:
            json.dump({cat: [] for cat in CATEGORIES}, f, indent=2)

    def _save(self):
        with open(PKG_FILE, "w") as f:
            json.dump(self.data, f, indent=2)

    def add(self, category: str, item: dict) -> str:
        if category not in self.data:
            self.data[category] = []
        item = {
            "id": str(uuid.uuid4())[:8].upper(),
            "timestamp": datetime.now().isoformat(),
            **item,
        }
        self.data[category].append(item)
        self._save()
        return item["id"]

    def query(self, category: str, **filters) -> list:
        items = self.data.get(category, [])
        for key, value in filters.items():
            items = [i for i in items if str(i.get(key, "")).lower() == str(value).lower()]
        return items

    def get_recent(self, category: str, n: int = 10) -> list:
        return self.data.get(category, [])[-n:]

    def summary(self) -> dict:
        return {cat: len(items) for cat, items in self.data.items()}

    def format_summary(self) -> str:
        lines = ["## Product Knowledge Graph Summary"]
        for cat, count in self.summary().items():
            lines.append(f"- {cat.replace('_', ' ').title()}: {count} items")
        return "\n".join(lines)

    def format_recent(self, category: str, n: int = 5) -> str:
        items = self.get_recent(category, n)
        if not items:
            return f"No {category} recorded yet."
        lines = [f"## Recent {category.replace('_', ' ').title()}"]
        for item in reversed(items):
            title = item.get("title") or item.get("description") or item.get("summary") or "—"
            lines.append(f"\n[{item['id']}] {title}")
            lines.append(f"  Date: {item['timestamp'][:10]}")
            if "status" in item:
                lines.append(f"  Status: {item['status']}")
            if "domain" in item:
                lines.append(f"  Domain: {item['domain']}")
        return "\n".join(lines)
