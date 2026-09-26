"""Rich progress display shared by source downloads and rendering."""

from rich.progress import (
    BarColumn,
    Column,
    ProgressColumn,
    Task,
    TextColumn,
    TimeElapsedColumn,
)
from rich.text import Text


class ProgressInfoColumn(ProgressColumn):
    """Display downloaded size or completed/total task counts."""

    def __init__(self) -> None:
        super().__init__(table_column=Column(width=10, justify="right"))

    def render(self, task: Task) -> Text:
        if task.fields.get("kind") == "download":
            value = task.fields["downloaded"]
        elif task.total is not None:
            value = f"{int(task.completed)}/{int(task.total)}"
        else:
            value = ""
        return Text(value, justify="right")


def progress_columns() -> tuple[ProgressColumn, ...]:
    """Return the common progress columns."""
    return (
        TextColumn("{task.description}", table_column=Column(width=32)),
        BarColumn(),
        ProgressInfoColumn(),
        TimeElapsedColumn(),
        TextColumn("{task.fields[status]}", table_column=Column(width=5)),
    )
