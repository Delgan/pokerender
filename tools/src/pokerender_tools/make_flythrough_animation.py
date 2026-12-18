"""Flythrough animation generation utility."""

import base64
import random
from io import BytesIO
from itertools import batched
from pathlib import Path

import click
from PIL import Image

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

VIEWBOX_WIDTH = 800
VIEWBOX_HEIGHT = 200
HALF_WIDTH = VIEWBOX_WIDTH // 2
HALF_HEIGHT = VIEWBOX_HEIGHT // 2

PLANE_COUNT = 16
QUADRANTS_PER_PLANE = 4
PASS_COUNT = 4
SPRITES_PER_PLANE = 64
QUADRANT_IMAGE_COUNT = PLANE_COUNT * QUADRANTS_PER_PLANE
TOTAL_SPRITES = PLANE_COUNT * SPRITES_PER_PLANE

GRID_ROWS = 4
GRID_COLUMNS = (SPRITES_PER_PLANE + GRID_ROWS - 1) // GRID_ROWS

SPRITE_SCALE = 1.0
QUADRANT_HEIGHT = round(HALF_HEIGHT * 4 / SPRITE_SCALE)
QUADRANT_WIDTH = QUADRANT_HEIGHT * HALF_WIDTH // HALF_HEIGHT
PLANE_WIDTH = QUADRANT_WIDTH * 2
PLANE_HEIGHT = QUADRANT_HEIGHT * 2
SMALL_SPRITE_MAX_SIDE = 38

DURATION = 4.0
STEP = DURATION / PLANE_COUNT
LOOP_DURATION = DURATION * PASS_COUNT
START_DELAY = 1.0

DEPTH_RATIO = 10.0
NEAR_DEPTH = 10.0
FADE_IN = 0.10
FADE_OUT_START = 0.80

DEPTH_STOPS = (
    0.0, 0.03, 0.06, 0.09, 0.12, 0.16, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6,
    0.65, 0.7, 0.75, 0.79, 0.82, 0.85, 0.88, 0.9, 0.92, 0.94, 0.96, 0.975, 0.9875, 0.995, 1.0
)  # fmt: skip

QUADRANT_POSITIONS = (
    (0, 0),
    (HALF_WIDTH, 0),
    (0, HALF_HEIGHT),
    (HALF_WIDTH, HALF_HEIGHT),
)

PASS_QUADRANTS = (
    (0, 1, 2, 3),
    (1, 0, 3, 2),
    (2, 3, 0, 1),
    (3, 2, 1, 0),
)

# ---------------------------------------------------------------------------
# Formatting and depth profile
# ---------------------------------------------------------------------------


def format_number(value: float) -> str:
    """Format a number compactly for CSS or SVG output."""
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def format_seconds(seconds: float) -> str:
    """Format a CSS time value in seconds."""
    return "0s" if seconds == 0 else f"{format_number(seconds)}s"


def smoothstep(edge0: float, edge1: float, value: float) -> float:
    """Return a smooth interpolation from 0 to 1 between the two edges."""
    if value <= edge0:
        return 0.0
    if value >= edge1:
        return 1.0
    progress = (value - edge0) / (edge1 - edge0)
    return progress * progress * (3.0 - 2.0 * progress)


def plane_scale(depth: float) -> float:
    """Return the perspective scale of a plane at *depth*."""
    beta = 1.0 - 1.0 / DEPTH_RATIO
    return (NEAR_DEPTH / DEPTH_RATIO) / (1.0 - beta * depth)


def plane_opacity(depth: float) -> float:
    """Return the opacity of a plane at *depth*."""
    return smoothstep(0.0, FADE_IN, depth) * (1.0 - smoothstep(FADE_OUT_START, 1.0, depth))


# ---------------------------------------------------------------------------
# Sprite selection and quadrant images
# ---------------------------------------------------------------------------


def encode_webp(image: Image.Image) -> str:
    """Encode *image* as a lossless WebP data URI."""
    buffer = BytesIO()
    image.save(buffer, format="WEBP", lossless=True, quality=100, method=4, exact=True)
    data = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/webp;base64,{data}"


