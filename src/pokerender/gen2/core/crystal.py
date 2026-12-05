"""Generation 2 Crystal renderer."""

__all__ = ["get_support_spec", "render"]

from pathlib import Path

from ... import _dispatch as dispatch
from ..._color import GbColorMode, Rgb555ConversionMethod, rgb555_white_to_rgb888
from ..._image_decoding import read_binary_image, read_grayscale_image, read_indexed_image
from ..._image_encoding import (
    encode_animated_grayscale_l2,
    encode_animated_indexed_rgb555,
    encode_grayscale_l2,
    encode_indexed_rgb555,
)
from ..._image_ops import (
    apply_indexed_patch,
    apply_transparency_mask,
    convert_grayscale_to_indexed,
    convert_indexed_to_grayscale,
    convert_indexed_to_grayscale_transparency,
    pad_image,
    recolorize_image,
    split_vstacked_frames,
)
from ..._palette import (
    append_palette_color,
    get_image_palette,
    quantize_to_rgb555,
    read_rgb555_2color_palette,
)
from ..._rendering import RenderedSprite, require_supported
from ..._resources import get_packaged_data
from ..._support import PokemonSet, Support, SupportSpec, TrainerSet
from ...assets import PokemonCategory, PokemonSprite, TrainerCategory, TrainerSprite


def get_support_spec() -> SupportSpec[PokemonSprite | TrainerSprite]:
    """Return the renderer's sprite support specification."""
    pokemon_set = PokemonSet(gen=2)
    trainer_set = TrainerSet(gen=2)
    return SupportSpec(
        Support(PokemonCategory.FRONT_REGULAR, pokemon_set),
        Support(PokemonCategory.BACK_REGULAR, pokemon_set),
        Support(PokemonCategory.FRONT_SHINY, pokemon_set),
        Support(PokemonCategory.BACK_SHINY, pokemon_set),
        Support(TrainerCategory.FRONT, trainer_set),
    )


@require_supported(get_support_spec)
@dispatch.declare
def render(
    sprite: PokemonSprite | TrainerSprite,
    pokecrystal: Path,
    *,
    japanese_variant: bool = False,
    no_animation: bool = False,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    no_fixed_palette: bool = False,
) -> RenderedSprite:
    """Render one Crystal sprite."""
    raise NotImplementedError


