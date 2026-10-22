"""ROM decoding helpers for the 1999 Gold Spaceworld demo."""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RomLayout:
    """Offsets and table sizes used by the demo ROM."""

    rom_size: int
    pic_pointers: int
    unown_pointers: int
    trainer_pic_pointers: int
    pokemon_palettes: int
    trainer_palettes: int
    base_data: int
    base_data_size: int
    base_pic_size: int
    bank_remap: Mapping[int, int]


def get_layout() -> RomLayout:
    """Return the Gold Spaceworld '99 ROM layout."""
    return RomLayout(
        rom_size=0x100000,
        pic_pointers=0x48000,
        unown_pointers=0x7C000,
        trainer_pic_pointers=0x80000,
        pokemon_palettes=0xAC64,
        trainer_palettes=0xB45C,
        base_data=0x519BA,
        base_data_size=0x20,
        base_pic_size=0x11,
        bank_remap={0x13: 0x1F, 0x14: 0x20, 0x1F: 0x2E},
    )


def decode_middle_colors(data: bytes) -> tuple[tuple[int, int, int], ...]:
    """Decode a four-byte palette to RGB555 colors, including white and black."""
    if len(data) != 4:
        raise ValueError(f"expected 4 palette bytes, got {len(data)}")

    colors = []
    for i in (0, 2):
        value = data[i] | (data[i + 1] << 8)
        red = value & 0x1F
        green = (value >> 5) & 0x1F
        blue = (value >> 10) & 0x1F
        colors.append((red, green, blue))
    return ((31, 31, 31), *colors, (0, 0, 0))


_BIT_REVERSE = bytes(int(f"{value:08b}"[::-1], 2) for value in range(256))


def decompress_lz(rom: bytes, offset: int) -> bytes:
    """Decode one Pokémon LZ stream, terminated by the 0xFF command byte."""
    out = bytearray()
    pos = offset

    def read_byte() -> int:
        nonlocal pos
        if not 0 <= pos < len(rom):
            raise ValueError(f"truncated LZ stream at ROM offset 0x{pos:x}")
        value = rom[pos]
        pos += 1
        return value

    while True:
        command = read_byte()
        if command == 0xFF:
            return bytes(out)

        # Short commands store the kind in the top 3 bits and length - 1 in the bottom 5.
        # Kind 7 instead carries a 3-bit kind and a 10-bit length across two bytes.
        kind = command >> 5
        length = (command & 0x1F) + 1
        if kind == 7:
            kind = (command & 0x1F) >> 2
            length = (((command & 3) << 8) | read_byte()) + 1

        # Kinds 0-3: literal bytes, repeated byte, alternating pair, and zero fill.
        if kind == 0:
            if pos + length > len(rom):
                raise ValueError(f"truncated LZ literal at ROM offset 0x{pos:x}")
            out.extend(rom[pos : pos + length])
            pos += length
        elif kind == 1:
            out.extend((read_byte(),) * length)
        elif kind == 2:
            first, second = read_byte(), read_byte()
            out.extend((first, second)[i & 1] for i in range(length))
        elif kind == 3:
            out.extend(bytes(length))
        # Kinds 4-6 copy from prior output: normal, bit-reversed, or backwards.
        elif kind in (4, 5, 6):
            encoded_offset = read_byte()
            if encoded_offset & 0x80:
                # Signed 7-bit offset from the current output end; add one because it is biased.
                source_offset = -((encoded_offset & 0x7F) + 1)
                source = len(out) + source_offset
            else:
                # Positive offsets are 15-bit and relative to the start of the output.
                source = (encoded_offset << 8) | read_byte()

            for i in range(length):
                index = source - i if kind == 6 else source + i
                if not 0 <= index < len(out):
                    raise ValueError(f"invalid LZ back-reference at ROM offset 0x{pos:x}")
                value = out[index]
                out.append(_BIT_REVERSE[value] if kind == 5 else value)
        else:
            raise ValueError(f"invalid LZ command {kind} at ROM offset 0x{pos:x}")


def read_pic(rom: bytes, entry: int) -> bytes | None:
    """Read and decompress a banked picture pointer."""
    if not 0 <= entry <= len(rom) - 3:
        raise ValueError(f"picture pointer outside ROM at offset 0x{entry:x}")
    logical_bank = rom[entry]
    address = rom[entry + 1] | (rom[entry + 2] << 8)
    if logical_bank == 0xFF and address == 0xFFFF:
        return None
    if not 0x4000 <= address < 0x8000:
        raise ValueError(f"invalid picture pointer bank={logical_bank:#x}, address={address:#x}")

    layout = get_layout()
    bank = layout.bank_remap.get(logical_bank, logical_bank)
    offset = bank * 0x4000 + address - 0x4000
    return decompress_lz(rom, offset)


def get_species(source: Path) -> list[str]:
    """Return the base-stat species order used by the ROM's pointer tables."""
    base_stats = (source / "data/pokemon/base_stats.asm").read_text(encoding="ascii")
    species = list(
        map(
            str,
            re.findall(r'^INCLUDE "data/pokemon/base_stats/([^"/]+)\.asm"$', base_stats, re.M),
        )
    )
    if len(species) != 251:
        raise ValueError(f"expected 251 species in {source}, found {len(species)}")
    (
        species[169],
        species[170],
        species[189],
        species[192],
        species[193],
        species[194],
        species[204],
        species[212],
        species[217],
        species[218],
        species[221],
    ) = (
        species[192],
        species[169],
        species[194],
        species[170],
        species[189],
        species[193],
        species[212],
        species[204],
        species[218],
        species[221],
        species[217],
    )
    return species


