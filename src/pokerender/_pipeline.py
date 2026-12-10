"""Sequential execution of sprite tasks."""

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import assert_never

from rich.progress import Progress

from . import gen1, gen2, gen3, gen4
from ._color import GbColorMode, Rgb555ConversionMethod
from ._planning import RenderTask
from ._registry import RendererVersion, get_renderer_info
from ._rendering import RenderedSprite
from ._sources import Source, SourceResolutionError, resolve_source


def _sources_for(version: RendererVersion, japanese_variant: bool) -> tuple[Source, ...]:
    """Return the sources required by a version and its rendering variant."""
    match version, japanese_variant:
        case RendererVersion.RED_BLUE, True:
            return (Source.POKEGREEN,)
        case RendererVersion.RED_BLUE, False:
            return (Source.POKERED,)
        case RendererVersion.YELLOW, _:
            return (Source.POKEYELLOW,)
        case RendererVersion.STADIUM, _:
            return (Source.POKESTADIUM, Source.STADIUM_N64)
        case RendererVersion.GOLD | RendererVersion.SILVER, True:
            return (Source.POKESILVER_JP,)
        case RendererVersion.GOLD | RendererVersion.SILVER, False:
            return (Source.POKEGOLD,)
        case RendererVersion.GOLD_SILVER_SW97, _:
            return (Source.POKEGOLD_SPACEWORLD,)
        case RendererVersion.GOLD_SW99, _:
            return (Source.POKESILVER_SPACEWORLD, Source.GOLD_SW99_GBC)
        case RendererVersion.SILVER_SW99, _:
            return (Source.POKESILVER_SPACEWORLD, Source.SILVER_SW99_GBC)
        case RendererVersion.CRYSTAL, _:
            return (Source.POKECRYSTAL,)
        case RendererVersion.EMERALD, _:
            return (Source.POKEEMERALD,)
        case RendererVersion.FIRERED_LEAFGREEN, _:
            return (Source.POKEFIRERED,)
        case RendererVersion.RUBY_SAPPHIRE, _:
            return (Source.POKERUBY,)
        case RendererVersion.HEARTGOLD_SOULSILVER, _:
            return (Source.POKEHEARTGOLD,)
        case RendererVersion.DIAMOND_PEARL, _:
            return (Source.POKEDIAMOND,)
        case RendererVersion.PLATINUM, _:
            return (Source.POKEPLATINUM,)
        case _:
            assert_never((version, japanese_variant))


