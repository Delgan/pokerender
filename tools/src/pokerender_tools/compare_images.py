"""Compare files or folders byte-wise or by decoded image pixels."""

import hashlib
from fractions import Fraction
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


def _has_file_under(path: Path) -> bool:
    """Return whether *path* contains at least one direct file."""
    return path.is_file() or (path.is_dir() and any(file.is_file() for file in path.iterdir()))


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

    def should_compare(relative: Path, path: Path, other: Path) -> bool:
        if not is_shared(relative) or not path.is_file():
            return is_shared(relative)
        # An empty directory on one side is allowed to represent an intentionally
        # omitted image set. Do not report the files on the other side as missing.
        return _has_file_under(other / relative.parent)

    return (
        {
            relative: path
            for relative, path in first_files.items()
            if should_compare(relative, path, second)
        },
        {
            relative: path
            for relative, path in second_files.items()
            if should_compare(relative, path, first)
        },
    )


def _low_bit_grayscale_transparency(image: Image.Image) -> int | None:
    """Return the 8-bit transparency key Pillow fails to scale for low-bit grayscale ONGs."""
    transparency = image.info.get("transparency")
    if image.format != "PNG" or image.mode != "L" or not isinstance(transparency, int):
        return None

    tiles = getattr(image, "tile", ())
    rawmode = tiles[0].args if tiles else None
    if rawmode not in {"L;2", "L;4"}:
        return None

    bit_depth = int(rawmode.removeprefix("L;"))
    return transparency * 255 // ((1 << bit_depth) - 1)


def _visible_rgba(image: Image.Image) -> bytes:
    """Return RGBA pixels with RGB data normalized for transparent pixels."""
    transparent_gray = _low_bit_grayscale_transparency(image)
    rgba = image.convert("RGBA")
    try:
        data = bytearray(rgba.tobytes())
    finally:
        rgba.close()

    for offset in range(0, len(data), 4):
        if data[offset + 3] == 0 or data[offset] == transparent_gray:
            data[offset : offset + 4] = b"\0\0\0\0"
    return bytes(data)


def _visual_digest(path: Path) -> bytes:
    """Return a digest of the decoded visible RGBA pixels in an image."""
    with Image.open(path) as image:
        payload = (
            image.width.to_bytes(4, "big") + image.height.to_bytes(4, "big") + _visible_rgba(image)
        )
    return hashlib.sha256(payload).digest()


def _animation_durations(path: Path) -> tuple[Fraction, ...] | None:
    """Return decoded animation durations in milliseconds, if the image is animated."""
    with Image.open(path) as image:
        if not getattr(image, "is_animated", False):
            return None

        durations: list[Fraction] = []
        first_frame = 1 if image.info.get("default_image", False) else 0
        for frame in range(first_frame, getattr(image, "n_frames", 1)):
            image.seek(frame)
            duration = image.info.get("duration")
            if duration is None:
                raise ValueError(f"animated image has no duration for frame {frame}: {path}")
            durations.append(Fraction(str(duration)))
        return tuple(durations)


def _duration_difference(first: Path, second: Path) -> str | None:
    """Describe an animation-duration difference, if one exists."""
    try:
        first_durations = _animation_durations(first)
        second_durations = _animation_durations(second)
    except (OSError, ValueError):
        return None

    if first_durations == second_durations:
        return None
    if first_durations is None or second_durations is None:
        return "animation vs static image"
    if len(first_durations) != len(second_durations):
        return f"{len(first_durations)} frames vs {len(second_durations)} frames"

    for frame, (first_duration, second_duration) in enumerate(
        zip(first_durations, second_durations, strict=True)
    ):
        if first_duration != second_duration:
            return (
                f"duration at frame {frame}: {float(first_duration):g}ms vs "
                f"{float(second_duration):g}ms"
            )
    return "animation durations differ"


def _same(first: Path, second: Path, bytewise: bool) -> bool:
    """Return whether two files are equal under the selected comparison."""
    if bytewise:
        return first.read_bytes() == second.read_bytes()
    try:
        return (
            _visual_digest(first) == _visual_digest(second)
            and _duration_difference(first, second) is None
        )
    except (OSError, ValueError):
        return first.read_bytes() == second.read_bytes()


def _difference_details(first: Path, second: Path) -> str:
    """Return human-readable visual and animation differences."""
    differences: list[str] = []
    visual_difference = _visual_difference(first, second)
    if visual_difference is not None:
        differences.append(f"pixels: {visual_difference}")
    duration_difference = _duration_difference(first, second)
    if duration_difference is not None:
        differences.append(f"durations: {duration_difference}")
    return "; ".join(differences)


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
            if left.size != right.size:
                left_width, left_height = left.size
                right_width, right_height = right.size
                return f"{left_width}x{left_height} vs {right_width}x{right_height}"

            left_data = _visible_rgba(left)
            right_data = _visible_rgba(right)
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
                difference = _difference_details(first, second)
                details = f" ({difference})" if difference else ""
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
                difference = _difference_details(left, right)
                details = f" ({difference})" if difference else ""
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
