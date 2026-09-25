"""Generation 3 palette file parsing."""

from pathlib import Path


def read_jasc_palette(path: Path) -> tuple[tuple[int, int, int], ...]:
    """Read RGB colors from a JASC-PAL file."""
    lines = path.read_text(encoding="ascii").splitlines()
    if len(lines) < 3 or lines[:2] != ["JASC-PAL", "0100"]:
        raise ValueError(f"unsupported palette format: {path}")

    try:
        count = int(lines[2])
        colors = tuple(tuple(int(value) for value in line.split()) for line in lines[3 : 3 + count])
    except ValueError as error:
        raise ValueError(f"invalid palette: {path}") from error

    if len(colors) != count or any(
        len(color) != 3 or any(not 0 <= component <= 255 for component in color) for color in colors
    ):
        raise ValueError(f"invalid palette: {path}")
    return tuple((color[0], color[1], color[2]) for color in colors)