def sample_sprites(paths: list[Path], count: int, rng: random.Random) -> list[Path]:
    """Return *count* distinct sprites sampled deterministically from *paths*."""
    return rng.sample(paths, count)


def split_sprites(sprites: list[Path]) -> list[list[Path]]:
    """Split *sprites* into one batch per plane."""
    assert len(sprites) == TOTAL_SPRITES
    return [list(batch) for batch in batched(sprites, SPRITES_PER_PLANE, strict=True)]


def load_sprite(path: Path) -> Image.Image:
    """Open *path* as RGBA and double small sprites with nearest-neighbor scaling."""
    with Image.open(path) as source:
        sprite = source.convert("RGBA")
    if max(sprite.size) <= SMALL_SPRITE_MAX_SIDE:
        sprite = sprite.resize((sprite.width * 2, sprite.height * 2), Image.Resampling.NEAREST)
    return sprite


def grid_cell_ranges(
    column: int,
    row: int,
    width: int,
    height: int,
) -> tuple[float, float, float, float]:
    """Return the allowed box-position ranges for one plane grid cell."""
    cell_width = PLANE_WIDTH / GRID_COLUMNS
    cell_height = PLANE_HEIGHT / GRID_ROWS
    # Shift cells by half a step so the plane's center lines and wrap edges
    # fall inside cells instead of on cell boundaries.
    cell_x = cell_width / 2 + column * cell_width
    cell_y = cell_height / 2 + row * cell_height
    x_min = cell_x
    x_max = cell_x + cell_width - width
    y_min = cell_y
    y_max = cell_y + cell_height - height
    assert x_min <= x_max and y_min <= y_max
    return x_min, x_max, y_min, y_max


def place_sprite(
    sprite: Image.Image,
    column: int,
    row: int,
    rng: random.Random,
) -> tuple[int, int]:
    """Return a random position for *sprite* inside a stratified grid cell."""
    x_min, x_max, y_min, y_max = grid_cell_ranges(column, row, sprite.width, sprite.height)
    left = round(rng.uniform(x_min, x_max))
    top = round(rng.uniform(y_min, y_max))
    return left, top


def composite_wrapped(canvas: Image.Image, sprite: Image.Image, left: int, top: int) -> None:
    """Composite *sprite* on *canvas*, wrapping it around the image edges."""
    width, height = canvas.size
    left %= width
    top %= height
    canvas.alpha_composite(sprite, (left, top))
    wraps_x = left + sprite.width > width
    wraps_y = top + sprite.height > height
    if wraps_x:
        canvas.alpha_composite(sprite, (left - width, top))
    if wraps_y:
        canvas.alpha_composite(sprite, (left, top - height))
    if wraps_x and wraps_y:
        canvas.alpha_composite(sprite, (left - width, top - height))


def render_plane_quadrants(
    sprite_paths: list[Path],
    rng: random.Random,
) -> list[Image.Image]:
    """Render a toroidal whole-plane image and crop its four quadrant images."""
    assert len(sprite_paths) == SPRITES_PER_PLANE
    plane = Image.new("RGBA", size=(PLANE_WIDTH, PLANE_HEIGHT), color=(0, 0, 0, 0))
    cells = [(column, row) for row in range(GRID_ROWS) for column in range(GRID_COLUMNS)]

    for path, (column, row) in zip(sprite_paths, cells, strict=True):
        sprite = load_sprite(path)
        left, top = place_sprite(sprite, column, row, rng)
        composite_wrapped(plane, sprite, left, top)

    quadrants = []
    for x, y in QUADRANT_POSITIONS:
        offset_x = x * QUADRANT_WIDTH // HALF_WIDTH
        offset_y = y * QUADRANT_HEIGHT // HALF_HEIGHT
        bbox = (offset_x, offset_y, offset_x + QUADRANT_WIDTH, offset_y + QUADRANT_HEIGHT)
        quadrant = plane.crop(bbox)
        quadrants.append(quadrant)

    return quadrants


# ---------------------------------------------------------------------------
# CSS animation
# ---------------------------------------------------------------------------


