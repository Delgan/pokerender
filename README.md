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

Commands follow a hierarchy: *generation*, *series*, *version*, *family*, *category*, and finally a *slug*. With no arguments, all available sprites will be created.

For example:

```sh
pokerender                                                  # All sprites
pokerender gen2                                             # Generation II
pokerender gen2 core                                        # Core series
pokerender gen2 core gold                                   # Gold version
pokerender gen2 core gold pokemon                           # Pokémon family
pokerender gen2 core gold pokemon front-regular             # Front category
pokerender gen2 core gold pokemon front-regular bulbasaur   # One sprite
```

To get an exhaustive overview, type `pokerender --show-tree`.

## Library

The project can also be used as a library:

```python
from pathlib import Path

from pokerender.assets import PokemonCategory, PokemonSprite
from pokerender.catalog import by_slug, load_catalog
from pokerender.gen2.core import gold

# All supported Pokémon species.
catalog = load_catalog().pokemon

# Game sources needed to generate Gold sprites.
pokegold_repo = Path("/path/to/pret/pokegold")

# Select one Pokémon to render.
pokemon = by_slug(catalog, "bulbasaur")

# Choose the type of sprite to render.
sprite = PokemonSprite(pokemon, PokemonCategory.FRONT_REGULAR)

# Generate sprite as a PNG image.
result = gold.render(sprite, pokegold_repo)
result.save_to(Path("bulbasaur.png"))
```

## Contributing

Contributions are very welcome!

If you notice sprite inaccuracies or bugs, have ideas to discuss, or would like support for a new kind of sprite in a specific game, please [open an issue](https://github.com/Delgan/pokerender/issues/new) and let me know.

Have a fix, an improvement, or a new sprite generation function to share? Please [submit a pull request](https://github.com/Delgan/pokerender/pulls). I'd love to include your work to make PokéRender more complete.

## Legal

PokéRender is an unofficial project and is not affiliated with or endorsed by the Pokémon rights holders.

PokéRender’s MIT License applies to its original code and documentation only. Pokémon game artwork, whether obtained from external sources or reproduced in generated sprites, remains subject to the rights of its respective owners. This project does not claim ownership of that artwork.

PokéRender does not grant permission to use or distribute Pokémon game artwork or generated sprites. You are responsible for ensuring that your use or distribution complies with applicable law and any applicable license or permission from the rights holders.
