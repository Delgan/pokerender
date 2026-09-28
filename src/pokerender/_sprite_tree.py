"""Display the hierarchy of available sprites."""

from collections import Counter

from rich.console import Console
from rich.text import Text
from rich.tree import Tree

from ._planning import (
    plan_all_sprites,
    supported_categories,
    supported_generations,
    supported_versions,
)
from .catalog import Pokemon


def show_tree(catalog: list[Pokemon], console: Console) -> None:
    """Display the hierarchy of available sprites and category counts."""
    counts = Counter((task.version, task.category) for task in plan_all_sprites(catalog=catalog))

    tree = Tree(Text(".", style="bold magenta"), guide_style="dim white")
    for generation in supported_generations():
        generation_branch = tree.add(Text(f"gen{generation}", style="yellow"))
        for version in supported_versions(generation):
            version_branch = generation_branch.add(Text(version.slug, style="cyan"))
            for category in supported_categories(version):
                count = counts.get((version, category), 0)
                label = Text()
                label.append(category, style="bold white")
                label.append(f" ({count})", style="dim")
                version_branch.add(label)

    console.print(tree)
