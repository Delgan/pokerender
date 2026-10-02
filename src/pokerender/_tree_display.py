"""Display the hierarchy of available sprites."""

from collections import Counter

from rich.console import Console
from rich.text import Text
from rich.tree import Tree

from ._planning import (
    plan_all_sprites,
    supported_categories,
    supported_families,
    supported_generations,
    supported_versions,
)
from .catalog import Catalog


def show_tree(catalog: Catalog, console: Console) -> None:
    """Display the hierarchy of available sprites and category counts."""
    counts = Counter(
        (task.version, task.family, task.category) for task in plan_all_sprites(catalog=catalog)
    )

    tree = Tree(Text(".", style="bold magenta"), guide_style="dim white")
    for generation in supported_generations():
        generation_branch = tree.add(Text(f"gen{generation}", style="yellow"))
        for version in supported_versions(generation):
            version_branch = generation_branch.add(Text(version, style="green"))
            for family in supported_families(version):
                family_branch = version_branch.add(Text(family, style="bright_red"))
                for category in supported_categories(version, family):
                    count = counts.get((version, family, category), 0)
                    label = Text()
                    label.append(category, style="bold white")
                    label.append(f" ({count})", style="dim")
                    family_branch.add(label)

    console.print(tree)
