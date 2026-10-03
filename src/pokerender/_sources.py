"""Resolve source repositories used by the game-version renderers."""

from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import assert_never

from rich.progress import Progress

from ._downloader import download_archive
from ._errors import SourceResolutionError


class Source(Enum):
    """Identities for source repositories used by renderer versions."""

    POKERED = auto()
    POKEYELLOW = auto()
    POKEGOLD = auto()
    POKEGOLD_SPACEWORLD = auto()
    POKESILVER_JP = auto()
    POKECRYSTAL = auto()
    POKERUBY = auto()
    POKEFIRERED = auto()
    POKEEMERALD = auto()

    @property
    def slug(self) -> str:
        """Return the source's canonical name."""
        return self.name.lower()


@dataclass(frozen=True, slots=True)
class _SourceSpec:
    """Metadata for a renderer source repository."""

    repository: str
    commit: str
    sha256: str


def _source_spec(source: Source) -> _SourceSpec:
    """Return repository metadata for a source."""
    match source:
        case Source.POKERED:
            return _SourceSpec(
                repository="pret/pokered",
                commit="a1a22aaf84d1675bcdbaeb194592379d586d838e",
                sha256="be0520c19c43ef2396e6e91ae7bdb46fd7e7b5ea3a76a5f285e2231c0f32ce3c",
            )
        case Source.POKEYELLOW:
            return _SourceSpec(
                repository="pret/pokeyellow",
                commit="e89ead154b9968aa50eed9328ff2b38b6c194382",
                sha256="2abfabd0f83420ce5d3f04d120729d2b3c4f5960ac23a89f1c66fd95477842ff",
            )
        case Source.POKEGOLD:
            return _SourceSpec(
                repository="pret/pokegold",
                commit="656583c939d30f920a316177311a502dd222b57c",
                sha256="dbed7124580157069b0b8c46756573beefffd61d1a5493759040900c17e7ba32",
            )
        case Source.POKEGOLD_SPACEWORLD:
            return _SourceSpec(
                repository="pret/pokegold-spaceworld",
                commit="29e349ae10601714b11c6cc4fc8a962356c2a5d3",
                sha256="d3ad9ab182985b7ba007cc4f1ede95668679d30f5881a8a801892cb6831c9067",
            )
        case Source.POKESILVER_JP:
            return _SourceSpec(
                repository="Narishma-gb/pokesilver",
                commit="edbe53978ef1777fc5c41019e17b7544070eab92",
                sha256="fb5e42fe0132bf259add0da673656b23bea70684811f284e5a0357ebeae0451a",
            )
        case Source.POKECRYSTAL:
            return _SourceSpec(
                repository="pret/pokecrystal",
                commit="7a7881d0d62e0ddbd82dcf10e7116807487ac651",
                sha256="e5fee6761305e73e10742482fc2a97a9c2162ce132d821babef72f5dd40a4798",
            )
        case Source.POKERUBY:
            return _SourceSpec(
                repository="pret/pokeruby",
                commit="63a8cbf0016b351a4e68f7036fa0b77e23d2f2c1",
                sha256="fb2bb0fd2947da6b045dee833c683067de4d058b0e07d89585c78e843e9506a4",
            )
        case Source.POKEFIRERED:
            return _SourceSpec(
                repository="pret/pokefirered",
                commit="c75f352304d529f6ba92d4f74b9cf8b5c3810788",
                sha256="72686d411c84e7c847b678ea88c0a0b76a9f4ef615b63b24938dc3cd77f42ecd",
            )
        case Source.POKEEMERALD:
            return _SourceSpec(
                repository="pret/pokeemerald",
                commit="5eff78649e7170a877b961ef0b3da13b81a16038",
                sha256="1a112b43069ce03571cf09dd3c7d368c2eaa05d04acc6275e4426d5fce98fe56",
            )
        case _:
            assert_never(source)


def resolve_source(source: Source, progress: Progress, *, show_cached: bool = False) -> Path:
    """Return a local source checkout, downloading it when necessary."""
    spec = _source_spec(source)
    source_name = f"{source.slug}-{spec.commit}-{spec.sha256}"
    archive_name = f"{source_name}.tar.gz"
    try:
        source_dir = download_archive(
            url=f"https://github.com/{spec.repository}/archive/{spec.commit}.tar.gz",
            known_hash=spec.sha256,
            archive_name=archive_name,
            extract_dir=source_name,
            progress=progress,
            description=spec.repository,
            show_cached=show_cached,
        )
        roots = [path for path in source_dir.iterdir() if path.is_dir()]
        if len(roots) != 1:
            raise ValueError(f"could not identify extracted source root for {source.slug}")
        return roots[0]
    except Exception as error:
        raise SourceResolutionError(spec.repository, str(error)) from error


def prefetch_all_sources(progress: Progress) -> list[SourceResolutionError]:
    """Download every game source and return any failures."""
    failures = []
    for source in Source:
        try:
            resolve_source(source, progress, show_cached=True)
        except SourceResolutionError as error:
            failures.append(error)
    return failures