def keyframe_values(scale: float, alpha: float) -> str:
    """Return the CSS declarations for a plane's scale and opacity."""
    return f"transform: scale({format_number(scale)}); opacity: {format_number(alpha)};"


def plane_delays() -> list[str]:
    """Return the fly-through animation delay for each plane."""
    return [format_seconds(START_DELAY - plane_index * STEP) for plane_index in range(PLANE_COUNT)]


def build_fly_keyframes() -> list[str]:
    """Return the shared 4s fly-through keyframes."""
    lines = ["    @keyframes fly-through {"]
    for depth in DEPTH_STOPS:
        percent = format_number(depth * 100)
        values = keyframe_values(plane_scale(depth), plane_opacity(depth))
        lines.append(f"      {percent}% {{ {values} }}")
    lines.append("    }")
    return lines


def build_visibility_keyframes() -> list[str]:
    """Return the 4s visibility gate keyframes visibility-0 through visibility-16."""
    lines = []
    for shape in range(PLANE_COUNT + 1):
        lines.append(f"    @keyframes visibility-{shape} {{")
        if shape == 0:
            lines.append("      0%, 100% { visibility: hidden; }")
        else:
            cut = shape * 100 / PLANE_COUNT
            if cut >= 100:
                lines.append("      0%, 100% { visibility: visible; }")
            else:
                lines.append("      0% { visibility: visible; }")
                lines.append(f"      {format_number(cut)}%, 100% {{ visibility: hidden; }}")
        lines.append("    }")
    return lines


def build_move_keyframes() -> list[str]:
    """Return the 16s quadrant-translate keyframes for each base quadrant."""
    lines = []
    for quadrant in range(QUADRANTS_PER_PLANE):
        base_x, base_y = QUADRANT_POSITIONS[quadrant]
        lines.append(f"    @keyframes quadrant-move-{quadrant} {{")

        for pass_index, order in enumerate(PASS_QUADRANTS):
            x, y = QUADRANT_POSITIONS[order.index(quadrant)]
            dx = x - base_x
            dy = y - base_y
            stop = (
                "0%, 100%"
                if pass_index == 0
                else (f"{format_number(pass_index * 100 / PASS_COUNT)}%")
            )
            lines.append(
                f"      {stop} {{ transform: translate({format_number(dx)}px, "
                f"{format_number(dy)}px); }}"
            )

        lines.append("    }")

    return lines


def build_style() -> str:
    """Build the CSS animating the quadrant images and plane tiles."""
    lines = [
        "    image {",
        "      image-rendering: pixelated;",
        "    }",
        "",
        "    .tile {",
        f"      transform-origin: {HALF_WIDTH}px {HALF_HEIGHT}px;",
        f"      animation-duration: {format_seconds(DURATION)}, {format_seconds(DURATION)};",
        "      animation-timing-function: linear, step-end;",
        "      animation-iteration-count: infinite;",
        "      opacity: 0;",
        "      visibility: hidden;",
        "    }",
        "",
        "    .quadrant {",
        f"      animation-duration: {format_seconds(LOOP_DURATION)};",
        "      animation-timing-function: step-end;",
        "      animation-iteration-count: infinite;",
        "    }",
        "",
    ]

    lines.extend(
        f"    .move-{quadrant} {{ animation-name: quadrant-move-{quadrant}; }}"
        for quadrant in range(QUADRANTS_PER_PLANE)
    )

    lines.append("")
    delays = plane_delays()
    for plane_index, flight_delay in enumerate(delays):
        lines.append(f"    .plane-{plane_index} {{ animation-delay: {flight_delay}; }}")

    lines.append("")
    for plane_index, flight_delay in enumerate(delays):
        lines.append(
            f"    .gate-a.plane-{plane_index} {{ animation-name: fly-through, "
            f"visibility-{plane_index + 1}; "
            f"animation-delay: {flight_delay}, {flight_delay}; }}"
        )
        lines.append(
            f"    .gate-b.plane-{plane_index} {{ animation-name: fly-through, "
            f"visibility-{PLANE_COUNT - plane_index - 1}; "
            f"animation-delay: {flight_delay}, {format_seconds(STEP)}; }}"
        )

    lines.append("")
    lines.extend(build_fly_keyframes())

    lines.append("")
    lines.extend(build_visibility_keyframes())

    lines.append("")
    lines.extend(build_move_keyframes())

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# SVG document
# ---------------------------------------------------------------------------


