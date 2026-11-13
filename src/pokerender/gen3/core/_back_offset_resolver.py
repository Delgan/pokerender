import re
from pathlib import Path


def resolve_back_sprite_offset(source: Path, species_stem: str) -> int:
    coordinates_path = source / "src" / "data" / "pokemon_graphics" / "back_pic_coordinates.h"
    pattern = (
        rf"\[SPECIES_{re.escape(species_stem)}\]\s*=\s*\{{\s*"
        r"\.size\s*=\s*MON_COORDS_SIZE\(\d+,\s*\d+\),\s*"
        r"\.y_offset\s*=\s*(\d+),?\s*\}"
    )

    search = re.search(pattern, coordinates_path.read_text())
    assert search
    return int(search.group(1))
