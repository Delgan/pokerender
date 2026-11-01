"""Resolve FireRed/LeafGreen item icon source paths."""

import re
from pathlib import Path


def _resolve_item_icon_symbols(item_table: str, sprite_stem: str) -> tuple[str, str]:
    pattern = (
        rf"\[ITEM_{re.escape(sprite_stem.upper())}\]\s*=\s*"
        r"\{\s*(gItemIcon_[A-Za-z0-9_]+),\s*"
        r"(gItemIconPalette_[A-Za-z0-9_]+)\s*\}"
    )
    search = re.search(pattern, item_table)
    assert search
    g_item_icon, g_item_icon_palette = search.groups("")
    return g_item_icon, g_item_icon_palette


def _resolve_asset_path(item_graphics: str, symbol: str, suffix: str) -> Path:
    # `pokefirered` uses `INCBIN` but `pokeemerald` changed it to `INCGFX`.
    pattern = rf"const u32 {re.escape(symbol)}\[\]\s*=\s*" r'(?:INCGFX|INCBIN)_U32\("([^"]+)"'
    search = re.search(pattern, item_graphics)
    assert search
    relative_path = Path(search.group(1))
    return relative_path.with_suffix("").with_suffix(suffix)


def resolve_item_icon_paths(source: Path, sprite_stem: str) -> tuple[Path, Path]:
    """Return the source image and palette paths selected for an item."""
    item_table = (source / "src" / "data" / "item_icon_table.h").read_text()
    g_item_icon, g_item_icon_palette = _resolve_item_icon_symbols(item_table, sprite_stem)

    item_graphics = (source / "src" / "data" / "graphics" / "items.h").read_text()
    icon_relpath = _resolve_asset_path(item_graphics, g_item_icon, ".png")
    palette_relpath = _resolve_asset_path(item_graphics, g_item_icon_palette, ".pal")

    return source / icon_relpath, source / palette_relpath
