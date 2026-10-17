"""Resolve Gen 3 item icons from a pret source checkout."""

import re
from pathlib import Path


def item_icon_paths(source: Path, item_id: str) -> tuple[Path, Path]:
    """Return the source image and palette selected for an item ID."""
    item_table = source / "src" / "data" / "item_icon_table.h"
    table = item_table.read_text(encoding="ascii")
    item_pattern: re.Pattern[str] = re.compile(
        rf"\[ITEM_{re.escape(item_id)}\]\s*=\s*"
        r"\{\s*(gItemIcon_[A-Za-z0-9_]+),\s*"
        r"(gItemIconPalette_[A-Za-z0-9_]+)\s*\}"
    )
    entry = item_pattern.search(table)
    if entry is None:
        raise ValueError(f"no item icon mapping for ITEM_{item_id}: {item_table}")

    graphics = (source / "src" / "data" / "graphics" / "items.h").read_text(encoding="ascii")

    def source_asset(symbol: str, source_suffix: str) -> Path:
        declaration_pattern: re.Pattern[str] = re.compile(
            rf"const u32 {re.escape(symbol)}\[\]\s*=\s*"
            r'(?:INCGFX|INCBIN)_U32\("([^"]+)"'
        )
        declaration = declaration_pattern.search(graphics)
        if declaration is None:
            raise ValueError(f"no graphics declaration for {symbol}: {source}")

        relative_path = Path(str(declaration.group(1)))
        if relative_path.suffix == ".lz":
            relative_path = relative_path.with_suffix("").with_suffix(source_suffix)
        return source / relative_path

    icon, palette = entry.groups()
    return source_asset(icon, ".png"), source_asset(palette, ".pal")
