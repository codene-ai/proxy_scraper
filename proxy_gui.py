from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.prompt import Prompt, Confirm
from rich import box
from rich.text import Text
import time
import sys
from proxy_rotator_auth import ProxyRotator

console = Console()

class ProxyGUI:
    def __init__(self):
        self.rotator = ProxyRotator()
        
    def clear_screen(self):
        console.clear()
        
    def show_header(self):
        header = Text()
        header.append("╔═══════════════════════════════════════════════════════════╗\n", style="bold cyan")
        header.append("║        ", style="bold cyan")
        header.append("PROXY ROTATOR", style="bold yellow")
        header.append(" - With Authentication         ║\n", style="bold cyan")
        header.append("╚═══════════════════════════════════════════════════════════╝", style="bold cyan")
        console.print(header)
        console.print()
        
    def show_main_menu(self):
        self.clear_screen()
        self.show_header()
        
        stats = self.rotator.get_stats()
        
        # Stats panel
        stats_table = Table(show_header=False, box=box.ROUNDED, border_style="green")
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="yellow")
        
        stats_table.add_row("Working Proxies", str(stats['working']))
        stats_table.add_row("  ├─ Authenticated", str(stats['authenticated']))
        stats_table.add_row("  └─ Free", str(stats['free']))
        stats_table.add_row("Total Requests Made", str(stats['total_requests']))
        stats_table.add_row("Successful Requests", str(stats['successful_requests']))
        
        console.print(Panel(stats_table, title="[bold green]Current Status[/bold green]", border_style="green"))
        console.print()
        
        # Menu options
        menu = Table(show_header=False, box=box.SIMPLE, border_style="blue")
        menu.add_column("Option", style="bold cyan", width=8)
        menu.add_column("Description", style="white")
        
        menu.add_row("[1]", "Add Authenticated Proxy")
        menu.add_row("[2]", "Load Auth Proxies from File")
        menu.add_row("[3]", "Scrape Free Proxies")
        menu.add_row("[4]", "View Proxy List")
        menu.add_row("[5]", "Test Single URL")
        menu.add_row("[6]", "Save Current Proxies")
        menu.add_row("[7]", "View Statistics")
        menu.add_row("[0]", "Exit")
        
        console.print(Panel(menu, title="[bold blue]Menu Options[/bold blue]", border_style="blue"))
        console.print()
        
    def add_authenticated_proxy(self):
        self.clear_screen()
        self.show_header()
        
        console.print("[bold cyan]Add Authenticated Proxy[/bold cyan]\n")
        
        host = Prompt.ask("Proxy Host/IP")
        port = Prompt.ask("Port", default="8080")
        username = Prompt.ask("Username")
        password = Prompt.ask("Password", password=True)
        
        self.rotator.add_authenticated_proxy(host, port, username, password)
        
        console.print(f"\n[green]✓[/green] Added proxy: {username}:***@{host}:{port}\n")
        
        if Confirm.ask("Add another?", default=False):
            self.add_authenticated_proxy()
        
    def load_auth_from_file(self):
        self.clear_screen()
        self.show_header()
        
        console.print("[bold yellow]Loading authenticated proxies from file...[/bold yellow]\n")
        
        filename = Prompt.ask("Filename", default="auth_proxies.json")
        
        success = self.rotator.load_authenticated_proxies_from_file(filename)
        
        if success:
            console.print(f"\n[green]✓[/green] Loaded authenticated proxies successfully\n")
        else:
            console.print(f"\n[red]✗[/red] Failed to load file\n")
            console.print("Make sure the file exists and has the correct format.\n")
        
        input("Press Enter to continue...")
        
    def scrape_free_proxies(self):
        self.clear_screen()
        self.show_header()
        
        console.print("[bold yellow]Scraping Free Proxies...[/bold yellow]\n")
        
        # Scraping phase
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            
            scrape_task = progress.add_task("[cyan]Scraping proxies...", total=4)
            
            def scrape_callback(current, total, source):
                progress.update(scrape_task, completed=current + 1, description=f"[cyan]Scraping from {source}...")
            
            self.rotator.scrape_free_proxies(progress_callback=scrape_callback)
            
        console.print(f"\n[green]✓[/green] Scraped {len(self.rotator.proxies)} proxies\n")
        time.sleep(1)
        
        # Validation phase
        console.print("[bold yellow]Validating proxies...[/bold yellow]\n")
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            console=console
        ) as progress:
            
            validate_task = progress.add_task("[cyan]Testing proxies...", total=len(self.rotator.proxies))
            
            def validate_callback(tested, total):
                progress.update(validate_task, completed=tested)
            
            self.rotator.validate_proxies(progress_callback=validate_callback)
        
        console.print(f"\n[green]✓[/green] Found {len(self.rotator.working_proxies)} working free proxies\n")
        
        input("Press Enter to continue...")
        
    def view_proxy_list(self):
        self.clear_screen()
        self.show_header()
        
        if not self.rotator.working_proxies:
            console.print("[red]No proxies available![/red]\n")
            input("Press Enter to continue...")
            return
        
        console.print(f"[bold cyan]Available Proxies ({len(self.rotator.working_proxies)} total)[/bold cyan]\n")
        
        table = Table(show_header=True, box=box.ROUNDED, border_style="cyan")
        table.add_column("#", style="dim", width=6)
        table.add_column("Address", style="green")
        table.add_column("Type", style="yellow")
        table.add_column("Auth", style="cyan")
        
        for i, proxy in enumerate(self.rotator.working_proxies[:50], 1):  # Show first 50
            proxy_type = "Premium" if proxy.get('username') else "Free"
            has_auth = "Yes" if proxy.get('username') else "No"
            
            table.add_row(
                str(i),
                proxy['address'],
                proxy_type,
                has_auth
            )
        
        console.print(table)
        
        if len(self.rotator.working_proxies) > 50:
            console.print(f"\n[dim]Showing first 50 of {len(self.rotator.working_proxies)} total proxies[/dim]")
        
        input("\nPress Enter to continue...")
    
    def test_single_url(self):
        self.clear_screen()
        self.show_header()
        
        if not self.rotator.working_proxies:
            console.print("[red]No proxies available![/red]\n")
            input("Press Enter to continue...")
            return
        
        console.print("[bold cyan]Test Single URL[/bold cyan]\n")
        
        url = Prompt.ask("Enter URL to test", default="http://httpbin.org/ip")
        
        console.print(f"\n[yellow]Testing {url}...[/yellow]\n")
        
        try:
            with console.status("[bold green]Making request...", spinner="dots"):
                response = self.rotator.make_request(url)
            
            console.print("[green]✓ Success![/green]\n")
            
            results = Table(show_header=False, box=box.ROUNDED, border_style="green")
            results.add_column("Field", style="cyan")
            results.add_column("Value", style="yellow")
            
            results.add_row("Status Code", str(response.status_code))
            results.add_row("Content Length", f"{len(response.content)} bytes")
            
            console.print(results)
            
            if Confirm.ask("\nShow response?", default=False):
                try:
                    console.print_json(response.text[:500])
                except:
                    console.print(response.text[:500])
            
        except Exception as e:
            console.print(f"[red]✗ Failed: {e}[/red]")
        
        input("\nPress Enter to continue...")
    
    def save_proxies_menu(self):
        self.clear_screen()
        self.show_header()
        
        if not self.rotator.working_proxies:
            console.print("[red]No proxies to save![/red]\n")
            input("Press Enter to continue...")
            return
        
        filename = Prompt.ask("Save as", default="working_proxies.json")
        
        self.rotator.save_proxies(filename)
        console.print(f"\n[green]✓[/green] Saved {len(self.rotator.working_proxies)} proxies to {filename}\n")
        
        input("Press Enter to continue...")
    
    def view_statistics(self):
        self.clear_screen()
        self.show_header()
        
        stats = self.rotator.get_stats()
        
        stats_table = Table(show_header=True, box=box.ROUNDED, border_style="cyan", title="[bold]Proxy Statistics[/bold]")
        stats_table.add_column("Metric", style="cyan")
        stats_table.add_column("Value", style="yellow", justify="right")
        
        stats_table.add_row("Working Proxies", str(stats['working']))
        stats_table.add_row("  ├─ Authenticated", str(stats['authenticated']))
        stats_table.add_row("  └─ Free", str(stats['free']))
        stats_table.add_row("", "")
        stats_table.add_row("Total Requests", str(stats['total_requests']))
        stats_table.add_row("Successful", str(stats['successful_requests']))
        stats_table.add_row("Failed", str(stats['failed_requests']))
        
        console.print(stats_table)
        
        input("\nPress Enter to continue...")
    
    def run(self):
        """Main application loop"""
        while True:
            self.show_main_menu()
            
            choice = Prompt.ask("Select option", choices=["0", "1", "2", "3", "4", "5", "6", "7"])
            
            if choice == "0":
                self.clear_screen()
                console.print("[bold green]Thank you for using Proxy Rotator![/bold green]")
                sys.exit(0)
            elif choice == "1":
                self.add_authenticated_proxy()
            elif choice == "2":
                self.load_auth_from_file()
            elif choice == "3":
                self.scrape_free_proxies()
            elif choice == "4":
                self.view_proxy_list()
            elif choice == "5":
                self.test_single_url()
            elif choice == "6":
                self.save_proxies_menu()
            elif choice == "7":
                self.view_statistics()


if __name__ == "__main__":
    try:
        gui = ProxyGUI()
        gui.run()
    except KeyboardInterrupt:
        console.print("\n\n[yellow]Exiting...[/yellow]")
        sys.exit(0)
