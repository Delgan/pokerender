"""Rich progress display shared by source downloads and rendering."""

from rich import filesize
from rich.progress import (
    BarColumn,
    Column,
    Progress,
    ProgressColumn,
    Task,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
)
from rich.text import Text


class _RichProgressBar:
    """Adapt a Rich task to Pooch's progress-bar protocol."""

    def __init__(self, progress: Progress, repository: str):
        self.progress = progress
        self.repository = repository
        self.task_id: TaskID | None = None
        self.total = 0
        self.completed = 0
        self.finalizing = False

    def update(self, completed: int) -> None:
        if self.task_id is None:
            self.task_id = self.progress.add_task(
                f"Downloading [bold]{self.repository}[/bold]",
                total=None,
                downloaded="0 B",
                kind="download",
                status="",
            )
        if self.finalizing:
            if completed:
                self.completed = completed
            self.finalizing = False
        else:
            self.completed += completed
        self.progress.update(
            self.task_id,
            total=self.total or None,
            completed=self.completed,
            downloaded=filesize.decimal(self.completed),
        )

    def reset(self) -> None:
        if self.task_id is not None:
            self.finalizing = True

    def close(self) -> None:
        if self.task_id is not None:
            self.progress.update(
                self.task_id,
                total=self.completed,
                completed=self.completed,
                downloaded=filesize.decimal(self.completed),
                status="[green]OK[/green]",
            )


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
