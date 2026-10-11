"""Generation 2 Crystal renderer."""

__all__ = ["get_support_spec", "render"]

import struct as _struct
import zlib as _zlib
from importlib.resources import files as _files
from io import BytesIO as _BytesIO
from pathlib import Path as _Path

from PIL import Image as _Image
from PIL import ImagePalette as _ImagePalette

from .. import _rendering, _support
from .. import assets as _assets
from . import _palette


def _animate(src: _Path) -> list[tuple[int, int]]:
    """Interpret one of Crystal's Pokémon animation scripts."""
    instructions = [line.strip() for line in src.read_text().splitlines()]

    pc = 0
    repeat_count = 0
    repeat = -1
    animation: list[tuple[int, int]] = []
    while True:
        instruction = instructions[pc]
        if instruction == "endanim":
            break
        if instruction.startswith("setrepeat "):
            repeat_count = int(instruction.split()[1]) - 1
            repeat = pc
            pc += 1
        elif instruction.startswith("dorepeat "):
            if not repeat_count:
                pc += 1
                repeat = -1
            else:
                repeat_count -= 1
                pc = repeat + 1
        elif instruction.startswith("frame "):
            fields = instruction.split()
            frame_id = int(fields[1].split(",")[0])
            frame_duration = int(fields[2])
            animation.append((frame_id, frame_duration))
            pc += 1
        else:
            raise ValueError(f"unsupported animation instruction in {src}: {instruction!r}")
    return animation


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


def _patch_apng_durations(apng: bytes, duration_ticks: list[int]) -> bytes:
    """Set APNG frame delays without changing Pillow's encoded frame data."""
    patched = bytearray(apng)
    offset = 8  # PNG signature
    frame_index = 0
    while offset < len(patched):
        length = _struct.unpack_from(">I", patched, offset)[0]
        kind = patched[offset + 4 : offset + 8]
        start = offset + 8
        end = start + length
        if end + 4 > len(patched):
            raise ValueError("invalid PNG chunk length")

        if kind == b"fcTL":
            if length != 26:
                raise ValueError("invalid APNG frame control chunk")
            if frame_index >= len(duration_ticks):
                raise ValueError("APNG contains more frames than durations")

            # APNG stores delays as fractions of a second in unsigned 16-bit fields.
            delay_ticks = duration_ticks[frame_index]
            if not 0 <= delay_ticks <= 65535:
                raise ValueError("APNG frame duration is outside the supported range")
            _struct.pack_into(">HH", patched, start + 20, delay_ticks, 60)
            checksum = _zlib.crc32(patched[offset + 4 : end]) & 0xFFFFFFFF
            _struct.pack_into(">I", patched, end, checksum)
            frame_index += 1

        offset = end + 4  # Include CRC

    if frame_index != len(duration_ticks):
        raise ValueError("APNG frame count does not match the duration count")
    return bytes(patched)


