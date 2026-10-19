"""Rich progress display shared by source downloads and rendering."""

from typing import override

from rich.console import Console
from rich.progress import (
    BarColumn,
    Column,
    Progress,
    ProgressBar,
    ProgressColumn,
    Task,
    TextColumn,
    TimeElapsedColumn,
)
from rich.text import Text


class FailureAwareBarColumn(BarColumn):
    """Render failed progress tasks as static red bars."""

    @override
    def render(self, task: Task) -> ProgressBar:
        if not task.fields.get("failed"):
            return super().render(task)
        return ProgressBar(
            total=max(0, task.total) if task.total is not None else None,
            completed=max(0, task.completed),
            width=None if self.bar_width is None else max(1, self.bar_width),
            pulse=False,
            animation_time=task.get_time(),
            style="red",
            complete_style="red",
            finished_style="red",
            pulse_style="red",
        )


class CyanTimeElapsedColumn(TimeElapsedColumn):
    @override
    def render(self, task: Task) -> Text:
        text = super().render(task)
        text.stylize("blue")
        return text


class ProgressInfoColumn(ProgressColumn):
    """Display downloaded size or completed/total task counts."""

    def __init__(self) -> None:
        super().__init__(table_column=Column(width=12, justify="right"))

    @override
    def render(self, task: Task) -> Text:
        if task.fields.get("kind") == "download":
            value = task.fields["downloaded"]
        elif task.total is not None:
            value = f"{int(task.completed)}/{int(task.total)}"
        else:
            value = ""
        return Text(value, justify="right")


def create_progress(console: Console) -> Progress:
    """Create the shared progress display."""
    return Progress(
        TextColumn("{task.description}", table_column=Column(width=44)),
        FailureAwareBarColumn(),
        ProgressInfoColumn(),
        CyanTimeElapsedColumn(),
        TextColumn("{task.fields[status]}", table_column=Column(width=7)),
        console=console,
    )
