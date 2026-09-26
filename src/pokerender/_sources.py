"""Resolve source repositories used by the game-version renderers."""

from dataclasses import dataclass
from pathlib import Path

from rich.progress import Progress

from ._downloader import download_archive


@dataclass(frozen=True, slots=True)
class SourceSpec:
    """Metadata for a renderer source repository."""

    name: str
    repository: str
    commit: str
    sha256: str


def resolve_source(spec: SourceSpec, progress: Progress) -> Path:
    """Return a local source checkout, downloading it when necessary."""
    source_name = f"{spec.name}-{spec.commit}-{spec.sha256}"
    archive_name = f"{source_name}.tar.gz"
    source_dir = download_archive(
        url=f"https://github.com/{spec.repository}/archive/{spec.commit}.tar.gz",
        known_hash=spec.sha256,
        archive_name=archive_name,
        extract_dir=source_name,
        progress=progress,
        description=spec.name,
    )
    roots = [path for path in source_dir.iterdir() if path.is_dir()]
    if len(roots) != 1:
        raise ValueError(f"could not identify extracted source root for {spec.name}")
    return roots[0]
