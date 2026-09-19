"""Command-line interface for pokerender."""

from collections.abc import Iterable

import click

from ._pipeline import run
from ._planning import (
    SpriteTask,
    plan_all_sprites,
    plan_category_sprites,
    plan_gen_sprites,
    plan_version_sprites,
    supported_categories,
    supported_generations,
    supported_versions,
)
from .catalog import load_pokemon_catalog


def _run_planner(planner: Iterable[SpriteTask]) -> None:
    """Plan and run tasks, converting planning errors for the CLI."""
    try:
        tasks = list(planner)
    except ValueError as error:
        raise click.ClickException(str(error)) from error
    run(tasks)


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
        planner = plan_category_sprites(
            catalog=ctx.find_root().obj,
            generation=generation,
            version=version,
            category=category,
            slug=slug,
        )
        _run_planner(planner)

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
            planner = plan_version_sprites(
                catalog=ctx.find_root().obj, generation=generation, version=version, slug=None
            )
            _run_planner(planner)

    for category in supported_categories(generation, version):
        group.add_command(_category_command(generation, version, category))

    return group


def _generation_command(generation: int) -> click.Group:

    @click.group(
        name=f"gen{generation}",
        invoke_without_command=True,
        subcommand_metavar="VERSION",
        help=f"Render every sprite in generation {generation}, or choose a VERSION.",
        short_help="Render sprites from this generation.",
    )
    @click.pass_context
    def group(ctx: click.Context) -> None:
        if ctx.invoked_subcommand is None:
            planner = plan_gen_sprites(
                catalog=ctx.find_root().obj, generation=generation, slug=None
            )
            _run_planner(planner)

    for version in supported_versions(generation):
        group.add_command(_version_command(generation, version))

    return group


def _main_command():

    @click.group(
        invoke_without_command=True,
        subcommand_metavar="GENERATION",
        help="Render every Pokémon sprite, or choose a GENERATION.",
    )
    @click.pass_context
    def main(ctx: click.Context) -> None:
        ctx.obj = load_pokemon_catalog()
        if ctx.invoked_subcommand is None:
            planner = plan_all_sprites(catalog=ctx.obj, slug=None)
            _run_planner(planner)

    for generation in supported_generations():
        main.add_command(_generation_command(generation))

    return main


main = _main_command()