def build_svg(quadrant_uris: list[str], style: str, seed: int) -> str:
    """Assemble the final SVG document."""
    assert len(quadrant_uris) == QUADRANT_IMAGE_COUNT

    width = format_number(HALF_WIDTH)
    height = format_number(HALF_HEIGHT)

    defs = []
    for plane_index in range(PLANE_COUNT):
        base = plane_index * QUADRANTS_PER_PLANE
        for quadrant, (x, y) in enumerate(QUADRANT_POSITIONS):
            defs.append(
                f'    <image id="quad-{plane_index}-{quadrant}" '
                f'class="quadrant move-{quadrant} plane-{plane_index}" '
                f'href="{quadrant_uris[base + quadrant]}" '
                f'x="{format_number(x)}" y="{format_number(y)}" '
                f'width="{width}" height="{height}" />'
            )

    uses = []
    for gate in ("gate-a", "gate-b"):
        for plane_index in range(PLANE_COUNT):
            uses.extend(
                f'  <use class="tile {gate} plane-{plane_index}" '
                f'href="#quad-{plane_index}-{quadrant}" />'
                for quadrant in range(QUADRANTS_PER_PLANE)
            )

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" data-seed="{seed}" '
        f'viewBox="0 0 {VIEWBOX_WIDTH} {VIEWBOX_HEIGHT}" '
        f'width="{VIEWBOX_WIDTH}" height="{VIEWBOX_HEIGHT}" style="overflow:hidden;">',
        "  <style>",
        style,
        "  </style>",
        "  <defs>",
        *defs,
        "  </defs>",
        *uses,
        "</svg>",
    ]

    return "\n".join(lines) + "\n"


def make_flythrough_animation(
    input_path: Path,
    output_path: Path,
    seed: int | None,
) -> None:
    """Generate the flythrough SVG from PNG sprites in *input_path*."""
    sprite_paths = sorted(input_path.rglob("*.png"))
    assert len(sprite_paths) >= TOTAL_SPRITES

    if seed is None:
        seed = random.getrandbits(32)

    rng = random.Random(seed)

    sprites = sample_sprites(sprite_paths, TOTAL_SPRITES, rng)
    plane_batches = split_sprites(sprites)

    quadrants = []
    for plane_sprites in plane_batches:
        quadrants += render_plane_quadrants(plane_sprites, rng)

    quadrant_uris = [encode_webp(quadrant) for quadrant in quadrants]
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Cropped sprite fragments end up at the plane's outer edges when quadrants swap.
    # The plane has the same size as the viewport and is scaled about its center, so
    # scale > 1 pushes those edges offscreen (scale == 1 only happens while hidden).
    assert plane_scale(0.0) == 1.0 and plane_opacity(0.0) == 0.0
    assert all(plane_opacity(depth) == 0.0 or plane_scale(depth) > 1.0 for depth in DEPTH_STOPS)

    svg = build_svg(quadrant_uris, build_style(), seed)

    output_path.write_text(svg, encoding="utf-8")
    size_kib = output_path.stat().st_size // 1024

    click.echo(f"Wrote {output_path} ({size_kib} KiB, seed {seed})")


@click.command(name="make-flythrough-animation")
@click.option(
    "--input",
    "input_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path("sprites"),
    show_default=True,
    help="Directory containing PNG sprites.",
)
@click.option(
    "--output",
    "output_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path("flythrough.svg"),
    show_default=True,
    help="Output SVG path.",
)
@click.option(
    "--seed",
    type=int,
    default=None,
    help="RNG seed (omit for a random seed).",
)
def command(input_path: Path, output_path: Path, seed: int | None) -> None:
    """Generate the flythrough animation."""
    try:
        make_flythrough_animation(input_path, output_path, seed)
    except OSError as error:
        raise click.ClickException(str(error)) from error
