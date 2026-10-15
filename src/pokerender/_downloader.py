"""Download and cache source archives."""

import logging
import shutil
from pathlib import Path
from typing import cast

import pooch
from pooch.typing import Action, Downloader
from rich import filesize
from rich.progress import Progress, TaskID


class _PoochProgressBar:
    """Adapt a Rich task to Pooch's progress-bar protocol."""

    def __init__(self, progress: Progress, description: str, show_cached: bool) -> None:
        self.progress = progress
        self.description = description
        self.show_cached = show_cached
        self.task_id: TaskID | None = None
        self.total = 0
        self.completed = 0
        self.finalizing = False
        self.download_succeeded = False
        if show_cached:
            self._start_task()

    def _start_task(self) -> None:
        if self.task_id is None:
            self.task_id = self.progress.add_task(
                f"Downloading [bold]{self.description}[/bold]",
                total=None,
                downloaded="0 B",
                kind="download",
                status="",
            )

    def update(self, completed: int) -> None:
        self._start_task()
        assert self.task_id is not None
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
        self.complete(self.completed)

    def complete(self, downloaded: int) -> None:
        """Mark the task complete, including when the archive was cached."""
        self.download_succeeded = True
        if self.task_id is None:
            return
        self.completed = downloaded
        self.progress.update(
            self.task_id,
            total=downloaded,
            completed=downloaded,
            downloaded=filesize.decimal(downloaded),
            status="[green]OK[/green]",
        )

    def fail(self) -> None:
        """Mark the download task as failed."""
        if self.download_succeeded:
            return
        self._start_task()
        assert self.task_id is not None
        total = max(self.total, self.completed, 1)
        self.progress.update(
            self.task_id,
            total=total,
            completed=total,
            failed=True,
            status="[red]ERROR[/red]",
        )


def cache_path() -> Path:
    """Return pokerender's Pooch cache directory."""
    return pooch.os_cache("pokerender")


def clear_cache() -> None:
    """Remove all downloaded pokerender sources."""
    try:
        shutil.rmtree(cache_path())
    except FileNotFoundError:
        pass


def download_archive(
    *,
    url: str,
    known_hash: str,
    archive_name: str,
    extract_dir: str,
    progress: Progress,
    description: str,
    show_cached: bool = False,
) -> Path:
    """Download and extract an archive at ``url`` into the shared cache."""
    root = cache_path()
    logger = pooch.get_logger()
    previous_level = logger.level
    progress_bar = _PoochProgressBar(progress, description, show_cached)
    downloader = pooch.HTTPDownloader(progressbar=progress_bar)

    def extract_archive(fname: str, action: Action, pooch_instance: pooch.Pooch | None) -> None:
        progress_bar.complete(Path(fname).stat().st_size)
        processor = pooch.Untar(extract_dir=extract_dir)
        processor(fname, action, pooch_instance)

    logger.setLevel(logging.WARNING)
    try:
        pooch.retrieve(
            url=url,
            known_hash=known_hash,
            fname=archive_name,
            path=root,
            processor=extract_archive,
            downloader=cast(Downloader, downloader),
        )
        progress_bar.complete((root / archive_name).stat().st_size)
    except Exception:
        progress_bar.fail()
        raise
    finally:
        logger.setLevel(previous_level)

    return root / extract_dir
