"""Rich terminal UI helpers for AEGIS SDLC."""
from contextlib import contextmanager

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table
from rich.text import Text
from rich.live import Live
from rich.spinner import Spinner

console = Console()

RISK_STYLE = {
    "critical": ("bold white on red",    "🔴"),
    "high":     ("bold red",             "🔴"),
    "medium":   ("bold yellow",          "🟡"),
    "low":      ("bold green",           "🟢"),
    "info":     ("bold cyan",            "🔵"),
    "passed":   ("bold green",           "✅"),
    "failed":   ("bold red",             "❌"),
    "pending":  ("bold yellow",          "⏳"),
}


def banner():
    console.print()
    console.print(Panel.fit(
        "[bold cyan]AEGIS SDLC[/bold cyan]  [dim]—[/dim]  [white]Multi-Agent Governance Platform[/white]\n"
        "[dim]Standards Knowledge Graphs · Actor Agents · Product Knowledge Graph · Human Governance[/dim]",
        border_style="cyan",
        padding=(1, 4),
    ))
    console.print()


def rule(title: str = "", style: str = "dim"):
    console.print(Rule(title, style=style))


def domain_panel(domain_name: str, agent_name: str, text: str, risk: str = "info"):
    style, icon = RISK_STYLE.get(risk, RISK_STYLE["info"])
    border = {"critical": "red", "high": "red", "medium": "yellow", "low": "green"}.get(risk, "cyan")
    console.print(Panel(
        text.strip(),
        title=f"[bold]{icon} {agent_name}[/bold]  [dim]{domain_name}[/dim]  [dim]Risk: {risk.upper()}[/dim]",
        border_style=border,
        padding=(1, 2),
    ))


def synthesis_panel(actor: str, text: str):
    console.print(Panel(
        text.strip(),
        title=f"[bold green]AEGIS Governance Summary[/bold green]  [dim]→ {actor}[/dim]",
        border_style="green",
        padding=(1, 2),
    ))


def internal_analysis_panel(findings: list[dict]):
    """Show a compact table of internal agent pre-analysis results."""
    t = Table(title="Internal Analysis", box=box.SIMPLE_HEAD, show_lines=True, border_style="dim")
    t.add_column("Domain", style="cyan", no_wrap=True)
    t.add_column("Risk", justify="center")
    t.add_column("Key Concerns", style="white")
    t.add_column("Controls", style="dim")
    for f in findings:
        risk = f.get("risk_level", "info")
        _, icon = RISK_STYLE.get(risk, RISK_STYLE["info"])
        style, _ = RISK_STYLE.get(risk, RISK_STYLE["info"])
        concerns = "\n".join(f"• {c}" for c in f.get("key_concerns", [])[:3])
        controls = ", ".join(f.get("relevant_controls", [])[:4])
        t.add_row(
            f.get("domain_name", ""),
            Text(f"{icon} {risk.upper()}", style=style),
            concerns,
            controls,
        )
    console.print(t)
    console.print()


def pkg_table(summary: dict):
    t = Table(title="Product Knowledge Graph", box=box.ROUNDED, border_style="blue")
    t.add_column("Category", style="cyan")
    t.add_column("Items", justify="right", style="bold white")
    for cat, count in summary.items():
        label = cat.replace("_", " ").title()
        style = "green" if count > 0 else "dim"
        t.add_row(label, Text(str(count), style=style))
    console.print(t)


def sdlc_gate_table(gates: list[dict]):
    t = Table(title="SDLC Pipeline Gates", box=box.ROUNDED, border_style="cyan", show_lines=True)
    t.add_column("Stage", style="bold white")
    t.add_column("Status", justify="center")
    t.add_column("Controls Met", justify="center")
    t.add_column("Blockers")
    for g in gates:
        status = g.get("status", "pending")
        _, icon = RISK_STYLE.get(status, RISK_STYLE["pending"])
        style, _ = RISK_STYLE.get(status, RISK_STYLE["pending"])
        met = f"{g.get('controls_met', 0)}/{g.get('controls_total', 0)}"
        blockers = "\n".join(f"• {b}" for b in g.get("blockers", [])[:3]) or "[dim]None[/dim]"
        t.add_row(g["stage"], Text(f"{icon} {status.upper()}", style=style), met, blockers)
    console.print(t)


def approvals_table(approvals: list[dict]):
    if not approvals:
        console.print("[dim]  No pending approvals.[/dim]\n")
        return
    t = Table(title="Pending Approvals", box=box.SIMPLE, border_style="yellow")
    t.add_column("ID", style="dim", no_wrap=True)
    t.add_column("Title", style="white")
    t.add_column("Type", style="cyan")
    t.add_column("Domain", style="dim")
    t.add_column("Date", style="dim")
    for a in approvals:
        if a.get("status") == "pending":
            t.add_row(
                a.get("id", ""),
                a.get("title", ""),
                a.get("approval_type", "").replace("_", " "),
                a.get("domain", ""),
                a.get("timestamp", "")[:10],
            )
    console.print(t)


@contextmanager
def spinner(message: str):
    with Live(Spinner("dots", text=f"[cyan]{message}[/cyan]"), refresh_per_second=10, console=console):
        yield


def step(label: str, detail: str = ""):
    if detail:
        console.print(f"  [cyan]▸[/cyan] [white]{label}[/white]  [dim]{detail}[/dim]")
    else:
        console.print(f"  [cyan]▸[/cyan] [white]{label}[/white]")


def pkg_update(message: str):
    console.print(f"  [green]✓[/green] [dim]{message}[/dim]")


def warn(message: str):
    console.print(f"  [yellow]⚠[/yellow] {message}")


def error(message: str):
    console.print(f"  [red]✗[/red] {message}")


def success(message: str):
    console.print(f"  [green]✓[/green] {message}")
