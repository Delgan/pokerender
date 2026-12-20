"""Execution of sprite tasks, either sequentially or in a worker pool."""

from collections.abc import Iterable, Iterator, Mapping
from functools import partial
from multiprocessing import Pool
from pathlib import Path
from typing import assert_never

from rich.progress import Progress

from . import gen1, gen2, gen3, gen4
from ._color import GbColorMode, Rgb555ConversionMethod
from ._planning import RenderTask
from ._regions import Region
from ._registry import RendererVersion, get_renderer_info
from ._rendering import RenderedSprite
from ._sources import Source, SourceResolutionError, resolve_source


def _sources_for(version: RendererVersion, region: Region) -> tuple[Source, ...]:
    """Return the sources required by a version and its rendering region."""
    match version, region:
        case RendererVersion.RED_BLUE, _:
            return (Source.POKERED,)
        case RendererVersion.RED_GREEN, _:
            return (Source.POKEGREEN,)
        case RendererVersion.YELLOW, _:
            return (Source.POKEYELLOW,)
        case RendererVersion.STADIUM, _:
            return (Source.POKESTADIUM, Source.STADIUM_N64)
        case RendererVersion.GOLD | RendererVersion.SILVER, Region.JAPANESE:
            return (Source.POKESILVER_JP,)
        case RendererVersion.GOLD | RendererVersion.SILVER, Region.INTERNATIONAL:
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
            assert_never((version, region))


def _render_one(
    task: RenderTask,
    sources: Mapping[Source, Path],
    gb_color_mode: GbColorMode,
    rgb555_conversion_method: Rgb555ConversionMethod,
    region: Region,
    animated: bool,
    added_transparency: bool,
    added_padding: bool,
    fixed_palette: bool,
) -> RenderedSprite:
    """Render exactly one task using its renderer-specific source."""
    match task.version:
        case RendererVersion.RED_BLUE:
            result = gen1.core.red_blue.render(
                task.sprite,
                pokered=sources[Source.POKERED],
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.RED_GREEN:
            result = gen1.core.red_green.render(
                task.sprite,
                pokegreen=sources[Source.POKEGREEN],
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.YELLOW:
            result = gen1.core.yellow.render(
                task.sprite,
                pokeyellow=sources[Source.POKEYELLOW],
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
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
            source = Source.POKESILVER_JP if region is Region.JAPANESE else Source.POKEGOLD
            result = gen2.core.gold.render(
                task.sprite,
                pokegold=sources[source],
                region=region,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.GOLD_SILVER_SW97:
            result = gen2.demo.gold_silver_sw97.render(
                task.sprite,
                pokegold_spaceworld=sources[Source.POKEGOLD_SPACEWORLD],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                fixed_palette=fixed_palette,
            )
        case RendererVersion.GOLD_SW99:
            result = gen2.demo.gold_sw99.render(
                task.sprite,
                pokesilver_spaceworld=sources[Source.POKESILVER_SPACEWORLD],
                gold_sw99_gbc=sources[Source.GOLD_SW99_GBC],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                fixed_palette=fixed_palette,
            )
        case RendererVersion.SILVER_SW99:
            result = gen2.demo.silver_sw99.render(
                task.sprite,
                pokesilver_spaceworld=sources[Source.POKESILVER_SPACEWORLD],
                silver_sw99_gbc=sources[Source.SILVER_SW99_GBC],
                gb_color_mode=gb_color_mode,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                fixed_palette=fixed_palette,
            )
        case RendererVersion.SILVER:
            source = Source.POKESILVER_JP if region is Region.JAPANESE else Source.POKEGOLD
            result = gen2.core.silver.render(
                task.sprite,
                pokegold=sources[source],
                region=region,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                gb_color_mode=gb_color_mode,
            )
        case RendererVersion.CRYSTAL:
            result = gen2.core.crystal.render(
                task.sprite,
                pokecrystal=sources[Source.POKECRYSTAL],
                region=region,
                animated=animated,
                rgb555_conversion_method=rgb555_conversion_method,
                added_transparency=added_transparency,
                added_padding=added_padding,
                gb_color_mode=gb_color_mode,
                fixed_palette=fixed_palette,
            )
        case RendererVersion.EMERALD:
            result = gen3.core.emerald.render(
                task.sprite,
                pokeemerald=sources[Source.POKEEMERALD],
                animated=animated,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.FIRERED_LEAFGREEN:
            result = gen3.core.firered_leafgreen.render(
                task.sprite,
                pokefirered=sources[Source.POKEFIRERED],
                animated=animated,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.RUBY_SAPPHIRE:
            result = gen3.core.ruby_sapphire.render(
                task.sprite,
                pokeruby=sources[Source.POKERUBY],
                region=region,
                animated=animated,
                rgb555_conversion_method=rgb555_conversion_method,
            )
        case RendererVersion.HEARTGOLD_SOULSILVER:
            result = gen4.core.heartgold_soulsilver.render(
                task.sprite,
                pokeheartgold=sources[Source.POKEHEARTGOLD],
                animated=animated,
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
    output: Path | None = None,
    strip_components: int = 0,
    output_as_file: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    rgb555_conversion_method: Rgb555ConversionMethod = Rgb555ConversionMethod.SCALE_ROUND,
    region: Region = Region.INTERNATIONAL,
    animated: bool = True,
    added_transparency: bool = True,
    added_padding: bool = True,
    fixed_palette: bool = False,
    workers: int | None = None,
) -> list[SourceResolutionError]:
    """Resolve sources before executing available tasks in the main thread or a worker pool."""
    task_list = list(tasks)

    if not task_list:
        return []

    sources_by_version: dict[RendererVersion, tuple[Source, ...]] = {}
    for task in task_list:
        if task.version in sources_by_version:
            continue
        sources_by_version[task.version] = _sources_for(task.version, region)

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

    render_one = partial(
        _render_one,
        sources=source_paths,
        gb_color_mode=gb_color_mode,
        rgb555_conversion_method=rgb555_conversion_method,
        region=region,
        animated=animated,
        added_transparency=added_transparency,
        added_padding=added_padding,
        fixed_palette=fixed_palette,
    )

    def _render_sprites() -> Iterator[RenderedSprite]:
        if workers is None:
            yield from map(render_one, render_tasks)
        else:
            with Pool(processes=workers) as pool:
                yield from pool.imap(render_one, render_tasks, chunksize=1)

    sprites = _render_sprites()

    for task, result in zip(render_tasks, sprites, strict=True):
        destination = _destination(task, output, strip_components, output_as_file)
        destination.parent.mkdir(parents=True, exist_ok=True)
        result.save_to(destination)
        progress.advance(render_task)

    progress.update(render_task, status="[green]OK[/green]")
    return render_errors
