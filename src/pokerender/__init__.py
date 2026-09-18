from .catalog import load_pokemon_catalog


def main() -> None:
    print(load_pokemon_catalog()["pokemon"])
