"""
IFM Manager Dashboard - CLI Interface
Rich-based terminal dashboard for monitoring IFM microservices
"""
import asyncio
import sys
from datetime import datetime
from typing import Optional
import httpx

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich import box

# API Configuration
API_BASE_URL = "http://localhost:5691"

console = Console()


class DashboardClient:
    """Client for communicating with the dashboard API"""
    
    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=5.0)
    
    async def get_status(self) -> Optional[dict]:
        """Get system status from API"""
        try:
            response = await self.client.get(f"{self.base_url}/status")
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            console.print(f"[red]Error connecting to API: {e}[/red]")
            return None
        except Exception as e:
            console.print(f"[red]Unexpected error: {e}[/red]")
            return None
    
    async def restart_service(self, container_name: str) -> bool:
        """Restart a service"""
        try:
            response = await self.client.post(f"{self.base_url}/services/{container_name}/restart")
            response.raise_for_status()
            return True
        except Exception as e:
            console.print(f"[red]Error restarting service: {e}[/red]")
            return False
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()


def get_status_emoji(status: str, health: str) -> str:
    """Get emoji for service status"""
    if status != "running":
        return "⭕"  # Stopped
    
    if health == "healthy" or health == "none":
        return "✅"  # Healthy
    elif health == "starting":
        return "🟡"  # Starting
    elif health == "unhealthy":
        return "❌"  # Unhealthy
    else:
        return "❓"  # Unknown


def get_status_color(status: str, health: str) -> str:
    """Get color for service status"""
    if status != "running":
        return "dim"
    
    if health == "healthy" or (health == "none" and status == "running"):
        return "green"
    elif health == "starting":
        return "yellow"
    elif health == "unhealthy":
        return "red"
    else:
        return "white"


def create_services_table(services: list) -> Table:
    """Create a table displaying all services"""
    table = Table(
        title="🐳 IFM Microservices Status",
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="blue"
    )
    
    table.add_column("Status", justify="center", width=6)
    table.add_column("Service", style="bold", width=20)
    table.add_column("Container", style="dim", width=22)
    table.add_column("Health", justify="center", width=12)
    table.add_column("Uptime", justify="right", width=15)
    table.add_column("Ports", width=20)
    table.add_column("Restarts", justify="center", width=8)
    
    # Group services by type
    infrastructure = ["postgres", "redis"]
    
    # Add infrastructure services
    for service in services:
        if service["name"] in infrastructure:
            status = service["status"]
            health = service["health"]
            color = get_status_color(status, health)
            emoji = get_status_emoji(status, health)
            
            health_display = health.upper() if health != "none" else "N/A"
            
            table.add_row(
                emoji,
                Text(service["name"], style=color),
                Text(service["container_name"], style="dim"),
                Text(health_display, style=color),
                service["uptime"] or "N/A",
                ", ".join(service["ports"][:2]) if service["ports"] else "N/A",
                str(service["restart_count"])
            )
    
    # Add separator
    table.add_row("", "", "", "", "", "", "", end_section=True)
    
    # Add microservices
    for service in services:
        if service["name"] not in infrastructure:
            status = service["status"]
            health = service["health"]
            color = get_status_color(status, health)
            emoji = get_status_emoji(status, health)
            
            health_display = health.upper() if health != "none" else "N/A"
            
            table.add_row(
                emoji,
                Text(service["name"], style=color),
                Text(service["container_name"], style="dim"),
                Text(health_display, style=color),
                service["uptime"] or "N/A",
                ", ".join(service["ports"][:2]) if service["ports"] else "N/A",
                str(service["restart_count"])
            )
    
    return table


def create_summary_panel(data: dict) -> Panel:
    """Create summary panel with overall stats"""
    healthy = data["healthy_count"]
    unhealthy = data["unhealthy_count"]
    stopped = data["stopped_count"]
    total = len(data["services"])
    
    summary_text = Text()
    summary_text.append("Total Services: ", style="bold")
    summary_text.append(f"{total}\n", style="bold white")
    
    summary_text.append("✅ Healthy: ", style="bold green")
    summary_text.append(f"{healthy}  ", style="green")
    
    summary_text.append("❌ Unhealthy: ", style="bold red")
    summary_text.append(f"{unhealthy}  ", style="red")
    
    summary_text.append("⭕ Stopped: ", style="bold dim")
    summary_text.append(f"{stopped}", style="dim")
    
    return Panel(
        Align.center(summary_text),
        title="📊 Summary",
        border_style="cyan",
        box=box.ROUNDED
    )


def create_header() -> Panel:
    """Create dashboard header"""
    header_text = Text()
    header_text.append("IFM Manager Dashboard", style="bold cyan")
    header_text.append("\n")
    header_text.append(f"Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", style="dim")
    
    return Panel(
        Align.center(header_text),
        style="cyan",
        box=box.DOUBLE
    )


def create_footer() -> Panel:
    """Create dashboard footer"""
    footer_text = Text()
    footer_text.append("Press ", style="dim")
    footer_text.append("Ctrl+C", style="bold yellow")
    footer_text.append(" to exit  |  Auto-refresh: ", style="dim")
    footer_text.append("2s", style="bold green")
    
    return Panel(
        Align.center(footer_text),
        style="dim",
        box=box.ROUNDED
    )


def create_dashboard_layout(data: Optional[dict]) -> Layout:
    """Create the complete dashboard layout"""
    layout = Layout()
    
    layout.split_column(
        Layout(name="header", size=5),
        Layout(name="body"),
        Layout(name="footer", size=3)
    )
    
    layout["header"].update(create_header())
    layout["footer"].update(create_footer())
    
    if data:
        body_layout = Layout()
        body_layout.split_column(
            Layout(name="summary", size=5),
            Layout(name="services")
        )
        
        body_layout["summary"].update(create_summary_panel(data))
        body_layout["services"].update(create_services_table(data["services"]))
        
        layout["body"].update(body_layout)
    else:
        error_panel = Panel(
            Align.center(Text("⚠️  Unable to connect to API\nMake sure the backend is running on port 5691", style="bold red")),
            title="Error",
            border_style="red"
        )
        layout["body"].update(error_panel)
    
    return layout


async def run_dashboard():
    """Run the live dashboard"""
    client = DashboardClient()
    
    try:
        with Live(create_dashboard_layout(None), refresh_per_second=1, screen=True) as live:
            while True:
                data = await client.get_status()
                live.update(create_dashboard_layout(data))
                await asyncio.sleep(2)
    except KeyboardInterrupt:
        console.print("\n[yellow]Dashboard stopped by user[/yellow]")
    finally:
        await client.close()


def main():
    """Main entry point"""
    console.print("[cyan]Starting IFM Manager Dashboard...[/cyan]\n")
    
    # Check if API is accessible
    try:
        import httpx
        response = httpx.get(f"{API_BASE_URL}/health", timeout=2.0)
        if response.status_code != 200:
            console.print(f"[red]API health check failed. Make sure the backend is running.[/red]")
            console.print(f"[yellow]Start it with: python backend/api.py[/yellow]")
            sys.exit(1)
    except Exception:
        console.print(f"[red]Cannot connect to API at {API_BASE_URL}[/red]")
        console.print(f"[yellow]Start it with: python backend/api.py[/yellow]")
        sys.exit(1)
    
    # Run the dashboard
    try:
        asyncio.run(run_dashboard())
    except Exception as e:
        console.print(f"[red]Error running dashboard: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()
