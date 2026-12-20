<div align="center">

# PokéRender

[![Version](https://img.shields.io/badge/Version-1.0.0-green)](https://pypi.org/project/pokerender/) [![Python](https://img.shields.io/badge/Python-3.13%2B-blue)](https://pypi.org/project/pokerender/) [![License](https://img.shields.io/badge/License-MIT-8A2BE2)](https://github.com/Delgan/pokerender/blob/main/LICENSE)

*Faithful rendering of every Pokémon sprite*

<img src="https://raw.githubusercontent.com/Delgan/pokerender/1.0.0/flythrough.svg" alt="Showcase" width="800" height="200">

</div>


## Installation

This package is available on [PyPI](https://pypi.org/project/pokerender/):

```sh
pip install pokerender
```

If you are unfamiliar with Python, install [uv](https://docs.astral.sh/uv/getting-started/installation/) first and prefix the commands below with `uvx`. The [`uvx`](https://docs.astral.sh/uv/guides/tools/#running-tools) utility will handle the Python environment for you. Alternatively, you can also use [`uv tool install`](https://docs.astral.sh/uv/guides/tools/#installing-tools).

## Usage

**PokéRender** is a command-line tool that generates high-fidelity sprites from Pokémon games. It produces PNG images that aim to accurately match in-game rendering while providing consistent output for references like [PokéAPI](https://pokeapi.co/) and [Bulbapedia](https://bulbapedia.bulbagarden.net/). This project builds on the shoulders of giants such as the [pret](https://pret.github.io/) organization.

The `pokerender` command is run from a terminal. On first launch, it automatically downloads the data needed to generate the sprites. Then, it writes the output images to a new `sprites` directory by default. The command reports progress as it goes and should finish in a few seconds.

The command line follows a hierarchy: *generation*, *series*, *version*, *family*, *category*, and finally a *slug*. With no arguments, all available sprites will be created.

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

You can obtain a list of all supported slugs with `pokerender --show-catalog`.

## Options

There exist several command-line flags to adjust the way sprites are rendered. This is intended to make PokéRender flexible enough to fit different contexts and preferences.

The main rendering options are:

- `--region`: can select the Japanese variant for Gold, Silver, Crystal, and Ruby/Sapphire sprites.
- `--gb-color-mode`: choose hardware colors to use for Gen I–II games.
- `--animated`: enable or disable animations for Crystal fronts, Gen III icons, and HeartGold/SoulSilver followers. Not yet implemented for Gen III–IV front and back sprites.
- `--added-transparency`: make Gen I–II backgrounds transparent.
- `--added-padding`: pad Gen I–II Pokémon sprites to common dimensions.
- `--fixed-palette`: apply cosmetic color fixes to documented erroneous sprites of the Spaceworld demos.
- `--rgb555-conversion-method`: choose how colors expand to RGB888 for 15-bit color sprites.

Run `pokerender --help` for the full option list and their default values.

## Features

PokéRender tries to cover a wide range of sprite types across different games. This includes Pokémon species, regular and shiny colors, trainers, items, overworld, icons, etc. However, this is still very much a work in progress, and support varies by version.

You should run `pokerender --show-tree` for an exhaustive inventory of available categories per game.

The table below gives an overview of the sprites implemented so far:

| Gen | Version              | Front/back | Icon  | Follower  | Trainer  | Item  |
|:---:|:---------------------|:----------:|:-----:|:---------:|:--------:|:-----:|
|  I  | Red/Blue             |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
|  I  | Red/Green            |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
|  I  | Yellow               |     🟢     |  🔴   |    🔴     |    🟢    |  ⚪   |
|  I  | Stadium              |     🔴     |  🟢   |    ⚪     |    🔴    |  ⚪   |
| II  | Gold                 |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| II  | Silver               |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| II  | Crystal              |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| II  | Gold/Silver (SW '97) |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| II  | Gold (SW '99)        |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| II  | Silver (SW '99)      |     🟢     |  🔴   |    ⚪     |    🟢    |  ⚪   |
| III | Ruby/Sapphire        |     🟢     |  🟢   |    ⚪     |    🟢    |  ⚪   |
| III | Emerald              |     🔵     |  🟢   |    ⚪     |    🟢    |  🟢   |
| III | FireRed/LeafGreen    |     🟢     |  🟢   |    ⚪     |    🟢    |  🟢   |
| IV  | Diamond/Pearl        |     🔵     |  🔴   |    ⚪     |    🔴    |  🔴   |
| IV  | Platinum             |     🔵     |  🔴   |    ⚪     |    🔴    |  🔴   |
| IV  | HeartGold/SoulSilver |     🔵     |  🔴   |    🟢     |    🔴    |  🔴   |

**Legend:** 🟢 supported · 🔵 supported with caveats · 🔴 not yet supported · ⚪ not applicable

## Library

PokéRender can also be used as a library:

```python
from pathlib import Path

from pokerender.assets import PokemonCategory, PokemonSprite
from pokerender.catalog import by_slug, load_catalog
from pokerender.gen2.core import gold

# All supported Pokémon species.
catalog = load_catalog().pokemon

# Game data needed to render Gold sprites.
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

If you notice any sprite inaccuracies or bugs, have ideas to discuss, or would like support for a new kind of sprite in a specific game, please [open an issue](https://github.com/Delgan/pokerender/issues/new) and let me know.

Have a fix, an improvement, or a new sprite generation function to share? Please [submit a pull request](https://github.com/Delgan/pokerender/pulls). I'd love to include your work to make PokéRender more complete.

## Legal

PokéRender is an unofficial project and is not affiliated with or endorsed by the Pokémon rights holders.

PokéRender's MIT License applies to its original code and documentation only. Pokémon game artwork, whether obtained from external sources or reproduced in generated sprites, remains subject to the rights of its respective owners. This project does not claim ownership of that artwork.

PokéRender does not grant permission to use or distribute Pokémon game artwork or generated sprites. You are responsible for ensuring that your use or distribution complies with applicable law and any applicable license or permission from the rights holders.
