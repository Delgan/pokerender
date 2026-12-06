"""Resolve repositories and local ROMs used by the game-version renderers."""

import hashlib
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import assert_never

from rich.progress import Progress

from ._downloader import download_archive


class Source(Enum):
    """Identities for sources used by renderer versions."""

    # Repositories.
    POKERED = auto()
    POKEGREEN = auto()
    POKEYELLOW = auto()
    POKEGOLD = auto()
    POKEGOLD_SPACEWORLD = auto()
    POKESILVER_SPACEWORLD = auto()
    POKESILVER_JP = auto()
    POKECRYSTAL = auto()
    POKERUBY = auto()
    POKEFIRERED = auto()
    POKEEMERALD = auto()
    POKEHEARTGOLD = auto()
    POKEDIAMOND = auto()
    POKEPLATINUM = auto()
    POKESTADIUM = auto()

    # Roms.
    GOLD_SW99_GBC = auto()
    SILVER_SW99_GBC = auto()
    STADIUM_N64 = auto()


@dataclass(frozen=True, slots=True)
class _GithubRepo:
    """Metadata for a renderer source repository."""

    repository: str
    commit: str
    sha256: str


@dataclass(frozen=True, slots=True)
class _LocalRom:
    """Metadata for a renderer source ROM."""

    name: str
    sha256: str


class SourceResolutionError(RuntimeError):
    """A game source could not be resolved."""

    def __init__(self, source: Source, title: str, detail: str) -> None:
        self.source = source
        self.title = title
        self.detail = detail
        super().__init__(f"{title}: {detail}")


def _source_spec(source: Source) -> _GithubRepo | _LocalRom:
    """Return metadata for a source."""
    match source:
        case Source.POKERED:
            return _GithubRepo(
                repository="pret/pokered",
                commit="a1a22aaf84d1675bcdbaeb194592379d586d838e",
                sha256="be0520c19c43ef2396e6e91ae7bdb46fd7e7b5ea3a76a5f285e2231c0f32ce3c",
            )
        case Source.POKEGREEN:
            return _GithubRepo(
                repository="Narishma-gb/pokegreen",
                commit="953f41b34108621b2bf13c3b1e53abfc9c3e5aec",
                sha256="515272371509b3e50ad6f5a40ba5a61139bec04cef581c273eb76fc87936fd19",
            )
        case Source.POKEYELLOW:
            return _GithubRepo(
                repository="pret/pokeyellow",
                commit="e89ead154b9968aa50eed9328ff2b38b6c194382",
                sha256="2abfabd0f83420ce5d3f04d120729d2b3c4f5960ac23a89f1c66fd95477842ff",
            )
        case Source.POKEGOLD:
            return _GithubRepo(
                repository="pret/pokegold",
                commit="656583c939d30f920a316177311a502dd222b57c",
                sha256="dbed7124580157069b0b8c46756573beefffd61d1a5493759040900c17e7ba32",
            )
        case Source.POKEGOLD_SPACEWORLD:
            return _GithubRepo(
                repository="pret/pokegold-spaceworld",
                commit="29e349ae10601714b11c6cc4fc8a962356c2a5d3",
                sha256="d3ad9ab182985b7ba007cc4f1ede95668679d30f5881a8a801892cb6831c9067",
            )
        case Source.POKESILVER_SPACEWORLD:
            return _GithubRepo(
                repository="Narishma-gb/pokesilver",
                commit="d109e999d8cabaf6a946ac4d806c69b445228377",
                sha256="8722ea8dc0a9e1d65d4786a1d2f45f01f5cf559c10a5aca74a82f1b3b0a893dc",
            )
        case Source.POKESILVER_JP:
            return _GithubRepo(
                repository="Narishma-gb/pokesilver",
                commit="edbe53978ef1777fc5c41019e17b7544070eab92",
                sha256="fb5e42fe0132bf259add0da673656b23bea70684811f284e5a0357ebeae0451a",
            )
        case Source.POKECRYSTAL:
            return _GithubRepo(
                repository="pret/pokecrystal",
                commit="7a7881d0d62e0ddbd82dcf10e7116807487ac651",
                sha256="e5fee6761305e73e10742482fc2a97a9c2162ce132d821babef72f5dd40a4798",
            )
        case Source.POKERUBY:
            return _GithubRepo(
                repository="pret/pokeruby",
                commit="63a8cbf0016b351a4e68f7036fa0b77e23d2f2c1",
                sha256="fb2bb0fd2947da6b045dee833c683067de4d058b0e07d89585c78e843e9506a4",
            )
        case Source.POKEFIRERED:
            return _GithubRepo(
                repository="pret/pokefirered",
                commit="c75f352304d529f6ba92d4f74b9cf8b5c3810788",
                sha256="72686d411c84e7c847b678ea88c0a0b76a9f4ef615b63b24938dc3cd77f42ecd",
            )
        case Source.POKEEMERALD:
            return _GithubRepo(
                repository="pret/pokeemerald",
                commit="5eff78649e7170a877b961ef0b3da13b81a16038",
                sha256="1a112b43069ce03571cf09dd3c7d368c2eaa05d04acc6275e4426d5fce98fe56",
            )
        case Source.POKEHEARTGOLD:
            return _GithubRepo(
                repository="pret/pokeheartgold",
                commit="1bb969ba758933a0bc319bbf4017ea0a2ffda588",
                sha256="9a909032e823f5551e48a004dbf83952860f36b8799cece11499bb20bd11d86c",
            )
        case Source.POKEDIAMOND:
            return _GithubRepo(
                repository="pret/pokediamond",
                commit="b623abef1b4dfe204ca50aab42447ac00c134290",
                sha256="e6087b3c4ecdb91f521ff8f52c8c06bdd84c98b7f89bf93b583b0a1a657fb445",
            )
        case Source.POKEPLATINUM:
            return _GithubRepo(
                repository="pret/pokeplatinum",
                commit="79f40c44924565dc1e88a498db9728f633dabe01",
                sha256="06c45b00def99e14b30c96c27d04e372eabd709497e93d344c898c999dd29190",
            )
        case Source.POKESTADIUM:
            return _GithubRepo(
                repository="pret/pokestadium",
                commit="6995f32445e344c03f9b0c774eabcd157559f867",
                sha256="8c26e54da3519b49994139cc38fd2625190b61024f87b1452b17ba6af254b7e3",
            )
        case Source.GOLD_SW99_GBC:
            return _LocalRom(
                name="Pokémon Gold - Spaceworld 1999 Demo.GBC",
                sha256="0cf9f40e853734fc8764fd29686f1a4f4307a26fc2c3df099b743cf0424e89f2",
            )
        case Source.SILVER_SW99_GBC:
            return _LocalRom(
                name="Pokémon Silver - Spaceworld 1999 Demo.GBC",
                sha256="e82a2613519234d446527114220756709e0f701ff63fc90397fb854909254149",
            )
        case Source.STADIUM_N64:
            return _LocalRom(
                name="Pokemon Stadium (USA).z64",
                sha256="502f6082a6436012a8b61419435dec1388869a90ed870e87e2d7bee88f831519",
            )
        case _:
            assert_never(source)


