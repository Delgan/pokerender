<div align="center">

# PokéRender

![Version](https://img.shields.io/badge/version-0.1.0-orange) ![Python](https://img.shields.io/badge/Python-3.13+-green) [![License](https://img.shields.io/badge/license-MIT-blue)](https://github.com/Delgan/pokeredender/blob/main/LICENSE)

*Faithful rendering of every Pokémon sprites*

</div>


## Installation

```sh
pip install pokerender
```

## Usage

**PokéRender** turns graphics from the original game sources into PNG sprites. The generated sprites aim to accurately match in-game appearance while providing consistent output for projects such as [PokéAPI](https://pokeapi.co/) and [Bulbapedia](https://bulbapedia.bulbagarden.net/).

Commands follow a hierarchy: *generation*, *game version*, *family*, *category*, and finally a *slug*. With no arguments, all available sprites will be created.

For example:

```sh
pokerender                                            # All sprites
pokerender gen2                                       # Generation II
pokerender gen2 gold                                  # Gold version
pokerender gen2 gold pokemon                          # Pokémon family
pokerender gen2 gold pokemon front-regular            # Front category
pokerender gen2 gold pokemon front-regular bulbasaur  # One sprite
```

To get an exhaustive overview, type `pokerender --show-tree`.

## Library

The project can also be used as a library:

```python
from pathlib import Path

from pokerender.assets import PokemonCategory, PokemonRequest
from pokerender.catalog import by_slug, load_catalog
from pokerender.gen2 import gold

# All supported Pokémon species.
catalog = load_catalog().pokemon

# Game sources needed to generate Gold sprites.
pokegold_repo = Path("/path/to/pret/pokegold")

# Select one sprite to render.
pokemon = by_slug(catalog, "bulbasaur")

# Generate sprite as PNG binary data.
request = PokemonRequest(pokemon, PokemonCategory.FRONT_REGULAR)
sprite = gold.render(request, pokegold_repo)
sprite.save_to(Path("bulbasaur.png"))
```