@dispatch.register(render)
def _(
    sprite: PokemonSprite,
    pokecrystal: Path,
    *,
    japanese_variant: bool,
    no_animation: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    no_added_padding: bool,
    gb_color_mode: GbColorMode,
    no_fixed_palette: bool,
) -> RenderedSprite:
    pokemon = sprite.asset

    if pokemon.species == "unown":
        species_src = pokecrystal / "gfx" / "pokemon" / f"unown_{pokemon.variant or 'a'}"
        palette_src = pokecrystal / "gfx" / "pokemon" / "unown"
    else:
        aliases = {"farfetchd": "farfetch_d", "mr-mime": "mr__mime"}
        sprite_stem = aliases.get(pokemon.species, pokemon.species.replace("-", "_"))
        species_src = pokecrystal / "gfx" / "pokemon" / sprite_stem
        palette_src = species_src

    is_shiny = sprite.category in {PokemonCategory.FRONT_SHINY, PokemonCategory.BACK_SHINY}
    is_back = sprite.category in {PokemonCategory.BACK_REGULAR, PokemonCategory.BACK_SHINY}

    if is_back:
        source_path = species_src / "back.png"
        mask_view = "back"
    else:
        source_path = species_src / "front.png"
        mask_view = "front"

    is_japanese_jynx = japanese_variant and pokemon.species == "jynx"
    is_grayscale_odd = not is_japanese_jynx and pokemon.species in {"jynx", "spearow"}

    gen2_masks = get_packaged_data() / "gen2-transparency-masks"
    mask_set = "crystal-japanese" if is_japanese_jynx else "crystal"
    mask_path = gen2_masks / mask_set / mask_view / f"{pokemon.slug}.png"

    is_animated = not no_animation and not is_back

    source = read_indexed_image(source_path, drop_transparency=True)

    if is_japanese_jynx:
        overlay_path = get_packaged_data() / "gen2-crystal-japanese-jynx" / f"{mask_view}.png"
        overlay = read_indexed_image(overlay_path)
        source = apply_indexed_patch(source, overlay)

    # Note that in the sources, some palettes are built in "reversed" mode. This is because the
    # `gbcpal` tool build them in light-to-dark order by default, while a few sprites require the
    # two palette values in light-to-dark order to match the data in the game binary (remember:
    # pixels here are just indices in the palette). However, the indexed PNG in the source assets
    # are already properly ordered, thus we do not need to change them.
    if is_japanese_jynx:
        palette_name = "shiny.pal" if is_shiny else "regular.pal"
        palette_path = get_packaged_data() / "gen2-crystal-japanese-jynx" / palette_name
        palette = read_rgb555_2color_palette(palette_path, rgb555_conversion_method)
    elif is_shiny:
        palette_path = palette_src / "shiny.pal"
        palette = read_rgb555_2color_palette(palette_path, rgb555_conversion_method)
    else:
        palette = quantize_to_rgb555(get_image_palette(source), rgb555_conversion_method)

    if not no_added_transparency:
        # Add a 5th entry for transparency, to differentiate from non-background white.
        # Conventionally, the index `0` in the palette is used for transparency.
        # However, it's preferable here to append the transparency value at the end.
        # This way, it means the data for non-transparent pixel remains unchanged.
        # We also use RGB white for the palette value, as a hint it was the background.
        # Four indexed colors fit on 2 bits, but adding transparency requires a 4-bit image.
        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        palette = append_palette_color(palette, white)
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    poses = split_vstacked_frames(source)

    for i, pose in enumerate(poses):
        if not no_added_padding:
            offset = {40: (8, 16), 48: (8, 8), 56: (0, 0)}[pose.width]
            background = 0 if no_added_transparency else 4
            poses[i] = pad_image(pose, size=(56, 56), offset=offset, background=background)

        # Technically, Pokémon Crystal is **not** compatible with DMG Game Boy.
        # It could not run on the DMG, thus the grayscale sprites should be unavailable.
        # However, this was an artificial limitation with a run-time check.
        # The game embeds the same code as Gold/Silver that disables the SGB palette.
        # Therefore, we provide a way to render them anyway, just for completeness.
        # This causes some sprites gray colors to be slightly off, such as Jynx and Spearow.
        if gb_color_mode is not GbColorMode.DMG:
            poses[i] = recolorize_image(poses[i], palette)
        elif no_added_transparency:
            mapping = [3, 1, 2, 0] if not no_fixed_palette and is_grayscale_odd else [3, 2, 1, 0]
            poses[i] = convert_indexed_to_grayscale(poses[i], mapping=mapping)
        else:
            mapping = [3, 1, 2, 0] if not no_fixed_palette and is_grayscale_odd else [3, 2, 1, 0]
            poses[i] = convert_indexed_to_grayscale_transparency(poses[i], mapping=mapping)

    # Pose #0 is the static default image, stored separately from the animation frames.
    # This is because the animation does not always starts with this pose.
    default_pose = poses[0]

    if is_animated:
        # The animation is split in two files whose in-game usage is contextual.
        # For example, the "IDLE" one is not played during a battle.
        # The animation is played in its entirety on the status screen.
        # The pose #0 is displayed in-game for 18 frames as a transition between the two parts.
        # We add a final duration of 60 frames to allow a "pause" before the APNG restarts.
        # Also, we measure durations as 1/60-second of game frames. This is not the most accurate,
        # but that makes the APNG data self-comprehensible. Since "perfect timings" are impossible
        # anyway (not representable in APNG), this is a pragmatic trade-off.
        first_part = _emulate_animation(species_src / "anim.asm")
        second_part = _emulate_animation(species_src / "anim_idle.asm")
        animation = [*first_part, (0, 18), *second_part, (0, 60)]
        durations = [(ticks, 60) for _, ticks in animation]

        frames = [poses[pose_id] for pose_id, _ in animation]

        match gb_color_mode, no_added_transparency:
            case GbColorMode.DMG, True:
                png_bytes = encode_animated_grayscale_l2(frames, durations, default_pose, bits=2)
            case GbColorMode.DMG, False:
                png_bytes = encode_animated_grayscale_l2(frames, durations, default_pose, bits=4)
            case _, True:
                png_bytes = encode_animated_indexed_rgb555(frames, durations, default_pose, bits=2)
            case _, False:
                png_bytes = encode_animated_indexed_rgb555(frames, durations, default_pose, bits=4)
    else:
        # There are actually three ways to consider adding transparency to our grayscale image:
        # - using alpha channel paired with 8-bit grayscale levels in the data (color type 4) ;
        # - using `tRNS` chunk with a unused 4-bit grayscale level in the data (color type 0) ;
        # - using `tRNS` chunk with 4-bit indexed RGB colors (color type 3).
        # Here we chose the second option because it's semantically close to what we are doing for
        # RGB555 sprites and happens to make the implementation more straightforward.
        # In-game uses a mode which does not exist in PNG: indexed grayscale.
        # All PNG options have trade-offs: indexed palettes are RGB and thus not representative of
        # the grayscale game source ; grayscale images are 1-channel but lose the in-game indexing
        # order ; grayscale+alpha requires upsampling to 8-bit and waste memory by doubling the
        # number of channels ; grayscale+tRNS requires upsampling to 4-bit and add a 5-th imaginary
        # value to the grayscale pixels data.
        # We could also use the `bKGD`` chunk to hint at the background color before adding
        # transparency, but the benefits are not clear and doing so would be inconsistent with GEN3.
        match gb_color_mode, no_added_transparency:
            case GbColorMode.DMG, True:
                png_bytes = encode_grayscale_l2(default_pose, bits=2)
            case GbColorMode.DMG, False:
                png_bytes = encode_grayscale_l2(default_pose, bits=4)
            case _, True:
                png_bytes = encode_indexed_rgb555(default_pose, bits=2)
            case _, False:
                png_bytes = encode_indexed_rgb555(default_pose, bits=4)

    return RenderedSprite(png_bytes)


