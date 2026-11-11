"""Convert PNG images to GIF files in place."""

import os
import tempfile
from pathlib import Path

import click
from PIL import Image


def _png_files(paths: tuple[Path, ...]) -> list[Path]:
    """Expand input paths into a deduplicated list of PNG files."""
    files: list[Path] = []
    seen: set[Path] = set()
    for path in paths:
        if path.is_dir():
            candidates = sorted(path.rglob("*"))
            candidates = [candidate for candidate in candidates if candidate.is_file()]
        elif path.is_file():
            candidates = [path]
        else:
            raise click.ClickException(f"input is not a file or directory: {path}")

        for candidate in candidates:
            if candidate.suffix.lower() != ".png":
                if candidate == path:
                    raise click.ClickException(f"input is not a PNG image: {candidate}")
                continue
            resolved = candidate.resolve()
            if resolved not in seen:
                files.append(candidate)
                seen.add(resolved)

    if not files:
        raise click.ClickException("no PNG images found")
    return files


def _convert(source: Path, destination: Path) -> None:
    """Encode one PNG or APNG as a GIF at the destination path."""
    with Image.open(source) as image:
        frames: list[Image.Image] = []
        durations: list[int] = []
        first_frame = 1 if image.info.get("default_image", False) else 0
        for frame_number in range(first_frame, getattr(image, "n_frames", 1)):
            image.seek(frame_number)
            frames.append(image.convert("RGBA"))
            # GIF stores delays in centiseconds; round to the nearest 10 ms.
            duration = image.info.get("duration", 100)
            durations.append(int((duration + 5) / 10) * 10)
        loop = image.info.get("loop", 0)

    frames[0].save(
        destination,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=loop,
        disposal=2,
        optimize=False,
    )


def png_to_gif(paths: tuple[Path, ...], *, yes: bool = False) -> None:
    """Convert PNG files to sibling GIFs and remove the original files."""
    files = _png_files(paths)
    destinations = [path.with_suffix(".gif") for path in files]
    if len(set(destinations)) != len(destinations):
        raise click.ClickException("multiple PNG files would produce the same GIF path")
    for destination in destinations:
        if destination.exists():
            raise click.ClickException(f"GIF destination already exists: {destination}")

    if not yes:
        click.confirm(
            f"Convert {len(files)} PNG image(s) to GIF and replace the originals?", abort=True
        )

    staged: list[tuple[Path, Path]] = []
    try:
        for source, destination in zip(files, destinations, strict=True):
            with tempfile.NamedTemporaryFile(
                dir=destination.parent, suffix=".gif", delete=False
            ) as temporary:
                temporary_path = Path(temporary.name)
            staged.append((temporary_path, destination))
            _convert(source, temporary_path)

        for temporary, destination in staged:
            os.replace(temporary, destination)
        for source in files:
            source.unlink()
    finally:
        for temporary, _ in staged:
            temporary.unlink(missing_ok=True)


@click.command(name="png-to-gif")
@click.argument("paths", nargs=-1, required=True, type=click.Path(exists=True, path_type=Path))
@click.option("-y", "--yes", is_flag=True, help="Skip the confirmation prompt.")
def command(paths: tuple[Path, ...], yes: bool) -> None:
    """Convert PNG files to GIF in place, optionally scanning directories."""
    png_to_gif(paths, yes=yes)