def get_trainers(source: Path) -> list[str]:
    """Return trainer graphics filenames in the order defined by the pointer table."""
    pointer_source = (source / "data/trainers/pic_pointers.asm").read_text(encoding="ascii")
    trainer_labels = list(map(str, re.findall(r"^\s*dba_pic\s+(\w+)$", pointer_source, re.M)))
    pics_gold = (source / "gfx/pics_gold.asm").read_text(encoding="ascii")
    trainer_graphics = {
        str(label): str(graphic)
        for label, graphic in re.findall(
            r'^;(\w+):\s+INCBIN "gfx/trainers/([^\"]+)\.2bpp\.lz"$', pics_gold, re.M
        )
    }
    if len(trainer_labels) != 66 or any(label not in trainer_graphics for label in trainer_labels):
        raise ValueError(f"could not map all 66 trainer picture pointers in {source}")
    return [trainer_graphics[label] for label in trainer_labels]


def read_pokemon_palettes(
    rom: bytes, species_id: int, name: str
) -> dict[str, tuple[tuple[int, int, int], ...]]:
    """Read the normal and shiny RGB555 palettes for a one-based species ID."""
    if not 1 <= species_id <= 251:
        raise ValueError(f"{name}: invalid species ID {species_id}")
    offset = get_layout().pokemon_palettes + (species_id - 1) * 8
    palette_data = rom[offset : offset + 8]
    if len(palette_data) != 8:
        raise ValueError(f"{name}: palette data is truncated")
    return {
        "normal": decode_middle_colors(palette_data[:4]),
        "shiny": decode_middle_colors(palette_data[4:]),
    }


def read_trainer_sprite(
    rom: bytes, trainer_names: Sequence[str], trainer_name: str
) -> tuple[bytes, tuple[tuple[int, int, int], ...]]:
    """Read one trainer portrait and its RGB555 palette."""
    layout = get_layout()
    try:
        trainer_index = trainer_names.index(trainer_name)
    except ValueError as exc:
        raise ValueError(f"unknown trainer picture: {trainer_name}") from exc

    tiles = read_pic(rom, layout.trainer_pic_pointers + trainer_index * 3)
    if tiles is None or len(tiles) != 7 * 7 * 16:
        size = 0 if tiles is None else len(tiles)
        raise ValueError(f"{trainer_name}: trainer picture decoded to {size} bytes; expected 784")

    palette_offset = layout.trainer_palettes + (trainer_index + 1) * 4
    palette_data = rom[palette_offset : palette_offset + 4]
    if len(palette_data) != 4:
        raise ValueError(f"{trainer_name}: trainer palette data is truncated")
    return tiles, decode_middle_colors(palette_data)


def read_pokemon_sprite(
    rom: bytes,
    species_names: Sequence[str],
    species: str,
    variant: str | None,
    *,
    is_back: bool,
    shiny: bool,
    no_fixed_palette: bool = False,
) -> tuple[bytes, int, int, tuple[tuple[int, int, int], ...]]:
    """Read one Pokémon's decompressed tiles, dimensions, and RGB555 palette."""
    layout = get_layout()
    if len(rom) != layout.rom_size:
        raise ValueError(f"expected a 1 MiB ROM, got {len(rom)} bytes")

    source_name = {
        "farfetchd": "farfetch_d",
        "mr-mime": "mr__mime",
        "nidoran-f": "nidoran_f",
        "nidoran-m": "nidoran_m",
    }.get(species, species.replace("-", "_"))
    try:
        species_index = species_names.index(source_name)
    except ValueError as exc:
        raise ValueError(f"unknown Pokémon species: {species}") from exc

    if species == "unown":
        letter = variant or "a"
        if len(letter) != 1 or not "a" <= letter <= "z":
            raise ValueError(f"invalid Unown form: {letter}")
        entry = layout.unown_pointers + (ord(letter) - ord("a")) * 6
    else:
        entry = layout.pic_pointers + species_index * 6

    record = layout.base_data + species_index * layout.base_data_size
    if record + layout.base_pic_size >= len(rom):
        raise ValueError(f"{species}: base-stat data is outside ROM")
    if is_back:
        width, height = 6, 6
        entry += 3
    else:
        dimensions = rom[record + layout.base_pic_size]
        width, height = dimensions >> 4, dimensions & 0x0F
        if not 1 <= width <= 7 or not 1 <= height <= 7:
            raise ValueError(f"{species}: invalid front dimensions {width}x{height}")

    tiles = read_pic(rom, entry)
    if tiles is None:
        raise ValueError(f"{species}: no {'back' if is_back else 'front'} picture in ROM")
    expected_size = width * height * 16
    if len(tiles) < expected_size:
        raise ValueError(f"{species}: decoded {len(tiles)} bytes; expected {expected_size}")
    tiles = tiles[:expected_size]

    palettes = read_pokemon_palettes(rom, species_index + 1, species)
    palette = palettes["shiny" if shiny else "normal"]
    if species == "chansey" and shiny and not no_fixed_palette:
        # Restore the light pink and assign its blue replacement to the darker pink slot.
        palette = (palette[0], (27, 19, 23), palette[1], palette[3])
    return tiles, width, height, palette
