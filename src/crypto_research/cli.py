"""CLI interface for Crypto Research Agent."""

from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console

from crypto_research.agent import ResearchAgent
from crypto_research.config import get_config

app = typer.Typer(
    name="crypto-research",
    help="🔍 Autonomous AI agent for deep crypto project research",
    add_completion=False,
)
console = Console()


@app.command()
def research(
    project: str = typer.Argument(help="Project name or token symbol (e.g., 'Ethereum', 'AAVE')"),
    focus: Optional[str] = typer.Option(None, "--focus", "-f", help="Focus areas (comma-separated: defi,risk,tokenomics)"),
    output: str = typer.Option("markdown", "--output", "-o", help="Output format: markdown, json, terminal"),
    save: bool = typer.Option(False, "--save", "-s", help="Save report to file"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="Path to config.yaml"),
):
    """Research a crypto project."""
    config = get_config(config_path)
    agent = ResearchAgent(config)

    focus_list = focus.split(",") if focus else None

    console.print(f"[bold cyan]🔍 Researching: {project}[/]")
    if focus_list:
        console.print(f"[dim]Focus: {', '.join(focus_list)}[/]")

    result = asyncio.run(agent.research(project, focus=focus_list, output_format=output))

    if output == "terminal":
        # Already printed by formatter
        pass
    else:
        console.print(result["formatted"])

    if save:
        from crypto_research.outputs import OutputFormatter
        formatter = OutputFormatter(config)
        path = formatter.save(result["formatted"], project, fmt=output)
        console.print(f"\n[green]✅ Saved to: {path}[/]")


@app.command()
def compare(
    projects: str = typer.Argument(help="Comma-separated project names (e.g., 'Uniswap,SushiSwap,PancakeSwap')"),
    metrics: Optional[str] = typer.Option(None, "--metrics", "-m", help="Metrics to compare (comma-separated)"),
    output: str = typer.Option("markdown", "--output", "-o", help="Output format: markdown, json, terminal"),
    save: bool = typer.Option(False, "--save", "-s", help="Save report to file"),
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="Path to config.yaml"),
):
    """Compare multiple crypto projects."""
    config = get_config(config_path)
    agent = ResearchAgent(config)

    project_list = [p.strip() for p in projects.split(",")]
    metrics_list = [m.strip() for m in metrics.split(",")] if metrics else None

    console.print(f"[bold cyan]📊 Comparing: {', '.join(project_list)}[/]")

    result = asyncio.run(agent.compare(project_list, metrics=metrics_list, output_format=output))

    if output != "terminal":
        console.print(result["formatted"])

    if save:
        from crypto_research.outputs import OutputFormatter
        formatter = OutputFormatter(config)
        name = "_vs_".join(p.lower().replace(" ", "_") for p in project_list[:3])
        path = formatter.save(result["formatted"], name, fmt=output)
        console.print(f"\n[green]✅ Saved to: {path}[/]")


@app.command()
def list_reports(
    config_path: Optional[str] = typer.Option(None, "--config", "-c", help="Path to config.yaml"),
):
    """List saved research reports."""
    from pathlib import Path

    config = get_config(config_path)
    save_path = Path(config.output.save_path)

    if not save_path.exists():
        console.print("[yellow]No reports found.[/]")
        return

    reports = sorted(save_path.glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not reports:
        console.print("[yellow]No reports found.[/]")
        return

    console.print(f"[bold]📁 Saved Reports ({len(reports)}):[/]\n")
    for r in reports[:20]:
        size = r.stat().st_size
        console.print(f"  {r.name} ({size:,} bytes)")


@app.command()
def version():
    """Show version."""
    from crypto_research import __version__
    console.print(f"crypto-research-agent v{__version__}")


if __name__ == "__main__":
    app()
