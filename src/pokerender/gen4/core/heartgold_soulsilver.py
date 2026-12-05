"""Generation 4 HeartGold and SoulSilver renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import Rgb555ConversionMethod
from ..._image_decoding import read_indexed_image
from ..._image_encoding import encode_indexed_rgb555
from ..._image_ops import apply_indexed_patch, recolorize_image, split_hstacked_frames
from ..._palette import get_image_palette, quantize_to_rgb555
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec
from ...assets import PokemonCategory, PokemonSprite


def get_support_spec() -> SupportSpec[PokemonSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=4)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    """Render one HeartGold or SoulSilver Pokémon sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokeheartgold: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
) -> RenderedSprite:
    pokemon = sprite.asset
    graphics = pokeheartgold / "files" / "poketool" / "pokegra"

    default_forms = {
        "arceus": "normal",
        "burmy": "plant",
        "castform": "normal",
        "cherrim": "normal",
        "deoxys": "normal",
        "gastrodon": "west",
        "giratina": "altered",
        "pichu": "normal",
        "rotom": "normal",
        "shaymin": "land",
        "shellos": "west",
        "unown": "a",
        "wormadam": "plant",
    }

    form_aliases = {
        "arceus-unknown": "mystery",
        "castform-sunny": "sun",
        "castform-rainy": "rain",
        "castform-snowy": "ice",
        "cherrim-overcast": "normal",
        "pichu-spiky-eared": "spiky",
        "rotom-heat": "oven",
        "rotom-wash": "washer",
        "rotom-frost": "fridge",
        "rotom-mow": "lawnmower",
        "unown-exclamation": "exclamation_mark",
        "unown-question": "question_mark",
    }

    sprite_view = "front" if sprite.category.is_front() else "back"
    palette_view = "back" if sprite.category.is_shiny() else "front"

    if pokemon.variant == "female" or pokemon.species not in default_forms:
        species_dir = graphics / "pokegra" / f"{pokemon.dex_number:04}"
        source_path = _regular_sprite_path(species_dir, pokemon.variant, sprite_view)
        palette_path = _regular_palette_path(species_dir, palette_view)
    else:
        if pokemon.variant is None:
            source_form = default_forms[pokemon.species]
        else:
            source_form = form_aliases.get(pokemon.slug, pokemon.variant)
        form_dir = graphics / "otherpoke" / pokemon.species
        source_path = form_dir / source_form / f"{sprite_view}.png"
        shared_palette_forms = {"deoxys": "normal", "unown": "a"}
        palette_form = shared_palette_forms.get(pokemon.species, source_form)
        palette_path = form_dir / palette_form / f"{palette_view}.png"

    source = read_indexed_image(source_path)

    if pokemon.species == "spinda" and sprite.category.is_front():
        patch_path = get_packaged_data() / "gen4-spinda-patches" / "heartgold-soulsilver.png"
        patch = read_indexed_image(patch_path)
        source = apply_indexed_patch(source, patch)

    palette_source = read_indexed_image(palette_path)
    palette = quantize_to_rgb555(get_image_palette(palette_source), rgb555_conversion_method)
    source = recolorize_image(source, palette)

    left, _ = split_hstacked_frames(source)
    png_bytes = encode_indexed_rgb555(left, bits=4)

    return RenderedSprite(png_bytes)


def _regular_sprite_path(species_dir: Path, variant: str | None, facing: str) -> Path:
    """Return the gender-specific source image, falling back for female-only species."""
    if variant == "female":
        return species_dir / "female" / f"{facing}.png"

    male_path = species_dir / "male" / f"{facing}.png"

    if male_path.stat().st_size:
        return male_path

    return species_dir / "female" / f"{facing}.png"


def _regular_palette_path(species_dir: Path, facing: str) -> Path:
    """Return the first non-empty palette source, matching the source packer."""
    # This matches the implementation in `make_pokegra.py`: check "female" first, then "male".
    female_path = species_dir / "female" / f"{facing}.png"
    if female_path.stat().st_size:
        return female_path
    return species_dir / "male" / f"{facing}.png"
