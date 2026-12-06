"""Resolve HeartGold/SoulSilver overworld follower Pokémon indices."""

import re
from pathlib import Path


def resolve_overworld_model_index(
    source_root: Path,
    dex_number: int,
    form_index: int,
    is_female: bool,
) -> int:
    """Return the follower model index selected by the game's lookup tables."""
    follow_mon = (source_root / "src" / "follow_mon.c").read_text()
    follow_mon_idx = (source_root / "include" / "constants" / "follow_mon_idx.h").read_text()

    model_table_match = re.search(r"\bsModelIndexLUT\[\]\s*=\s*\{(.*?)\};", follow_mon, re.S)
    assert model_table_match is not None
    model_names = re.findall(r"^[ \t]*(FOLLOWER_MON_[A-Z0-9_]+)", model_table_match.group(1), re.M)
    model_name = model_names[dex_number]

    follower_pattern = rf"#define\s+{re.escape(model_name)}\s+(\d+)\b"
    search = re.search(follower_pattern, follow_mon_idx)
    assert search
    follower_index = int(search.group(1))

    form_table_match = re.search(r"\bsFormMaxLUT\[\]\s*=\s*\{(.*?)\};", follow_mon, re.S)
    assert form_table_match is not None
    form_counts = re.findall(r"^[ \t]*(\d+)", form_table_match.group(1), re.M)

    female_table_match = re.search(r"\bsFemaleFlagLUT\[\]\s*=\s*\{(.*?)\};", follow_mon, re.S)
    assert female_table_match is not None
    female_forms = re.findall(r"^[ \t]*(TRUE|FALSE)", female_table_match.group(1), re.M)

    if is_female and female_forms[dex_number - 1] == "TRUE":
        return follower_index + 1

    if form_index <= int(form_counts[dex_number - 1]):
        return follower_index + form_index

    return follower_index
