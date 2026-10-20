"""Display CLI views of the available assets."""

from collections import Counter

from rich.console import Console
from rich.text import Text
from rich.tree import Tree

from ._planning import (
    plan_all_sprites,
    supported_categories,
    supported_families,
    supported_generations,
    supported_series,
    supported_versions,
)
from .catalog import Catalog


def show_catalog(catalog: Catalog, console: Console) -> None:
    """Display each asset family's slug entries."""
    for pokemon in sorted(catalog.pokemon, key=lambda entry: entry.slug):
        line = Text()
        line.append("pokemon ", style="bright_red")
        line.append(pokemon.slug, style="bold white")
        console.print(line)
    for trainer in sorted(catalog.trainers, key=lambda entry: entry.slug):
        line = Text()
        line.append("trainer ", style="bright_magenta")
        line.append(trainer.slug, style="bold white")
        console.print(line)
    for item in sorted(catalog.items, key=lambda entry: entry.slug):
        line = Text()
        line.append("item ", style="bright_yellow")
        line.append(item.slug, style="bold white")
        console.print(line)


def show_tree(catalog: Catalog, console: Console) -> None:
    """Display the hierarchy of available sprites and category counts."""
    counts = Counter(
        (task.version, task.family, task.category) for task in plan_all_sprites(catalog=catalog)
    )

    tree = Tree(Text(".", style="bold magenta"), guide_style="dim white")
    for generation in supported_generations():
        generation_branch = tree.add(Text(str(generation), style="yellow"))
        for series in supported_series(generation):
            series_branch = generation_branch.add(Text(series, style="blue"))
            for version in supported_versions(generation, series):
                version_branch = series_branch.add(Text(version, style="green"))
                for family in supported_families(version):
                    family_branch = version_branch.add(Text(family, style="bright_red"))
                    for category in supported_categories(version, family):
                        count = counts.get((version, family, category), 0)
                        label = Text()
                        label.append(category, style="bold white")
                        label.append(f" ({count})", style="dim")
                        family_branch.add(label)

    console.print(tree)
