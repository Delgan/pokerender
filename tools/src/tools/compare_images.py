"""Compare files or folders byte-wise or by decoded image pixels."""

import hashlib
from pathlib import Path

import click
from PIL import Image
from rich.console import Console
from rich.text import Text


def _files(path: Path) -> dict[Path, Path]:
    """Return files below *path*, keyed by paths relative to it."""
    if path.is_file():
        return {Path(path.name): path}
    return {file.relative_to(path): file for file in path.rglob("*") if file.is_file()}


def _shared_folder_files(first: Path, second: Path) -> tuple[dict[Path, Path], dict[Path, Path]]:
    """Return files under folders that exist in both inputs."""
    first_files = _files(first)
    second_files = _files(second)
    first_directories = {path.relative_to(first) for path in first.rglob("*") if path.is_dir()}
    second_directories = {path.relative_to(second) for path in second.rglob("*") if path.is_dir()}
    shared_directories = first_directories & second_directories

    def is_shared(relative: Path) -> bool:
        return all(
            parent == Path(".") or parent in shared_directories for parent in relative.parents
        )

    return (
        {relative: path for relative, path in first_files.items() if is_shared(relative)},
        {relative: path for relative, path in second_files.items() if is_shared(relative)},
    )


def _visual_digest(path: Path) -> bytes:
    """Return a digest of the decoded RGBA pixels in an image."""
    with Image.open(path) as image:
        image.load()
        rgba = image.convert("RGBA")
        try:
            payload = (
                image.width.to_bytes(4, "big") + image.height.to_bytes(4, "big") + rgba.tobytes()
            )
        finally:
            rgba.close()
    return hashlib.sha256(payload).digest()


def _same(first: Path, second: Path, bytewise: bool) -> bool:
    """Return whether two files are equal under the selected comparison."""
    if bytewise:
        return first.read_bytes() == second.read_bytes()
    try:
        return _visual_digest(first) == _visual_digest(second)
    except (OSError, ValueError):
        return first.read_bytes() == second.read_bytes()


def _byte_difference(first: Path, second: Path) -> str:
    """Describe the encoded byte difference between two files."""
    left = first.read_bytes()
    right = second.read_bytes()
    if len(left) != len(right):
        return f"{len(left)}B vs {len(right)}B"

    first_difference = next(
        index
        for index, (left_byte, right_byte) in enumerate(zip(left, right, strict=True))
        if left_byte != right_byte
    )
    return f"{len(left)}B @ {first_difference}"


def _visual_difference(first: Path, second: Path) -> str | None:
    """Describe decoded pixel differences, when both files are images."""
    try:
        with Image.open(first) as left, Image.open(second) as right:
            left_rgba = left.convert("RGBA")
            right_rgba = right.convert("RGBA")
            try:
                if left_rgba.size != right_rgba.size:
                    left_width, left_height = left_rgba.size
                    right_width, right_height = right_rgba.size
                    return f"{left_width}x{left_height} vs {right_width}x{right_height}"

                left_data = left_rgba.tobytes()
                right_data = right_rgba.tobytes()
            finally:
                left_rgba.close()
                right_rgba.close()
    except (OSError, ValueError):
        return None

    pixel_count = len(left_data) // 4
    differing_pixels = sum(
        any(left_data[offset + channel] != right_data[offset + channel] for channel in range(4))
        for offset in range(0, len(left_data), 4)
    )
    difference_percentage = differing_pixels / pixel_count * 100
    return f"{difference_percentage:.1f}%"


@click.command(name="compare-images")
@click.argument("first", type=click.Path(exists=True, path_type=Path))
@click.argument("second", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--byte-wise",
    is_flag=True,
    help="Compare encoded file bytes instead of decoded image pixels.",
)
def command(first: Path, second: Path, byte_wise: bool) -> None:
    """Compare two images or folders and exit nonzero when they differ."""
    console = Console()

    if first.is_file() and second.is_file():
        if not _same(first, second, byte_wise):
            if byte_wise:
                details = f" ({_byte_difference(first, second)})"
            else:
                difference = _visual_difference(first, second)
                details = f" ({difference})" if difference is not None else ""
            console.print(
                Text.assemble(
                    ("different: ", "red"),
                    (str(first), "bold"),
                    (" vs ", "dim"),
                    (str(second), "bold"),
                    (details, "dim"),
                )
            )
            raise click.exceptions.Exit(1)
        console.print("[green]equal[/] (1 file compared)")
        return

    first_files, second_files = _shared_folder_files(first, second)
    different = False

    for relative in sorted(first_files.keys() | second_files.keys()):
        left = first_files.get(relative)
        right = second_files.get(relative)
        if left is None:
            console.print(
                Text.assemble(
                    ("only in ", "red"),
                    (str(second), "bold"),
                    (f": {relative}", "bold"),
                )
            )
            different = True
        elif right is None:
            console.print(
                Text.assemble(
                    ("only in ", "red"),
                    (str(first), "bold"),
                    (f": {relative}", "bold"),
                )
            )
            different = True
        elif not _same(left, right, byte_wise):
            if byte_wise:
                details = f" ({_byte_difference(left, right)})"
            else:
                difference = _visual_difference(left, right)
                details = f" ({difference})" if difference is not None else ""
            console.print(
                Text.assemble(
                    ("different: ", "red"),
                    (str(relative), "bold"),
                    (details, "dim"),
                )
            )
            different = True

    compared_files = len(first_files.keys() | second_files.keys())
    if compared_files == 0:
        raise click.ClickException("no files to compare")
    if different:
        raise click.exceptions.Exit(1)

    console.print(f"[green]equal[/] ({compared_files} files compared)")
