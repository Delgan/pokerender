"""Display the hierarchy of available sprites."""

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

    console.print(tree)
