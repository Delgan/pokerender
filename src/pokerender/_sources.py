"""Resolve source repositories used by the game-version renderers."""

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path

import pooch


@dataclass(frozen=True, slots=True)
class SourceSpec:
    """Metadata for a renderer source repository."""

    name: str
    repository: str
    commit: str
    sha256: str


def cache_path():
    """Return pokerender's Pooch cache directory."""
    return pooch.os_cache("pokerender")


def clear_cache():
    """Remove all downloaded pokerender sources."""
    try:
        shutil.rmtree(cache_path())
    except FileNotFoundError:
        pass


def resolve_source(spec: SourceSpec) -> Path:
    """Return a local source checkout, downloading it when necessary."""
    root = cache_path()

    source_name = f"{spec.name}-{spec.commit}-{spec.sha256}"
    archive_name = f"{source_name}.tar.gz"
    logger = pooch.get_logger()
    previous_level = logger.level
    logger.setLevel(logging.WARNING)
    try:
        pooch.retrieve(
            url=f"https://github.com/{spec.repository}/archive/{spec.commit}.tar.gz",
            known_hash=spec.sha256,
            fname=archive_name,
            path=root,
            processor=pooch.Untar(extract_dir=source_name),
        )
    finally:
        logger.setLevel(previous_level)
    source_dir = root / source_name
    roots = [path for path in source_dir.iterdir() if path.is_dir()]
    if len(roots) != 1:
        raise ValueError(f"could not identify extracted source root for {spec.name}")
    return roots[0]
