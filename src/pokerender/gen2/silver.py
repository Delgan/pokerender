"""Generation 2 Silver renderer."""

__all__ = ["get_support_spec", "render"]

from importlib.resources import files as _files
from io import BytesIO as _BytesIO
from pathlib import Path as _Path

from PIL import Image as _Image

from .. import _rendering, _support
from .. import assets as _assets
from . import _palette


@_support.support_spec_from_matcher((_assets.PokemonSprite,))
def get_support_spec(category: _assets.SpriteCategory) -> _support.Support | None:
    """Return the support constraints for a category, or None if unsupported."""
    match category:
        case (
            _assets.PokemonCategory.FRONT_REGULAR
            | _assets.PokemonCategory.BACK_REGULAR
            | _assets.PokemonCategory.FRONT_SHINY
            | _assets.PokemonCategory.BACK_SHINY
        ):
            return _support.Support(max_gen=2)
        case _:
            return None


@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.PokemonSprite,
    pokegold: _Path,
    *,
    japanese_variant: bool = False,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
) -> _rendering.RenderedSprite:
    """Render one Silver sprite."""
    category = sprite.category
    pokemon = sprite.asset
    species = {
        "farfetchd": "farfetch_d",
        "mr-mime": "mr__mime",
    }.get(pokemon.species, pokemon.species.replace("-", "_"))
    if pokemon.species == "unown":
        # The unown entry without a variant is the A form in the source data.
        species = f"unown_{pokemon.variant or 'a'}"

    source_dir = pokegold / "gfx" / "pokemon" / species
    is_back = category.startswith("back-")
    shiny = category.endswith("-shiny")

    offset = (8, 8)
    if is_back:
        source_path = source_dir / "back.png"
    else:
        source_path = source_dir / "front_silver.png"
        if not source_path.exists():
            source_path = source_dir / "front.png"
        offset = (0, 0)

    palette_path = source_dir / "shiny.pal"
    if pokemon.species == "unown":
        palette_path = source_dir.parent / "unown" / "shiny.pal"
    mask_name = pokemon.slug
    mask_category = "back" if is_back else "front"
    mask_root = "silver-japanese" if japanese_variant else "silver"
    mask_path = _files("pokerender").joinpath(
        "_data", "gen2-transparency-masks", mask_root, mask_category, f"{mask_name}.png"
    )
    # Japanese mask overrides are only needed where the regional silhouette changed.
    if not mask_path.is_file() and japanese_variant:
        mask_path = _files("pokerender").joinpath(
            "_data", "gen2-transparency-masks", "silver", mask_category, f"{mask_name}.png"
        )

    with _Image.open(source_path) as source:
        source.load()
        if no_added_padding:
            offset = (0, 0)
        elif not is_back:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}.get(source.width)
            if offset is None or source.width != source.height:
                raise ValueError(f"unsupported front sprite dimensions: {source_path}")

        mask = None
        if not no_added_transparency:
            with mask_path.open("rb") as mask_file, _Image.open(mask_file) as mask_image:
                mask_image.load()
                if mask_image.size != source.size:
                    raise ValueError(
                        f"expected a {source.width}x{source.height} transparency mask: {mask_path}"
                    )
                mask = mask_image.copy()

        palette = _palette.build_palette(source, shiny, palette_path, rgb555_conversion_method)
        canvas = source.copy() if no_added_padding else _Image.new("P", (56, 56), 4)
        canvas.putpalette(palette)
        if not no_added_padding:
            canvas.paste(source, offset)
        if mask is not None:
            canvas.paste(
                4,
                (offset[0], offset[1], offset[0] + source.width, offset[1] + source.height),
                mask,
            )

        _palette.finalize_canvas_palette(
            canvas, palette, mask is not None and canvas.histogram()[4] > 0
        )
        output = _BytesIO()
        # Let Pillow choose the minimum bit depth for the palette entries.
        canvas.save(output, format="PNG", pnginfo=_rendering.sbit_555(), compress_level=9)

    return _rendering.RenderedSprite(output.getvalue())
