"""Resolve Generation 3 Pokémon icon palette paths."""

import re
from pathlib import Path


def format_pokemon_icon_comment_key(species: str, variant: str | None) -> str:
    """Format the comment key for a Ruby/Sapphire icon palette lookup."""
    aliases = {
        "nidoran-m": "Nidoran♂",
        "nidoran-f": "Nidoran♀",
        "farfetchd": "Farfetch'd",
        "mr-mime": "Mr. mime",
    }
    comment_key = aliases.get(species, species.title())
    if species == "unown":
        form = variant or "a"
        mark_suffix = " Mark" if form in {"exclamation", "question"} else ""
        comment_key = f"Unown {form.title()}{mark_suffix}"
    return comment_key


def resolve_pokemon_icon_palette_path_by_comment(source: Path, comment_name: str) -> Path:
    """Return the Ruby/Sapphire palette path for a table comment."""
    icon_table = (source / "src" / "pokemon_icon.c").read_text()

    pattern = r"gMonIconPaletteIndices\[\]\s+=\s+\{([^}]+)\};"
    palette_indices = re.search(pattern, icon_table)
    assert palette_indices
    data = palette_indices.group(1)

    pattern = rf"^\s*([0-2]), // {re.escape(comment_name)}\s*$"
    palette_index = re.search(pattern, data, re.M)
    assert palette_index
    index = int(palette_index.group(1))

    return source / "graphics" / "pokemon_icon_palettes" / f"{index}.pal"


def format_pokemon_icon_species_key(species: str, variant: str | None) -> str:
    """Format the species key for an Emerald or FireRed/LeafGreen icon palette lookup."""
    species_key = species.replace("-", "_").upper()
    if species == "unown" and variant not in (None, "", "a"):
        remap = {"exclamation": "EMARK", "question": "QMARK"}
        suffix = remap.get(variant, variant.upper())
        species_key += f"_{suffix}"
    return species_key


def resolve_pokemon_icon_palette_path_by_define(source: Path, define_id: str) -> Path:
    """Return the Emerald or FireRed/LeafGreen palette path for a species constant."""
    icon_table = (source / "src" / "pokemon_icon.c").read_text()

    pattern = r"gMonIconPaletteIndices\[\]\s+=\s+\{([^}]+)\};"
    palette_indices = re.search(pattern, icon_table)
    assert palette_indices
    data = palette_indices.group(1)

    pattern = rf"^\s*\[SPECIES_{re.escape(define_id)}\]\s+=\s+([0-2]),?\s*$"
    palette_index = re.search(pattern, data, re.M)
    assert palette_index
    index = int(palette_index.group(1))

    return source / "graphics" / "pokemon" / "icon_palettes" / f"icon_palette_{index}.pal"
