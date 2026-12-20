"""Command-line interface for pokerender."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import click
from rich.console import Console

from ._cli_display import show_catalog, show_tree
from ._color import GbColorMode, Rgb555ConversionMethod
from ._downloader import clear_cache
from ._pipeline import run
from ._planning import (
    RenderTask,
    filter_sprite_tasks,
    plan_all_sprites,
    plan_category_sprites,
    plan_family_sprites,
    plan_gen_sprites,
    plan_series_sprites,
    plan_version_sprites,
    supported_categories,
    supported_families,
    supported_generations,
    supported_series,
    supported_versions,
)
from ._progress import create_progress
from ._regions import Region
from ._registry import RendererGeneration, RendererSeries, RendererVersion
from ._sources import Source, SourceResolutionError, prefetch_all_sources
from .assets import AssetFamily, SpriteCategory
from .catalog import Catalog, load_catalog


@dataclass(frozen=True, slots=True)
class CliContext:
    """State shared by all CLI commands."""

    catalog: Catalog
    source_overrides: dict[Source, Path]
    output: Path | None
    filters: tuple[str, ...]
    gb_color_mode: GbColorMode
    rgb555_conversion_method: Rgb555ConversionMethod
    region: Region
    animated: bool
    added_transparency: bool
    added_padding: bool
    fixed_palette: bool
    fail_on_partial: bool
    workers: int | None


_pass_cli_context = click.make_pass_decorator(CliContext)


def _echo_source_errors(
    errors: Iterable[SourceResolutionError],
    *,
    summary: str,
    severity: str,
    color: str,
) -> None:
    """Display a summary followed by one line per source-resolution issue."""
    click.echo(f"{click.style(f'{severity}: ', fg=color, bold=True)}{summary}", err=True)
    for error in errors:
        detail = " ".join(error.detail.split())
        click.echo(f"  - {click.style(error.title, bold=True)}: {detail}", err=True)


def _run_planner(
    planner: Iterable[RenderTask],
    source_overrides: dict[Source, Path],
    output: Path | None,
    filters: tuple[str, ...],
    *,
    strip_components: int,
    output_as_file: bool = False,
    gb_color_mode: GbColorMode = GbColorMode.AUTO,
    rgb555_conversion_method: Rgb555ConversionMethod,
    region: Region,
    animated: bool,
    added_transparency: bool = True,
    added_padding: bool = True,
    fixed_palette: bool = False,
    fail_on_source_error: bool = False,
    workers: int | None = None,
) -> None:
    """Plan, filter, and run tasks, converting planning errors for the CLI."""
    try:
        tasks = list(filter_sprite_tasks(planner, filters))
    except ValueError as error:
        raise click.ClickException(str(error)) from error

    console = Console()

    with create_progress(console) as progress:
        source_errors = run(
            tasks,
            source_overrides,
            progress=progress,
            output=output,
            strip_components=strip_components,
            output_as_file=output_as_file,
            gb_color_mode=gb_color_mode,
            rgb555_conversion_method=rgb555_conversion_method,
            region=region,
            animated=animated,
            added_transparency=added_transparency,
            added_padding=added_padding,
            fixed_palette=fixed_palette,
            workers=workers,
        )

    if source_errors:
        severity, color = ("Error", "red") if fail_on_source_error else ("Warning", "yellow")
        _echo_source_errors(
            source_errors,
            summary="Not all sprites could be rendered due to the following issues:",
            severity=severity,
            color=color,
        )
        if fail_on_source_error:
            raise click.exceptions.Exit(1)


def _source_overrides(paths: dict[str, Path | None]) -> dict[Source, Path]:
    """Map local source CLI arguments to their source identifiers."""
    source_options = {
        "pokered_path": Source.POKERED,
        "pokegreen_path": Source.POKEGREEN,
        "pokeyellow_path": Source.POKEYELLOW,
        "pokegold_path": Source.POKEGOLD,
        "pokegold_spaceworld_path": Source.POKEGOLD_SPACEWORLD,
        "pokesilver_spaceworld_path": Source.POKESILVER_SPACEWORLD,
        "silver_sw99_gbc_path": Source.SILVER_SW99_GBC,
        "gold_sw99_gbc_path": Source.GOLD_SW99_GBC,
        "pokesilver_path": Source.POKESILVER_JP,
        "pokecrystal_path": Source.POKECRYSTAL,
        "pokeruby_path": Source.POKERUBY,
        "pokefirered_path": Source.POKEFIRERED,
        "pokeemerald_path": Source.POKEEMERALD,
        "pokeheartgold_path": Source.POKEHEARTGOLD,
        "pokediamond_path": Source.POKEDIAMOND,
        "pokeplatinum_path": Source.POKEPLATINUM,
        "pokestadium_path": Source.POKESTADIUM,
        "stadium_n64_path": Source.STADIUM_N64,
    }
    overrides = {}
    for option, source in source_options.items():
        path = paths[option]
        if path is not None:
            overrides[source] = path
    return overrides


def _category_command(
    version: RendererVersion,
    family: AssetFamily,
    category: SpriteCategory,
) -> click.Command:
    @click.command(
        name=str(category),
        help=(
            f"Render every sprite in the {str(category)!r} category, "
            "or choose a SLUG to render one sprite."
        ),
        short_help="Render sprites from this category.",
    )
    @click.argument("slug", required=False)
    @_pass_cli_context
    def category_command(state: CliContext, slug: str | None) -> None:
        planner = plan_category_sprites(
            catalog=state.catalog,
            version=version,
            family=family,
            category=category,
            slug=slug,
        )
        _run_planner(
            planner=planner,
            source_overrides=state.source_overrides,
            output=state.output,
            filters=state.filters,
            strip_components=5,
            output_as_file=slug is not None,
            gb_color_mode=state.gb_color_mode,
            rgb555_conversion_method=state.rgb555_conversion_method,
            region=state.region,
            animated=state.animated,
            added_transparency=state.added_transparency,
            added_padding=state.added_padding,
            fixed_palette=state.fixed_palette,
            fail_on_source_error=True,
            workers=state.workers,
        )

    return category_command


def _family_command(version: RendererVersion, family: AssetFamily) -> click.Group:
    @click.group(
        name=str(family),
        invoke_without_command=True,
        subcommand_metavar="CATEGORY",
        help=f"Render every {family} sprite in {version.title()}, or choose a CATEGORY.",
        short_help=f"Render {family} sprites.",
    )
    @_pass_cli_context
    def group(state: CliContext) -> None:
        if click.get_current_context().invoked_subcommand is None:
            planner = plan_family_sprites(
                catalog=state.catalog,
                version=version,
                family=family,
            )
            _run_planner(
                planner=planner,
                source_overrides=state.source_overrides,
                output=state.output,
                filters=state.filters,
                strip_components=4,
                gb_color_mode=state.gb_color_mode,
                rgb555_conversion_method=state.rgb555_conversion_method,
                region=state.region,
                animated=state.animated,
                added_transparency=state.added_transparency,
                added_padding=state.added_padding,
                fixed_palette=state.fixed_palette,
                fail_on_source_error=True,
                workers=state.workers,
            )

    for category in supported_categories(version, family):
        group.add_command(_category_command(version, family, category))
    return group


def _version_command(version: RendererVersion) -> click.Group:
    @click.group(
        name=str(version),
        invoke_without_command=True,
        subcommand_metavar="FAMILY",
        help=f"Render every sprite in the {version.title()!r} version, or choose a FAMILY.",
        short_help="Render sprites from this version.",
    )
    @_pass_cli_context
    def group(state: CliContext) -> None:
        if click.get_current_context().invoked_subcommand is None:
            planner = plan_version_sprites(
                catalog=state.catalog,
                version=version,
            )
            _run_planner(
                planner=planner,
                source_overrides=state.source_overrides,
                output=state.output,
                filters=state.filters,
                strip_components=3,
                gb_color_mode=state.gb_color_mode,
                rgb555_conversion_method=state.rgb555_conversion_method,
                region=state.region,
                animated=state.animated,
                added_transparency=state.added_transparency,
                added_padding=state.added_padding,
                fixed_palette=state.fixed_palette,
                fail_on_source_error=True,
                workers=state.workers,
            )

    for family in supported_families(version):
        group.add_command(_family_command(version, family))
    return group


def _series_command(generation: RendererGeneration, series: RendererSeries) -> click.Group:
    @click.group(
        name=str(series),
        invoke_without_command=True,
        subcommand_metavar="VERSION",
        help=f"Render every sprite in the {series} series of {generation}, or choose a VERSION.",
        short_help=f"Render sprites from the {series} series.",
    )
    @_pass_cli_context
    def group(state: CliContext) -> None:
        if click.get_current_context().invoked_subcommand is None:
            planner = plan_series_sprites(
                catalog=state.catalog,
                generation=generation,
                series=series,
            )
            _run_planner(
                planner=planner,
                source_overrides=state.source_overrides,
                output=state.output,
                filters=state.filters,
                strip_components=2,
                gb_color_mode=state.gb_color_mode,
                rgb555_conversion_method=state.rgb555_conversion_method,
                region=state.region,
                animated=state.animated,
                added_transparency=state.added_transparency,
                added_padding=state.added_padding,
                fixed_palette=state.fixed_palette,
                fail_on_source_error=state.fail_on_partial,
                workers=state.workers,
            )

    for version in supported_versions(generation, series):
        group.add_command(_version_command(version))
    return group


def _generation_command(generation: RendererGeneration) -> click.Group:
    @click.group(
        name=str(generation),
        invoke_without_command=True,
        subcommand_metavar="SERIES",
        help=f"Render every sprite in {generation}, or choose a SERIES.",
        short_help="Render sprites from this generation.",
    )
    @_pass_cli_context
    def group(state: CliContext) -> None:
        if click.get_current_context().invoked_subcommand is None:
            planner = plan_gen_sprites(
                catalog=state.catalog,
                generation=generation,
            )
            _run_planner(
                planner=planner,
                source_overrides=state.source_overrides,
                output=state.output,
                filters=state.filters,
                strip_components=1,
                gb_color_mode=state.gb_color_mode,
                rgb555_conversion_method=state.rgb555_conversion_method,
                region=state.region,
                animated=state.animated,
                added_transparency=state.added_transparency,
                added_padding=state.added_padding,
                fixed_palette=state.fixed_palette,
                fail_on_source_error=state.fail_on_partial,
                workers=state.workers,
            )

    for series in supported_series(generation):
        group.add_command(_series_command(generation, series))
    return group


def _main_command() -> click.Group:
    @click.group(
        context_settings={"auto_envvar_prefix": "POKERENDER"},
        invoke_without_command=True,
        subcommand_metavar="GENERATION",
        help="Render every available sprite, or choose a GENERATION.",
    )
    @click.option(
        "--output",
        type=click.Path(path_type=Path),
        metavar="PATH",
        help=(
            "Write generated sprite(s) to PATH. The output layout follows the depth of the "
            "selected command. Defaults to ./sprites for collections."
        ),
    )
    @click.option(
        "--filter",
        "filters",
        multiple=True,
        metavar="GLOB",
        help=(
            "Only render sprites whose canonical path matches GLOB. Canonical paths are of the form"
            " GENERATION/SERIES/VERSION/FAMILY/CATEGORY/SLUG. Prefix GLOB with ! to exclude"
            " matches. Repeat to add patterns."
        ),
    )
    @click.option(
        "--gb-color-mode",
        type=click.Choice(GbColorMode, case_sensitive=False),
        default=GbColorMode.AUTO.name.lower(),
        show_default=True,
        help=("Select desired Game Boy rendering colors where supported."),
    )
    @click.option(
        "--rgb555-conversion-method",
        type=click.Choice(Rgb555ConversionMethod, case_sensitive=False),
        default=Rgb555ConversionMethod.SCALE_ROUND.name.lower(),
        show_default=True,
        help="Method for converting RGB555 colors to RGB888.",
    )
    @click.option(
        "--region",
        type=click.Choice(Region, case_sensitive=False),
        default=Region.INTERNATIONAL.name.lower(),
        show_default=True,
        help="Select the region-specific data to use where available.",
    )
    @click.option(
        "--animated",
        type=bool,
        default=True,
        show_default=True,
        help="Render animated sprites, when animations are available.",
    )
    @click.option(
        "--added-transparency",
        type=bool,
        default=True,
        show_default=True,
        help="Replace older-generation sprite backgrounds with transparency.",
    )
    @click.option(
        "--added-padding",
        type=bool,
        default=True,
        show_default=True,
        help="Pad sprites to their expected dimensions for placement.",
    )
    @click.option(
        "--fixed-palette",
        type=bool,
        default=False,
        show_default=True,
        help="Apply fixed-palette handling where applicable.",
    )
    @click.option(
        "--pokered-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokered checkout instead of downloading it.",
    )
    @click.option(
        "--pokegreen-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokegreen checkout for Red/Green instead of downloading it.",
    )
    @click.option(
        "--pokeyellow-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokeyellow checkout instead of downloading it.",
    )
    @click.option(
        "--pokegold-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokegold checkout instead of downloading it.",
    )
    @click.option(
        "--pokesilver-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokesilver checkout instead of downloading it.",
    )
    @click.option(
        "--pokecrystal-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokecrystal checkout instead of downloading it.",
    )
    @click.option(
        "--pokeruby-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokeruby checkout instead of downloading it.",
    )
    @click.option(
        "--pokefirered-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokefirered checkout instead of downloading it.",
    )
    @click.option(
        "--pokeemerald-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokeemerald checkout instead of downloading it.",
    )
    @click.option(
        "--pokegold-spaceworld-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokegold-spaceworld checkout instead of downloading it.",
    )
    @click.option(
        "--pokesilver-spaceworld-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokesilver Spaceworld '99 checkout instead of downloading it.",
    )
    @click.option(
        "--silver-sw99-gbc-path",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        metavar="ROM",
        help="Path to a Pokémon Silver Spaceworld '99 ROM dump.",
        show_envvar=True,
    )
    @click.option(
        "--gold-sw99-gbc-path",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        metavar="ROM",
        help="Path to a Pokémon Gold Spaceworld '99 ROM dump.",
        show_envvar=True,
    )
    @click.option(
        "--pokeheartgold-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokeheartgold checkout instead of downloading it.",
    )
    @click.option(
        "--pokediamond-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokediamond checkout instead of downloading it.",
    )
    @click.option(
        "--pokeplatinum-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokeplatinum checkout instead of downloading it.",
    )
    @click.option(
        "--pokestadium-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokestadium checkout instead of downloading it.",
    )
    @click.option(
        "--stadium-n64-path",
        type=click.Path(exists=True, dir_okay=False, path_type=Path),
        metavar="ROM",
        help="Path to a local Pokémon Stadium (N64) ROM dump.",
        show_envvar=True,
    )
    @click.option(
        "--workers",
        type=click.IntRange(min=1),
        metavar="N",
        default=None,
        help="Render sprites using N worker processes. Defaults to rendering in the main thread.",
    )
    @click.option(
        "--fail-on-partial",
        is_flag=True,
        help=(
            "Exit with a non-zero status if a source is unavailable during a bulk render spanning "
            "multiple versions (single-version commands always treat source errors as fatal)."
        ),
    )
    @click.option(
        "--show-tree",
        "show_tree_action",
        is_flag=True,
        help="Display the tree of available sprites and exit.",
    )
    @click.option(
        "--show-catalog",
        "show_catalog_action",
        is_flag=True,
        help="Display the available asset catalogs and exit.",
    )
    @click.option(
        "--prefetch-sources",
        "prefetch_sources_action",
        is_flag=True,
        help="Download all game sources and exit.",
    )
    @click.option(
        "--clear-cache",
        "clear_cache_action",
        is_flag=True,
        help="Clear the source cache and exit.",
    )
    @click.pass_context
    def main(
        ctx: click.Context,
        output: Path,
        filters: tuple[str, ...],
        gb_color_mode: GbColorMode,
        rgb555_conversion_method: Rgb555ConversionMethod,
        region: Region,
        animated: bool,
        added_transparency: bool,
        added_padding: bool,
        fixed_palette: bool,
        fail_on_partial: bool,
        workers: int | None,
        show_tree_action: bool,
        show_catalog_action: bool,
        prefetch_sources_action: bool,
        clear_cache_action: bool,
        **paths: Path | None,
    ) -> None:
        if clear_cache_action:
            clear_cache()
            ctx.exit()
        if prefetch_sources_action:
            with create_progress(Console()) as progress:
                failures = prefetch_all_sources(progress)
            if failures:
                _echo_source_errors(
                    failures,
                    summary="Not all sources could be prefetched due to the following issues:",
                    severity="Error",
                    color="red",
                )
                raise click.exceptions.Exit(1)
            ctx.exit()
        catalog = load_catalog()
        if show_catalog_action:
            show_catalog(catalog, Console())
            ctx.exit()
        if show_tree_action:
            show_tree(catalog, Console())
            ctx.exit()
        ctx.obj = CliContext(
            catalog=catalog,
            source_overrides=_source_overrides(paths),
            output=output,
            filters=filters,
            gb_color_mode=gb_color_mode,
            rgb555_conversion_method=rgb555_conversion_method,
            region=region,
            animated=animated,
            added_transparency=added_transparency,
            added_padding=added_padding,
            fixed_palette=fixed_palette,
            fail_on_partial=fail_on_partial,
            workers=workers,
        )
        if ctx.invoked_subcommand is None:
            planner = plan_all_sprites(
                catalog=ctx.obj.catalog,
            )
            _run_planner(
                planner=planner,
                source_overrides=ctx.obj.source_overrides,
                output=ctx.obj.output,
                filters=ctx.obj.filters,
                strip_components=0,
                gb_color_mode=ctx.obj.gb_color_mode,
                rgb555_conversion_method=ctx.obj.rgb555_conversion_method,
                region=ctx.obj.region,
                animated=ctx.obj.animated,
                added_transparency=ctx.obj.added_transparency,
                added_padding=ctx.obj.added_padding,
                fixed_palette=ctx.obj.fixed_palette,
                fail_on_source_error=ctx.obj.fail_on_partial,
                workers=ctx.obj.workers,
            )

    for generation in supported_generations():
        main.add_command(_generation_command(generation))

    return main


main = _main_command()