def _animated_frames(
    source: _Image.Image,
    mask: _Image.Image | None,
    palette: _ImagePalette.ImagePalette,
    animation: list[tuple[int, int]],
    no_added_padding: bool = False,
) -> list[_Image.Image]:
    """Build the 56x56 frames selected by a Crystal animation script."""
    if source.width not in (40, 48, 56) or source.height % source.width:
        raise ValueError(f"unsupported animated front sprite dimensions: {source.size}")
    if mask is not None and mask.size != source.size:
        raise ValueError(
            f"expected a {source.width}x{source.height} transparency mask for animated sprite"
        )

    offset = (0, 0) if no_added_padding else {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
    frame_count = source.height // source.width
    frames: list[_Image.Image] = []
    for frame_id, _ in animation:
        if not 0 <= frame_id < frame_count:
            raise ValueError(f"animation frame {frame_id} is not present in the sprite")
        sprite = source.crop(
            (0, frame_id * source.width, source.width, (frame_id + 1) * source.width)
        )
        canvas = sprite.copy() if no_added_padding else _Image.new("P", (56, 56), 4)
        canvas.putpalette(palette)
        if not no_added_padding:
            canvas.paste(sprite, offset)
        if mask is not None:
            frame_mask = mask.crop(
                (0, frame_id * source.width, source.width, (frame_id + 1) * source.width)
            )
            canvas.paste(
                4,
                (offset[0], offset[1], offset[0] + source.width, offset[1] + source.width),
                frame_mask,
            )
        frames.append(canvas)

    has_transparency = mask is not None and any(frame.histogram()[4] > 0 for frame in frames)
    for frame in frames:
        _palette.finalize_canvas_palette(frame, palette, has_transparency)
    return frames


@_rendering.require_supported(get_support_spec)
def render(
    sprite: _assets.PokemonSprite,
    pokecrystal: _Path,
    *,
    japanese_variant: bool = False,
    no_animation: bool = False,
    rgb555_conversion_method: _rendering.Rgb555ConversionMethod = (
        _rendering.Rgb555ConversionMethod.SCALE_ROUND
    ),
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
) -> _rendering.RenderedSprite:
    """Render one Crystal sprite."""
    category = sprite.category
    pokemon = sprite.asset
    species = {
        "farfetchd": "farfetch_d",
        "mr-mime": "mr__mime",
    }.get(pokemon.species, pokemon.species.replace("-", "_"))
    if pokemon.species == "unown":
        # The unown entry without a variant is the A form in the source data.
        species = f"unown_{pokemon.variant or 'a'}"

    source_dir = pokecrystal / "gfx" / "pokemon" / species
    is_back = category.startswith("back-")
    shiny = category.startswith(("front-shiny", "back-shiny"))

    offset = (8, 8)
    if is_back:
        source_path = source_dir / "back.png"
    else:
        source_path = source_dir / "front.png"
        offset = (0, 0)

    palette_path = source_dir / "shiny.pal"
    if pokemon.species == "unown":
        palette_path = source_dir.parent / "unown" / "shiny.pal"

    japanese_jynx = japanese_variant and pokemon.species == "jynx"
    jynx_data = _files("pokerender").joinpath("_data", "gen2-crystal-japanese-jynx")
    if japanese_jynx and shiny:
        palette_path = jynx_data.joinpath("shiny.pal")

    mask_name = pokemon.slug
    mask_category = "back" if is_back else "front"
    mask_root = "crystal-japanese" if japanese_jynx else "crystal"
    mask_path = _files("pokerender").joinpath(
        "_data", "gen2-transparency-masks", mask_root, mask_category, f"{mask_name}.png"
    )

    with _Image.open(source_path) as source:
        source.load()
        if no_added_padding:
            offset = (0, 0)
        mask = None
        if not no_added_transparency:
            with mask_path.open("rb") as mask_file, _Image.open(mask_file) as mask_image:
                mask_image.load()
                mask = mask_image.copy()

        if japanese_jynx:
            jynx_mask_path = jynx_data.joinpath(f"{'back' if is_back else 'front'}.png")
            with (
                jynx_mask_path.open("rb") as jynx_mask_file,
                _Image.open(jynx_mask_file) as jynx_mask,
            ):
                jynx_mask.load()
                if jynx_mask.size != source.size:
                    raise ValueError(
                        f"expected a {source.width}x{source.height} Japanese Jynx patch: "
                        f"{jynx_mask_path}"
                    )
                source.paste(jynx_mask, mask=jynx_mask.convert("RGBA"))
                if not shiny:
                    # The regular Japanese patch carries its intended palette.
                    jynx_palette = jynx_mask.getpalette()
                    if jynx_palette is None:
                        raise ValueError(
                            f"expected an indexed Japanese Jynx patch: {jynx_mask_path}"
                        )
                    source.putpalette(jynx_palette)

        if not no_animation and not is_back:
            animation = [
                *_animate(source_dir / "anim.asm"),
                (0, 18),
                *_animate(source_dir / "anim_idle.asm"),
            ]
            duration_ticks = [ticks for _, ticks in animation]
            animation.append((0, 0))
            duration_ticks.append(60)

            palette = _palette.build_palette(source, shiny, palette_path, rgb555_conversion_method)
            frames = _animated_frames(source, mask, palette, animation, no_added_padding)
            output = _BytesIO()
            frames[0].save(
                output,
                format="PNG",
                save_all=True,
                append_images=frames[1:],
                # Omitting duration prevents Pillow from merging identical frames.
                # Patch the default frame delays afterward as 1/60-second ticks.
                loop=0,
                pnginfo=_rendering.sbit_555(),
                compress_level=9,
            )
            output = _BytesIO(_patch_apng_durations(output.getvalue(), duration_ticks))
        else:
            if is_back:
                image = source
            else:
                if source.width not in (40, 48, 56) or source.height % source.width:
                    raise ValueError(f"unsupported front sprite dimensions: {source_path}")
                offset = (
                    (0, 0)
                    if no_added_padding
                    else {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
                )
                image = source.crop((0, 0, source.width, source.width))
                if mask is not None:
                    mask = mask.crop((0, 0, source.width, source.width))

            if mask is not None and mask.size != image.size:
                raise ValueError(
                    f"expected a {image.width}x{image.height} transparency mask: {mask_path}"
                )

            palette = _palette.build_palette(image, shiny, palette_path, rgb555_conversion_method)
            canvas = image.copy() if no_added_padding else _Image.new("P", (56, 56), 4)
            canvas.putpalette(palette)
            if not no_added_padding:
                canvas.paste(image, offset)
            if mask is not None:
                canvas.paste(
                    4,
                    (offset[0], offset[1], offset[0] + image.width, offset[1] + image.height),
                    mask,
                )

            _palette.finalize_canvas_palette(
                canvas, palette, mask is not None and canvas.histogram()[4] > 0
            )
            output = _BytesIO()
            canvas.save(output, format="PNG", pnginfo=_rendering.sbit_555(), compress_level=9)

    return _rendering.RenderedSprite(output.getvalue())