def _resolve_github_repo(
    spec: _GithubRepo,
    source_path: Path | None,
    progress: Progress,
    show_cached: bool,
) -> Path:
    """Return a local checkout, downloading it when necessary."""
    if source_path is not None:
        if not source_path.is_dir():
            raise ValueError(f"source path is not a directory: {source_path}")
        return source_path

    repository_name = spec.repository.replace("/", "-").lower()
    source_name = f"{repository_name}-{spec.commit}-{spec.sha256}"
    archive_name = f"{source_name}.tar.gz"
    source_dir = download_archive(
        url=f"https://github.com/{spec.repository}/archive/{spec.commit}.tar.gz",
        known_hash=spec.sha256,
        archive_name=archive_name,
        extract_dir=source_name,
        progress=progress,
        description=f"{spec.repository}[not bold dim]@{spec.commit[:7]}[/not bold dim]",
        show_cached=show_cached,
    )
    roots = [path for path in source_dir.iterdir() if path.is_dir()]
    if len(roots) != 1:
        raise ValueError(f"could not identify extracted source root for {spec.repository}")
    return roots[0]


def _resolve_local_rom(spec: _LocalRom, source_path: Path | None) -> Path:
    """Verify and return a user-provided local ROM."""
    if source_path is None:
        raise ValueError(f"a local path to the ROM {spec.name!r} is required")
    if not source_path.is_file():
        raise ValueError(f"ROM path is not a file: {source_path}")
    with source_path.open("rb") as rom:
        actual_hash = hashlib.file_digest(rom, "sha256").hexdigest()
    if actual_hash != spec.sha256:
        raise ValueError(
            f"SHA-256 mismatch for {source_path}: expected {spec.sha256}, got {actual_hash}"
        )
    return source_path


def resolve_source(
    source: Source,
    progress: Progress,
    *,
    source_path: Path | None = None,
    show_cached: bool = False,
) -> Path:
    """Resolve a source, downloading repositories or verifying local ROMs."""
    spec = _source_spec(source)
    match spec:
        case _GithubRepo():
            try:
                return _resolve_github_repo(spec, source_path, progress, show_cached)
            except Exception as error:
                raise SourceResolutionError(source, spec.repository, str(error)) from error
        case _LocalRom():
            try:
                return _resolve_local_rom(spec, source_path)
            except Exception as error:
                raise SourceResolutionError(source, spec.name, str(error)) from error


def prefetch_all_sources(progress: Progress) -> list[SourceResolutionError]:
    """Download every remote game source and return any failures."""
    failures = []
    for source in Source:
        match _source_spec(source):
            case _LocalRom():
                continue
            case _GithubRepo():
                try:
                    resolve_source(source, progress, show_cached=True)
                except SourceResolutionError as error:
                    failures.append(error)
    return failures
