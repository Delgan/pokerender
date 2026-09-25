"""Generation 2 palette file parsing."""

from pathlib import Path


def read_rgb555_palette(path: Path) -> tuple[tuple[int, int, int], ...]:
    """Read RGB555 colours from a Generation 2 palette file."""
    colors: list[tuple[int, int, int]] = []
    for line in path.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[0] == "RGB":
            colors.append(
                (
                    int(fields[1].rstrip(",")),
                    int(fields[2].rstrip(",")),
                    int(fields[3].rstrip(",")),
                )
            )

    if len(colors) != 2 or any(any(not 0 <= value <= 31 for value in color) for color in colors):
        raise ValueError(f"invalid RGB555 palette: {path}")
    return tuple(colors)