def _render_one(
    task: RenderTask,
    sources: Mapping[Source, Path],
    japanese_variant: bool,
    no_animation: bool,
    rgb555_conversion_method: Rgb555ConversionMethod,
    no_added_transparency: bool,
    no_added_padding: bool,
    gb_color_mode: GbColorMode,
    no_fixed_palette: bool,
) -> RenderedSprite:
    """Render exactly one task using its renderer-specific source."""
    match task.version:
        case RendererVersion.RED_BLUE:
            source = Source.POKEGREEN if japanese_variant else Source.POKERED
            result = gen1.core.red_blue.render(
                task.sprite,
                pokered=sources[source],
                japanese_variant=japanese_variant,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.YELLOW:
            result = gen1.core.yellow.render(
                task.sprite,
                pokeyellow=sources[Source.POKEYELLOW],
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.STADIUM:
            result = gen1.side.stadium.render(
                task.sprite,
                pokestadium=sources[Source.POKESTADIUM],
                stadium_n64=sources[Source.STADIUM_N64],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.GOLD:
            source = Source.POKESILVER_JP if japanese_variant else Source.POKEGOLD
            result = gen2.core.gold.render(
                task.sprite,
                pokegold=sources[source],
                japanese_variant=japanese_variant,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.GOLD_SILVER_SW97:
            result = gen2.demo.gold_silver_sw97.render(
                task.sprite,
                pokegold_spaceworld=sources[Source.POKEGOLD_SPACEWORLD],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                no_fixed_palette=no_fixed_palette,
            )
        case RendererVersion.GOLD_SW99:
            result = gen2.demo.gold_sw99.render(
                task.sprite,
                pokesilver_spaceworld=sources[Source.POKESILVER_SPACEWORLD],
                gold_sw99_gbc=sources[Source.GOLD_SW99_GBC],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                no_fixed_palette=no_fixed_palette,
            )
        case RendererVersion.SILVER_SW99:
            result = gen2.demo.silver_sw99.render(
                task.sprite,
                pokesilver_spaceworld=sources[Source.POKESILVER_SPACEWORLD],
                silver_sw99_gbc=sources[Source.SILVER_SW99_GBC],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                no_fixed_palette=no_fixed_palette,
            )
        case RendererVersion.SILVER:
            source = Source.POKESILVER_JP if japanese_variant else Source.POKEGOLD
            result = gen2.core.silver.render(
                task.sprite,
                pokegold=sources[source],
                japanese_variant=japanese_variant,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.CRYSTAL:
            result = gen2.core.crystal.render(
                task.sprite,
                pokecrystal=sources[Source.POKECRYSTAL],
                japanese_variant=japanese_variant,
                no_animation=no_animation,
                rgb555_conversion_method=rgb555_conversion_method,
                no_added_transparency=no_added_transparency,
                no_added_padding=no_added_padding,
                gb_color_mode=gb_color_mode,
                no_fixed_palette=no_fixed_palette,
            )
        case RendererVersion.EMERALD:
            result = gen3.core.emerald.render(
                task.sprite,
                pokeemerald=sources[Source.POKEEMERALD],
                no_animation=no_animation,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.FIRERED_LEAFGREEN:
            result = gen3.core.firered_leafgreen.render(
                task.sprite,
                pokefirered=sources[Source.POKEFIRERED],
                no_animation=no_animation,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.RUBY_SAPPHIRE:
            result = gen3.core.ruby_sapphire.render(
                task.sprite,
                pokeruby=sources[Source.POKERUBY],
                japanese_variant=japanese_variant,
                no_animation=no_animation,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.HEARTGOLD_SOULSILVER:
            result = gen4.core.heartgold_soulsilver.render(
                task.sprite,
                pokeheartgold=sources[Source.POKEHEARTGOLD],
                no_animation=no_animation,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.DIAMOND_PEARL:
            result = gen4.core.diamond_pearl.render(
                task.sprite,
                pokediamond=sources[Source.POKEDIAMOND],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.PLATINUM:
            result = gen4.core.platinum.render(
                task.sprite,
                pokeplatinum=sources[Source.POKEPLATINUM],
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case _:
            assert_never(task.version)

    return result


def _destination(
    task: RenderTask,
    output: Path | None,
    strip_components: int,
    output_as_file: bool,
) -> Path:
    """Return the PNG destination path for a rendered task."""
    if not 0 <= strip_components <= 5:
        raise ValueError(f"strip_components must be between 0 and 5: {strip_components}")

    if output_as_file:
        if output is not None:
            return output
        return Path(task.slug).with_suffix(".png")

    if output is None:
        output = Path("sprites")

    path_parts = task.path.split("/")
    relative_parts = path_parts[strip_components:]

    return output.joinpath(*relative_parts).with_suffix(".png")


def run(
    tasks: Iterable[RenderTask],
    source_overrides: dict[Source, Path] | None = None,
    *,
    progress: Progress,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    japanese_variant: bool = False,
    no_animation: bool = False,
    output: Path | None = None,
    strip_components: int = 0,
    output_as_file: bool = False,
    no_added_transparency: bool = False,
    no_added_padding: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    no_fixed_palette: bool = False,
) -> list[SourceResolutionError]:
    """Resolve sources before executing available tasks sequentially."""
    task_list = list(tasks)

    if not task_list:
        return []

    sources_by_version: dict[RendererVersion, tuple[Source, ...]] = {}
    for task in task_list:
        if task.version in sources_by_version:
            continue
        sources_by_version[task.version] = _sources_for(task.version, japanese_variant)

    unique_sources = {source for sources in sources_by_version.values() for source in sources}

    overrides = source_overrides or {}
    resolved_sources: dict[Source, Path | SourceResolutionError] = {}

    source_task = progress.add_task(
        "Preparing game data to render sprites", total=len(unique_sources), kind="source", status=""
    )

    for source in unique_sources:
        source_path = overrides.get(source)
        try:
            resolved_sources[source] = resolve_source(source, progress, source_path=source_path)
        except SourceResolutionError as error:
            resolved_sources[source] = error
        progress.advance(source_task)

    unavailable_versions: set[RendererVersion] = set()
    source_paths: dict[Source, Path] = {}
    render_errors: list[SourceResolutionError] = []
    for version, sources in sources_by_version.items():
        info = get_renderer_info(version)
        slug = f"{info.generation}/{info.series}/{version}"
        for source in sources:
            result = resolved_sources[source]
            if isinstance(result, SourceResolutionError):
                unavailable_versions.add(version)
                render_errors.append(SourceResolutionError(result.source, slug, result.detail))
            elif source not in source_paths:
                source_paths[source] = result

    status = "[yellow]PARTIAL[/yellow]" if render_errors else "[green]OK[/green]"
    progress.update(source_task, status=status)

    render_tasks = [task for task in task_list if task.version not in unavailable_versions]

    if not render_tasks:
        return render_errors

    render_task = progress.add_task(
        "Rendering and saving sprite images", total=len(render_tasks), kind="render", status=""
    )

    for task in render_tasks:
        destination = _destination(task, output, strip_components, output_as_file)
        result = _render_one(
            task,
            source_paths,
            japanese_variant,
            no_animation,
            rgb555_conversion_method,
            no_added_transparency,
            no_added_padding,
            gb_color_mode,
            no_fixed_palette,
        )
        destination.parent.mkdir(parents=True, exist_ok=True)
        result.save_to(destination)
        progress.advance(render_task)

    progress.update(render_task, status="[green]OK[/green]")
    return render_errors
