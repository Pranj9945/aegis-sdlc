#!/usr/bin/env python3
"""AEGIS SDLC — Multi-Agent Governance Platform CLI"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

if not os.environ.get("GROQ_API_KEY"):
    print("ERROR: GROQ_API_KEY environment variable not set.")
    print("  export GROQ_API_KEY=gsk_...")
    sys.exit(1)

from rich.prompt import Prompt, IntPrompt
from rich.panel import Panel
from rich.table import Table
from rich import box

from config import ACTORS, DOMAINS
from skg import StandardsKnowledgeGraph
from pkg import ProductKnowledgeGraph, CATEGORIES
from agents.product_agent import run_product_agent
from agents.domain_agents import call_domain_agent
from workflows.sdlc_gate import evaluate_all_gates, generate_readiness_report, get_current_stage
from ui.console import (
    console, banner, rule, domain_panel, pkg_table,
    sdlc_gate_table, approvals_table, spinner, step, warn, error, success,
)

skg = StandardsKnowledgeGraph()
pkg = ProductKnowledgeGraph()


# ---------------------------------------------------------------------------
# Menu helpers
# ---------------------------------------------------------------------------

def _pick_actor() -> str:
    console.print("\n[bold cyan]Select your role:[/bold cyan]")
    for i, a in enumerate(ACTORS, 1):
        console.print(f"  [cyan]{i}.[/cyan] {a}")
    while True:
        try:
            n = IntPrompt.ask("\nEnter number")
            if 1 <= n <= len(ACTORS):
                return ACTORS[n - 1]
        except (KeyboardInterrupt, EOFError):
            raise
        warn("Invalid choice — try again.")


def _pick_domain() -> str:
    keys = list(DOMAINS.keys())
    console.print("\n[bold cyan]Select governance domain:[/bold cyan]")
    for i, dk in enumerate(keys, 1):
        info = DOMAINS[dk]
        console.print(f"  [cyan]{i}.[/cyan] [white]{info['agent_name']}[/white]  [dim]{info['name']}[/dim]")
    while True:
        try:
            n = IntPrompt.ask("\nEnter number")
            if 1 <= n <= len(keys):
                return keys[n - 1]
        except (KeyboardInterrupt, EOFError):
            raise
        warn("Invalid choice — try again.")


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def _cmd_session():
    """Full governance session via the Product Agent."""
    actor = _pick_actor()
    console.print(f"\n[dim]Session started for[/dim] [bold]{actor}[/bold]. Type [dim]'exit'[/dim] to end.\n")
    while True:
        try:
            query = Prompt.ask(f"[bold cyan][{actor}][/bold cyan]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            break
        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            break
        run_product_agent(actor=actor, query=query)


def _cmd_direct_domain():
    """Direct interaction with a chosen Domain Agent (no Product Agent orchestration)."""
    actor = _pick_actor()
    domain_key = _pick_domain()
    domain_info = DOMAINS[domain_key]
    console.print(
        f"\n[dim]Direct channel:[/dim] [bold]{domain_info['agent_name']}[/bold]  "
        f"[dim]·[/dim]  Actor: [bold]{actor}[/bold]"
    )
    console.print("[dim]Type 'exit' to return to menu.\n[/dim]")
    while True:
        try:
            query = Prompt.ask(
                f"[cyan][{actor} → {domain_info['agent_name']}][/cyan]"
            ).strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            break
        if not query:
            continue
        if query.lower() in ("exit", "quit", "q"):
            break
        with spinner(f"Consulting {domain_info['agent_name']}…"):
            text, risk = call_domain_agent(
                domain_key=domain_key,
                query=query,
                actor=actor,
            )
        domain_panel(domain_info["name"], domain_info["agent_name"], text, risk)


def _cmd_gate_check():
    """Evaluate all SDLC pipeline gates against current PKG state."""
    rule("SDLC Gate Evaluation", style="cyan")
    pkg_data = pkg.data
    with spinner("Evaluating gates…"):
        gates = evaluate_all_gates(pkg_data)
    current = get_current_stage(gates)
    console.print(f"\n  [dim]Current stage:[/dim] [bold cyan]{current}[/bold cyan]\n")
    sdlc_gate_table(gates)
    console.print()


def _cmd_readiness_report():
    """Generate an LLM-powered production readiness report."""
    rule("Production Readiness Report", style="cyan")
    pkg_data = pkg.data
    with spinner("Generating readiness report…"):
        report = generate_readiness_report(pkg_data)
    console.print(Panel(
        report.strip(),
        title="[bold green]Production Readiness Report[/bold green]",
        border_style="green",
        padding=(1, 2),
    ))
    console.print()


def _cmd_dashboard():
    """Governance dashboard — PKG summary, gate status, pending approvals."""
    rule("Governance Dashboard", style="cyan")

    # PKG summary
    pkg_table(pkg.summary())
    console.print()

    # Gate status
    with spinner("Evaluating gates…"):
        gates = evaluate_all_gates(pkg.data)
    current = get_current_stage(gates)
    console.print(f"  [dim]Current SDLC stage:[/dim] [bold cyan]{current}[/bold cyan]\n")
    sdlc_gate_table(gates)
    console.print()

    # Pending approvals
    pending = [a for a in pkg.get_recent("approvals", 20) if a.get("status") == "pending"]
    approvals_table(pending)


def _cmd_pkg_detail():
    """Browse PKG by category."""
    rule("Product Knowledge Graph — Detail", style="cyan")
    console.print("\n[bold cyan]Select category:[/bold cyan]")
    for i, cat in enumerate(CATEGORIES, 1):
        count = len(pkg.data.get(cat, []))
        console.print(f"  [cyan]{i}.[/cyan] {cat.replace('_', ' ').title()}  [dim]({count} items)[/dim]")
    try:
        n = IntPrompt.ask("\nEnter number")
        if 1 <= n <= len(CATEGORIES):
            cat = CATEGORIES[n - 1]
            items = pkg.get_recent(cat, 10)
            if not items:
                console.print(f"  [dim]No {cat} recorded yet.[/dim]\n")
                return
            t = Table(title=cat.replace("_", " ").title(), box=box.SIMPLE_HEAD, show_lines=True)
            t.add_column("ID", style="dim", no_wrap=True)
            t.add_column("Title / Summary", style="white")
            t.add_column("Status", style="cyan")
            t.add_column("Date", style="dim")
            for item in reversed(items):
                title = item.get("title") or item.get("evidence_summary") or item.get("description") or "—"
                t.add_row(
                    item.get("id", ""),
                    title[:80],
                    item.get("status", "—"),
                    item.get("timestamp", "")[:10],
                )
            console.print()
            console.print(t)
    except (KeyboardInterrupt, EOFError):
        pass
    console.print()


def _cmd_skg():
    """Browse Standards Knowledge Graph by domain."""
    rule("Standards Knowledge Graph", style="cyan")
    domain_key = _pick_domain()
    console.print()
    console.print(Panel(
        skg.format_domain(domain_key).strip(),
        title=f"[bold cyan]{DOMAINS[domain_key]['agent_name']}[/bold cyan]  [dim]{DOMAINS[domain_key]['name']}[/dim]",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

_MENU = [
    ("Governance session", "Full Product Agent orchestration across all domains", _cmd_session),
    ("Consult domain agent", "Direct single-domain governance query", _cmd_direct_domain),
    ("SDLC gate check", "Evaluate pipeline gates against PKG evidence", _cmd_gate_check),
    ("Production readiness", "AI-generated readiness report from PKG state", _cmd_readiness_report),
    ("Dashboard", "PKG summary, gate status, pending approvals", _cmd_dashboard),
    ("PKG detail", "Browse Product Knowledge Graph by category", _cmd_pkg_detail),
    ("Standards (SKG)", "Browse governance standards by domain", _cmd_skg),
    ("Exit", "", None),
]


def main():
    banner()

    while True:
        console.print("[bold cyan]Main Menu[/bold cyan]\n")
        for i, (label, desc, _) in enumerate(_MENU, 1):
            if desc:
                console.print(f"  [cyan]{i}.[/cyan] [white]{label}[/white]  [dim]{desc}[/dim]")
            else:
                console.print(f"  [cyan]{i}.[/cyan] [white]{label}[/white]")
        console.print()

        try:
            choice = Prompt.ask("[bold]Enter number[/bold]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(_MENU):
                _, _, fn = _MENU[idx]
                if fn is None:
                    console.print("\n[dim]Goodbye.[/dim]")
                    break
                console.print()
                fn()
            else:
                warn("Invalid choice — try again.")
        except ValueError:
            warn("Invalid choice — try again.")
        except KeyboardInterrupt:
            console.print()


if __name__ == "__main__":
    main()
