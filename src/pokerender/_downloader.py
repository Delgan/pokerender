"""Download and cache source archives."""

import logging
import shutil
from pathlib import Path
from typing import cast

import pooch
from pooch.typing import Downloader
from rich import filesize
from rich.progress import Progress, TaskID


class _PoochProgressBar:
    """Adapt a Rich task to Pooch's progress-bar protocol."""

    def __init__(self, progress: Progress, description: str):
        self.progress = progress
        self.description = description
        self.task_id: TaskID | None = None
        self.total = 0
        self.completed = 0
        self.finalizing = False

    def update(self, completed: int) -> None:
        if self.task_id is None:
            self.task_id = self.progress.add_task(
                f"Downloading [bold]{self.description}[/bold]",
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
) -> Path:
    """Download and extract an archive at ``url`` into the shared cache."""
    root = cache_path()
    logger = pooch.get_logger()
    previous_level = logger.level
    progress_bar = _PoochProgressBar(progress, description)
    downloader = pooch.HTTPDownloader(progressbar=progress_bar)

    logger.setLevel(logging.WARNING)
    try:
        pooch.retrieve(
            url=url,
            known_hash=known_hash,
            fname=archive_name,
            path=root,
            processor=pooch.Untar(extract_dir=extract_dir),
            downloader=cast(Downloader, downloader),
        )
    finally:
        logger.setLevel(previous_level)

    return root / extract_dir
