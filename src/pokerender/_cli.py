"""Command-line interface for pokerender."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import click
from rich.console import Console
from rich.progress import Progress
from rich.text import Text
from rich.tree import Tree

from ._pipeline import run
from ._planning import (
    SpriteTask,
    filter_sprite_tasks,
    plan_all_sprites,
    plan_category_sprites,
    plan_gen_sprites,
    plan_version_sprites,
    supported_categories,
    supported_generations,
    supported_versions,
)
from ._progress import progress_columns
from ._sources import clear_cache
from .catalog import Pokemon, load_pokemon_catalog


@dataclass(frozen=True, slots=True)
class CliContext:
    """State shared by all CLI commands."""

    catalog: list[Pokemon]
    source_overrides: dict[str, Path]
    filters: tuple[str, ...]
    output: Path | None
    gif: bool


def _show_tree(catalog: list[Pokemon]) -> None:
    """Display the hierarchy of available sprites and category counts."""
    tasks = list(plan_all_sprites(catalog=catalog))
    counts = {(task.generation, task.version, task.category): 0 for task in tasks}
    for task in tasks:
        counts[task.generation, task.version, task.category] += 1

    tree = Tree(Text(".", style="bold cyan"), guide_style="dim white")
    for generation in supported_generations():
        generation_branch = tree.add(Text(f"gen{generation}", style="bold blue"))
        for version in supported_versions(generation):
            version_branch = generation_branch.add(Text(version, style="green"))
            for category in supported_categories(generation, version):
                count = counts.get((generation, version, category), 0)
                label = Text(category, style="white")
                label.append(f" ({count})", style="dim")
                version_branch.add(label)

    Console().print(tree)


def _run_planner(
    planner: Iterable[SpriteTask],
    source_overrides: dict[str, Path],
    filters: tuple[str, ...],
    output: Path | None,
    strip_components: int,
    output_as_file: bool = False,
    gif: bool = False,
) -> None:
    """Plan, filter, and run tasks, converting planning errors for the CLI."""
    try:
        tasks = list(filter_sprite_tasks(planner, filters))
    except ValueError as error:
        raise click.ClickException(str(error)) from error

    progress = Progress(*progress_columns())
    progress.start()

    try:
        run(
            tasks,
            source_overrides,
            output=output,
            strip_components=strip_components,
            output_as_file=output_as_file,
            gif=gif,
            progress=progress,
        )
    finally:
        progress.stop()


def _category_command(generation: int, version: str, category: str) -> click.Command:
    @click.command(
        name=category,
        help=(
            f"Render every sprite in the {category!r} category, "
            "or choose a SLUG to render one sprite."
        ),
        short_help="Render sprites from this category.",
    )
    @click.argument("slug", required=False)
    @click.pass_context
    def category_command(ctx: click.Context, slug: str | None) -> None:
        state: CliContext = ctx.find_root().obj
        planner = plan_category_sprites(
            catalog=state.catalog,
            generation=generation,
            version=version,
            category=category,
            slug=slug,
        )
        _run_planner(
            planner,
            state.source_overrides,
            state.filters,
            state.output,
            strip_components=3,
            output_as_file=slug is not None,
            gif=state.gif,
        )

    return category_command


def _version_command(generation: int, version: str) -> click.Group:
    @click.group(
        name=version,
        invoke_without_command=True,
        subcommand_metavar="CATEGORY",
        help=f"Render every sprite in the {version.title()!r} version, or choose a CATEGORY.",
        short_help="Render sprites from this version.",
    )
    @click.pass_context
    def group(ctx: click.Context) -> None:
        if ctx.invoked_subcommand is None:
            state: CliContext = ctx.find_root().obj
            planner = plan_version_sprites(
                catalog=state.catalog,
                generation=generation,
                version=version,
            )
            _run_planner(
                planner,
                state.source_overrides,
                state.filters,
                state.output,
                strip_components=2,
                gif=state.gif,
            )

    for category in supported_categories(generation, version):
        group.add_command(_category_command(generation, version, category))
    return group


def _generation_command(generation: int) -> click.Group:
    @click.group(
        name=f"gen{generation}",
        invoke_without_command=True,
        subcommand_metavar="VERSION",
        help=f"Render every Pokémon sprite in generation {generation}, or choose a VERSION.",
        short_help="Render sprites from this generation.",
    )
    @click.pass_context
    def group(ctx: click.Context) -> None:
        if ctx.invoked_subcommand is None:
            state: CliContext = ctx.find_root().obj
            planner = plan_gen_sprites(
                catalog=state.catalog,
                generation=generation,
            )
            _run_planner(
                planner,
                state.source_overrides,
                state.filters,
                state.output,
                strip_components=1,
                gif=state.gif,
            )

    for version in supported_versions(generation):
        group.add_command(_version_command(generation, version))
    return group


def _main_command() -> click.Group:
    @click.group(
        invoke_without_command=True,
        subcommand_metavar="GENERATION",
        help="Render every Pokémon sprite, or choose a GENERATION.",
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
            " GENERATION/VERSION/CATEGORY/SLUG. Repeat to include matches from multiple patterns."
        ),
    )
    @click.option(
        "--animations-as-gif",
        "gif",
        is_flag=True,
        help="Write animated sprites as GIFs instead of APNGs.",
    )
    @click.option(
        "--show-tree",
        is_flag=True,
        help="Display the tree of available sprites and exit.",
    )
    @click.option(
        "--clear-cache",
        "clear_cache_action",
        is_flag=True,
        help="Clear the source cache and exit.",
    )
    @click.option(
        "--pokered-path",
        type=click.Path(exists=True, file_okay=False, path_type=Path),
        help="Use a local pokered checkout instead of downloading it.",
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
    @click.pass_context
    def main(
        ctx: click.Context,
        filters: tuple[str, ...],
        output: Path,
        clear_cache_action: bool,
        gif: bool,
        show_tree: bool,
        **paths: Path | None,
    ) -> None:
        if clear_cache_action:
            clear_cache()
            ctx.exit()
        ctx.obj = CliContext(
            catalog=load_pokemon_catalog(),
            source_overrides={
                name.removesuffix("_path"): path for name, path in paths.items() if path is not None
            },
            filters=filters,
            output=output,
            gif=gif,
        )
        if show_tree:
            _show_tree(ctx.obj.catalog)
            ctx.exit()
        if ctx.invoked_subcommand is None:
            planner = plan_all_sprites(catalog=ctx.obj.catalog)
            _run_planner(
                planner,
                ctx.obj.source_overrides,
                ctx.obj.filters,
                ctx.obj.output,
                strip_components=0,
                gif=ctx.obj.gif,
            )

    for generation in supported_generations():
        main.add_command(_generation_command(generation))

    return main


main = _main_command()
