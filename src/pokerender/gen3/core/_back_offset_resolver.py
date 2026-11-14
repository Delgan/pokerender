import re
from pathlib import Path


def resolve_back_sprite_offset(source: Path, species_stem: str) -> int:
    """Return the vertical offset to apply to a sprite by reading game code."""
    coordinates_path = source / "src" / "data" / "pokemon_graphics" / "back_pic_coordinates.h"
    pattern = (
        rf"\[SPECIES_{re.escape(species_stem)}\]\s*=\s*\{{\s*"
        r"\.size\s*=\s*MON_COORDS_SIZE\(\d+,\s*\d+\),\s*"
        r"\.y_offset\s*=\s*(\d+),?\s*\}"
    )

    search = re.search(pattern, coordinates_path.read_text())
    assert search
    return int(search.group(1))


def resolve_back_sprite_offset_with_extra_steps(source: Path, species_stem: str) -> int:
    """Return the vertical offset to apply to a sprite by decoding game code."""
    table_data = (source / "data" / "graphics" / "pokemon" / "back_pic_table.inc").read_text()
    coords_data = (source / "data" / "graphics" / "pokemon" / "back_pic_coords.inc").read_text()

    table = re.findall(r"^\s*obj_tiles\s+\w+,\s*0x[\da-fA-F]+,\s*(SPECIES_\w+)", table_data, re.M)
    coords = re.findall(r"^\s*\.byte\s+\d+,\s*(\d+),\s*\d+,\s*\d+", coords_data, re.M)

    index = next(i for i, name in enumerate(table) if name == f"SPECIES_{species_stem}")

    return int(coords[index])
