"""ROM decoding helpers for the 1999 Gold Spaceworld demo."""

import re
from io import BytesIO
from pathlib import Path
from types import MappingProxyType
from typing import Literal

from PIL import Image


class _RomLayout:
    """Offsets and table sizes for the Gold Spaceworld '99 ROM."""

    rom_size = 0x100000
    pic_pointers = 0x48000
    unown_pointers = 0x7C000
    trainer_pic_pointers = 0x80000
    pokemon_palettes = 0xAC64
    trainer_palettes = 0xB45C
    base_data = 0x519BA
    base_data_size = 0x20
    base_pic_size = 0x11
    bank_remap = MappingProxyType({0x13: 0x1F, 0x14: 0x20, 0x1F: 0x2E})


def get_species_index(source: Path, species: str) -> int:
    """Return one species' position in the ROM's pointer tables."""
    base_stats = (source / "data/pokemon/base_stats.asm").read_text()
    entries = enumerate(re.finditer(r'INCLUDE "data/pokemon/base_stats/([^"/]+)\.asm"', base_stats))
    species_index = next(i for i, entry in entries if entry.group(1) == species)

    # Dex numbers were not yet final.
    index_remap = {
        169: 170,
        170: 192,
        189: 193,
        192: 169,
        193: 194,
        194: 189,
        204: 212,
        212: 204,
        217: 221,
        218: 217,
        221: 218,
    }

    return index_remap.get(species_index, species_index)


def get_trainer_index(source: Path, name: str, version: Literal["gold", "silver"]) -> int:
    """Return one trainer's position in the ROM pointer table."""
    pics_source = (source / "gfx" / f"pics_{version}.asm").read_text()
    pattern = rf';(\w+):\s+INCBIN "gfx/trainers/{re.escape(name)}\.2bpp\.lz"'
    search = re.search(pattern, pics_source)
    assert search
    (trainer_label,) = search.groups()

    pointer_source = (source / "data/trainers/pic_pointers.asm").read_text()
    dba_pics = enumerate(re.finditer(r"dba_pic\s+(\w+)", pointer_source))
    return next(i for i, pointer in dba_pics if pointer.group(1) == trainer_label)


def extract_trainer_sprite(rom: bytes, trainer_index: int) -> bytes:
    """Extract one trainer portrait's tiles from the ROM."""
    tiles = _read_pic(rom, _RomLayout.trainer_pic_pointers + trainer_index * 3)
    assert len(tiles) == 7 * 7 * 16
    return tiles


def extract_species_sprite(
    rom: bytes,
    species_index: int,
    *,
    is_back: bool,
) -> tuple[bytes, int, int]:
    """Extract one species' tiles and dimensions from the regular picture table."""
    entry = _RomLayout.pic_pointers + species_index * 6
    return _extract_sprite_from_entry(rom, species_index, entry, is_back=is_back)


def extract_unown_sprite(
    rom: bytes,
    species_index: int,
    letter: str,
    *,
    is_back: bool,
) -> tuple[bytes, int, int]:
    """Extract one Unown letter's tiles and dimensions from the ROM."""
    assert len(letter) == 1 and "a" <= letter <= "z"
    entry = _RomLayout.unown_pointers + (ord(letter) - ord("a")) * 6
    return _extract_sprite_from_entry(rom, species_index, entry, is_back=is_back)


def extract_pokemon_palette(rom: bytes, species_index: int, *, shiny: bool) -> bytes:
    """Extract one Pokémon's packed RGB555 palette from the ROM."""
    assert 0 <= species_index < 251
    offset = _RomLayout.pokemon_palettes + species_index * 8
    palette_data = rom[offset : offset + 8]
    assert len(palette_data) == 8
    return palette_data[4:] if shiny else palette_data[:4]


def extract_trainer_palette(rom: bytes, trainer_index: int) -> bytes:
    """Extract one trainer's packed RGB555 palette from the ROM."""
    palette_offset = _RomLayout.trainer_palettes + (trainer_index + 1) * 4
    palette_data = rom[palette_offset : palette_offset + 4]
    assert len(palette_data) == 4
    return palette_data