@dispatch.register(render)
def _(
    sprite: TrainerSprite,
    pokecrystal: Path,
    *,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    gb_color_mode: GbColorMode,
) -> RenderedSprite:
    trainer = sprite.asset

    aliases = {
        "black-belt": "blackbelt_t",
        "ethan": "chris",
        "cool-trainer-f": "cooltrainer_f",
        "cool-trainer-m": "cooltrainer_m",
        "fisherman": "fisher",
        "lance": "champion",
        "professor-oak": "oak",
        "psychic-m": "psychic_t",
        "rocket-grunt-f": "grunt_f",
        "rocket-grunt-m": "grunt_m",
        "school-kid-m": "schoolboy",
        "silver": "rival1",
        "silver-early": "rival1",
        "silver-late": "rival2",
    }

    sprite_stem = aliases.get(trainer.slug, trainer.slug.replace("-", "_"))

    player_palettes = {"ethan": "cal", "kris": "falkner"}
    is_player = trainer.slug in player_palettes

    if is_player:
        source_path = pokecrystal / "gfx" / "player" / f"{sprite_stem}.png"
        grayscale_source = read_grayscale_image(source_path, bits=2)
        source = convert_grayscale_to_indexed(grayscale_source, mapping=[3, 2, 1, 0])
        palette_path = pokecrystal / "gfx" / "trainers" / f"{player_palettes[trainer.slug]}.png"
        palette_source = read_indexed_image(palette_path)
        raw_palette = get_image_palette(palette_source)
    else:
        source_path = pokecrystal / "gfx" / "trainers" / f"{sprite_stem}.png"
        source = read_indexed_image(source_path, drop_transparency=True)
        raw_palette = get_image_palette(source)

    new_palette = quantize_to_rgb555(raw_palette, rgb555_conversion_method)

    if not no_added_transparency:
        gen2_masks = get_packaged_data() / "gen2-transparency-masks"
        mask_path = gen2_masks / "crystal" / "trainer" / f"{trainer.slug}.png"

        white = rgb555_white_to_rgb888(rgb555_conversion_method)
        new_palette = append_palette_color(new_palette, white)
        mask = read_binary_image(mask_path)
        source = apply_transparency_mask(source, mask, transparency_index=4)

    if gb_color_mode is not GbColorMode.DMG:
        source = recolorize_image(source, new_palette)
    elif no_added_transparency:
        source = convert_indexed_to_grayscale(source, mapping=[3, 2, 1, 0])
    else:
        source = convert_indexed_to_grayscale_transparency(source, mapping=[3, 2, 1, 0])

    match gb_color_mode, no_added_transparency:
        case GbColorMode.DMG, True:
            png_bytes = encode_grayscale_l2(source, bits=2)
        case GbColorMode.DMG, False:
            png_bytes = encode_grayscale_l2(source, bits=4)
        case _, True:
            png_bytes = encode_indexed_rgb555(source, bits=2)
        case _, False:
            png_bytes = encode_indexed_rgb555(source, bits=4)

    return RenderedSprite(png_bytes)


def _emulate_animation(src: Path) -> list[tuple[int, int]]:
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
            raise ValueError(f"unknown animation instruction in {src}: {instruction!r}")

    return animation
