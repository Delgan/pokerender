"""Generation 2 Crystal renderer."""

from fractions import Fraction
from importlib.resources import files
from io import BytesIO
from pathlib import Path

from PIL import Image, ImagePalette

from .._rendering import (
    RenderedSprite,
    gbc_rgb555_to_rgb888,
    read_rgb555_palette,
    require_supported,
)
from ..catalog import Pokemon


def _palette(source: Image.Image, shiny: bool, palette_source: Path) -> ImagePalette.ImagePalette:
    if shiny:
        middle = tuple(gbc_rgb555_to_rgb888(color) for color in read_rgb555_palette(palette_source))
        colors = ((255, 255, 255), middle[0], middle[1], (0, 0, 0))
    else:
        raw = source.getpalette()
        if raw is None or len(raw) < 12:
            raise ValueError("expected a four-colour indexed Pokémon sprite")
        colors = tuple(tuple(raw[index : index + 3]) for index in range(0, 12, 3))

    # Index 4 is used for the transparent canvas background.
    return ImagePalette.ImagePalette(
        "RGB", bytes(component for color in (*colors, (255, 255, 255)) for component in color)
    )


def animate(src: Path) -> list[tuple[int, int]]:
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


def categories() -> tuple[str, ...]:
    """Return the categories supported by Crystal."""
    return (
        "front-regular",
        "back-regular",
        "front-shiny",
        "back-shiny",
        "front-regular-animated",
        "front-shiny-animated",
    )


def supports(category: str, pokemon: Pokemon) -> bool:
    """Return whether Crystal contains the requested sprite."""
    return pokemon.generation <= 2 and category in categories()


def _gif_durations(durations: list[Fraction]) -> list[int]:
    """Convert frame durations to GIF centiseconds without cumulative drift."""
    cumulative_ms = Fraction(0)
    previous_centiseconds = 0
    gif_durations = []
    for duration in durations:
        cumulative_ms += duration
        exact_centiseconds = cumulative_ms / 10
        cumulative_centiseconds = (
            2 * exact_centiseconds.numerator + exact_centiseconds.denominator
        ) // (2 * exact_centiseconds.denominator)
        gif_durations.append((cumulative_centiseconds - previous_centiseconds) * 10)
        previous_centiseconds = cumulative_centiseconds
    return gif_durations


def _animated_frames(
    source: Image.Image,
    mask: Image.Image,
    palette: ImagePalette.ImagePalette,
    animation: list[tuple[int, int]],
) -> list[Image.Image]:
    """Build the 56x56 frames selected by a Crystal animation script."""
    if source.width not in (40, 48, 56) or source.height % source.width:
        raise ValueError(f"unsupported animated front sprite dimensions: {source.size}")
    if mask.size != source.size:
        raise ValueError(
            f"expected a {source.width}x{source.height} transparency mask for animated sprite"
        )

    offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
    frame_count = source.height // source.width
    frames: list[Image.Image] = []
    for frame_id, _ in animation:
        if not 0 <= frame_id < frame_count:
            raise ValueError(f"animation frame {frame_id} is not present in the sprite")
        sprite = source.crop(
            (0, frame_id * source.width, source.width, (frame_id + 1) * source.width)
        )
        canvas = Image.new("P", (56, 56), 4)
        canvas.putpalette(palette)
        canvas.paste(sprite, offset)
        frame_mask = mask.crop(
            (0, frame_id * source.width, source.width, (frame_id + 1) * source.width)
        )
        canvas.paste(
            4,
            (offset[0], offset[1], offset[0] + source.width, offset[1] + source.width),
            frame_mask,
        )
        # Index 4 is the fifth palette entry and is reserved for transparency.
        canvas.info["transparency"] = 4
        frames.append(canvas)
    return frames


@require_supported(supports)
def render(
    category: str, pokemon: Pokemon, pokecrystal: Path, *, gif: bool = False
) -> RenderedSprite:
    """Render one Crystal sprite."""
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
    mask_name = pokemon.slug
    mask_category = "back" if is_back else "front"
    mask_path = files("pokerender").joinpath(
        "data", "gen2-transparency-masks", "crystal", mask_category, f"{mask_name}.png"
    )
    output_suffix = ".png"

    with Image.open(source_path) as source, mask_path.open("rb") as mask_file:
        source.load()
        mask = Image.open(mask_file)
        mask.load()

        if category.endswith("-animated"):
            animation = [
                *animate(source_dir / "anim.asm"),
                (0, 18),
                *animate(source_dir / "anim_idle.asm"),
            ]
            game_boy_frame_ms = Fraction(70224 * 1000, 4194304)
            durations = [ticks * game_boy_frame_ms for _, ticks in animation]
            animation.append((0, 0))
            durations.append(Fraction(1000))

            palette = _palette(source, shiny, palette_path)
            frames = _animated_frames(source, mask, palette, animation)
            output = BytesIO()
            if gif:
                frames[0].save(
                    output,
                    format="GIF",
                    save_all=True,
                    append_images=frames[1:],
                    duration=_gif_durations(durations),
                    loop=0,
                    transparency=4,
                    background=4,
                    disposal=2,
                    optimize=False,
                )
                output_suffix = ".gif"
            else:
                frames[0].save(
                    output,
                    format="PNG",
                    save_all=True,
                    append_images=frames[1:],
                    # APNG stores rational delays in seconds, so preserve the
                    # Game Boy timing instead of rounding each frame to a millisecond.
                    duration=durations,
                    loop=0,
                    # Five palette entries (including transparency) require four bits.
                    # bits=4,
                    compress_level=9,
                )
                output_suffix = ".png"
        else:
            if is_back:
                sprite = source
            else:
                if source.width not in (40, 48, 56) or source.height % source.width:
                    raise ValueError(f"unsupported front sprite dimensions: {source_path}")
                offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[source.width]
                sprite = source.crop((0, 0, source.width, source.width))
                mask = mask.crop((0, 0, source.width, source.width))

            if mask.size != sprite.size:
                raise ValueError(
                    f"expected a {sprite.width}x{sprite.height} transparency mask: {mask_path}"
                )

            palette = _palette(sprite, shiny, palette_path)
            canvas = Image.new("P", (56, 56), 4)
            canvas.putpalette(palette)
            canvas.paste(sprite, offset)
            canvas.paste(
                4,
                (offset[0], offset[1], offset[0] + sprite.width, offset[1] + sprite.height),
                mask,
            )
            canvas.info["transparency"] = 4

            output = BytesIO()
            canvas.save(output, format="PNG", compress_level=9)

    return RenderedSprite(output.getvalue(), output_suffix)