def decode_sprite_image(tiles: bytes, width_tiles: int, height_tiles: int) -> Image.Image:
    """Decode vertically stored 2bpp tiles into a row-major indexed image."""
    width, height = width_tiles * 8, height_tiles * 8
    pixels = bytearray(width * height)
    for y in range(height):
        for x in range(width):
            tile = (x // 8) * height_tiles + (y // 8)
            low, high = tiles[tile * 16 + (y & 7) * 2 : tile * 16 + (y & 7) * 2 + 2]
            bit = 7 - (x & 7)
            pixels[y * width + x] = ((low >> bit) & 1) | (((high >> bit) & 1) << 1)
    return Image.frombytes("P", (width, height), bytes(pixels))


def _read_pic(rom: bytes, entry: int) -> bytes:
    """Read and decompress a banked picture pointer."""
    assert 0 <= entry <= len(rom) - 3
    logical_bank = rom[entry]
    assert logical_bank != 0xFF
    address = rom[entry + 1] | (rom[entry + 2] << 8)
    assert 0x4000 <= address < 0x8000

    bank = _RomLayout.bank_remap.get(logical_bank, logical_bank)
    offset = bank * 0x4000 + address - 0x4000
    return _decompress_lz(rom, offset)


def _extract_sprite_from_entry(
    rom: bytes,
    base_data_index: int,
    entry: int,
    *,
    is_back: bool,
) -> tuple[bytes, int, int]:
    """Extract tiles from a picture pointer using its species' base data."""
    assert len(rom) == _RomLayout.rom_size

    record = _RomLayout.base_data + base_data_index * _RomLayout.base_data_size
    assert record + _RomLayout.base_pic_size < len(rom)

    if is_back:
        width, height = 6, 6
        entry += 3
    else:
        dimensions = rom[record + _RomLayout.base_pic_size]
        width, height = dimensions >> 4, dimensions & 0x0F
        assert 1 <= width <= 7 and 1 <= height <= 7

    tiles = _read_pic(rom, entry)

    expected_size = width * height * 16
    assert len(tiles) >= expected_size
    return tiles[:expected_size], width, height


def _decompress_lz(rom: bytes, offset: int) -> bytes:
    """Decode one Pokémon LZ stream."""
    assert 0 <= offset < len(rom)
    reader = BytesIO(rom)
    reader.seek(offset)
    out = bytearray()

    # Read implementation reference at:
    # https://github.com/pret/pokecrystal/blob/3c813b0b4d82b39bf62185aceffb76fd6026c70b/tools/lzcompress.c

    while True:
        (command,) = reader.read(1)

        if command == 0xFF:  # LZ_END
            return bytes(out)

        command_type = command >> 5
        length = (command & 0x1F) + 1

        if command_type == 7:  # LZ_LONG
            command_type = (command & 0x1F) >> 2
            length_high = (command & 3) << 8
            (length_low,) = reader.read(1)
            length = (length_high | length_low) + 1

        if command_type == 0:  # LZ_LITERAL
            literal = reader.read(length)
            assert len(literal) == length
            out.extend(literal)
        elif command_type == 1:  # LZ_ITERATE
            (repeated,) = reader.read(1)
            out.extend((repeated,) * length)
        elif command_type == 2:  # LZ_ALTERNATE
            first, second = reader.read(2)
            out.extend((first, second)[i & 1] for i in range(length))
        elif command_type == 3:  # LZ_ZERO
            out.extend(bytes(length))
        elif command_type in (4, 5, 6):  # LZ_REPEAT, LZ_FLIP, LZ_REVERSE
            (encoded_offset,) = reader.read(1)
            if encoded_offset & 0x80:
                source_offset = -((encoded_offset & 0x7F) + 1)
                source = len(out) + source_offset
            else:
                source_high = encoded_offset << 8
                (source_low,) = reader.read(1)
                source = source_high | source_low

            for i in range(length):
                index = source - i if command_type == 6 else source + i
                assert 0 <= index < len(out)
                value = out[index]
                byte = int(f"{value:08b}"[::-1], 2) if command_type == 5 else value
                out.append(byte)
        else:
            raise ValueError(f"unknown command type: {command_type}")
