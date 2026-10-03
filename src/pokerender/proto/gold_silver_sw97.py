"""Renderer for the 1997 Gold and Silver Spaceworld prototype."""

from io import BytesIO
from pathlib import Path
from typing import cast

from PIL import Image

from .._rendering import RenderedSprite, require_supported
from .._support import Support, support_spec_from_matcher
from ..assets import AssetCategory, AssetFamily, PokemonCategory, PokemonRequest, SpriteRequest


@support_spec_from_matcher
def get_support_spec(family: AssetFamily, category: AssetCategory) -> Support | None:
    """Return support constraints for a family/category, or None if unsupported."""
    # fmt: off
    excluded = (
        "chikorita", "bayleef", "meganium", "cyndaquil", "quilava", "typhlosion", "totodile",
        "croconaw", "feraligatr", "sentret", "furret", "noctowl", "ledian", "spinarak", "ariados",
        "crobat", "chinchou", "lanturn", "togetic", "mareep", "azumarill", "sudowoodo", "hoppip",
        "skiploom", "jumpluff", "aipom", "sunkern", "sunflora", "yanma", "wooper", "quagsire",
        "misdreavus", "wobbuffet", "pineco", "forretress", "dunsparce", "gligar", "granbull",
        "qwilfish", "scizor", "shuckle", "heracross", "teddiursa", "ursaring", "slugma", "magcargo",
        "swinub", "piloswine", "corsola", "delibird", "mantine", "skarmory", "houndour", "phanpy",
        "stantler", "smeargle", "tyrogue", "smoochum", "elekid", "blissey", "raikou", "entei",
        "suicune", "larvitar", "pupitar", "tyranitar", "lugia", "celebi",
    )
    # fmt: on
    match family, category:
        case AssetFamily.POKEMON, PokemonCategory.FRONT_REGULAR | PokemonCategory.BACK_REGULAR:
            return Support(max_gen=2, exclude=excluded, include_prototypes=True)
        case _:
            return None


@require_supported(get_support_spec)
def render(request: SpriteRequest, pokegold_spaceworld: Path) -> RenderedSprite:
    """Render one front or back sprite from the Spaceworld source graphics."""
    request = cast(PokemonRequest, request)
    is_back = request.category is PokemonCategory.BACK_REGULAR
    species = request.asset.species.replace("-", "_")
    if species == "unown":
        species = f"unown_{request.asset.variant or 'a'}"
    elif species == "mr_mime":
        species = "mrmime"
    sprite_name = "back" if is_back else "front"
    source_path = pokegold_spaceworld / "gfx" / "pokemon" / species / f"{sprite_name}.png"

    with Image.open(source_path) as source:
        source.load()
        if is_back:
            offset = (8, 8)
        else:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(source.width)
            if offset is None or source.width != source.height:
                raise ValueError(f"unsupported front sprite dimensions: {source_path}")

        canvas = Image.new("RGB", (56, 56), (255, 255, 255))
        canvas.paste(source.convert("RGB"), offset)

        output = BytesIO()
        canvas.save(output, format="PNG", compress_level=9)

    return RenderedSprite(output.getvalue())
