import uuid
from datetime import datetime, date
from typing import Optional, List
from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn

console = Console()


def generate_id() -> str:
    return str(uuid.uuid4())[:8]


def parse_date(date_str: str) -> Optional[str]:
    if not date_str:
        return None
    for fmt in ["%Y-%m-%d", "%Y/%m/%d", "%m-%d", "%m/%d"]:
        try:
            if fmt in ["%m-%d", "%m/%d"]:
                parsed = datetime.strptime(date_str, fmt)
                parsed = parsed.replace(year=datetime.now().year)
            else:
                parsed = datetime.strptime(date_str, fmt)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def format_date(date_str: str) -> str:
    if not date_str:
        return "-"
    try:
        d = datetime.strptime(date_str, "%Y-%m-%d")
        return d.strftime("%Y-%m-%d")
    except ValueError:
        return date_str


def is_overdue(due_date: str) -> bool:
    if not due_date:
        return False
    try:
        due = datetime.strptime(due_date, "%Y-%m-%d").date()
        return due < date.today()
    except ValueError:
        return False


def get_priority_color(priority: str) -> str:
    colors = {
        "high": "red",
        "medium": "yellow",
        "low": "green",
        "urgent": "magenta"
    }
    return colors.get(priority.lower(), "white")


def get_status_color(status: str) -> str:
    colors = {
        "todo": "dim",
        "doing": "blue",
        "review": "cyan",
        "done": "green",
        "blocked": "red"
    }
    return colors.get(status.lower(), "white")


def print_table(headers: List[str], rows: List[List], title: Optional[str] = None):
    table = Table(show_header=True, header_style="bold blue", title=title)
    for header in headers:
        table.add_column(header)
    for row in rows:
        table.add_row(*[str(cell) for cell in row])
    console.print(table)


def print_panel(content: str, title: Optional[str] = None, style: str = "blue"):
    console.print(Panel(content, title=title, border_style=style))


def print_success(message: str):
    console.print(f"[green][OK][/green] {message}")


def print_error(message: str):
    console.print(f"[red][X][/red] {message}")


def print_warning(message: str):
    console.print(f"[yellow][!][/yellow] {message}")


def print_info(message: str):
    console.print(f"[blue][i][/blue] {message}")


def progress_bar(total: int, completed: int, description: str = ""):
    progress = Progress(
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
    )
    with progress:
        task_id = progress.add_task(description, total=total)
        progress.update(task_id, completed=completed)
