"""Minimal PNG field parser and Rich-based printer."""

import struct
from collections.abc import Iterator
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import click
from rich.console import Console

_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class PngChunk:
    """The fields found for one PNG chunk."""

    chunk_type: str
    offset: int
    length: int
    crc: int
    fields: dict[str, object] = field(default_factory=dict)


def _color_type_name(color_type: int) -> str:
    return {
        0: "grayscale",
        2: "truecolor",
        3: "indexed-color",
        4: "grayscale + alpha",
        6: "truecolor + alpha",
    }.get(color_type, "unknown")


def _fields_for_chunk(
    chunk_type: str,
    payload: bytes,
    color_type: int | None,
) -> dict[str, object]:
    """Return decoded fields for the small set of chunks we understand."""
    if chunk_type == "IHDR" and len(payload) == 13:
        (
            width,
            height,
            bit_depth,
            color_type,
            compression_method,
            filter_method,
            interlace_method,
        ) = struct.unpack(">IIBBBBB", payload)
        fields: dict[str, object] = {
            "width": width,
            "height": height,
            "bit_depth": bit_depth,
            "color_type": f"{color_type} ({_color_type_name(color_type)})",
            "compression_method": compression_method,
            "filter_method": filter_method,
            "interlace_method": interlace_method,
        }
        return fields

    if chunk_type == "sBIT":
        return {"significant_bits": list(payload)}

    if chunk_type == "tEXt":
        keyword, separator, text = payload.partition(b"\x00")
        if separator:
            return {
                "keyword": keyword.decode("latin-1"),
                "text": text.decode("latin-1"),
            }
        return {"text": payload.decode("latin-1")}

    if chunk_type == "PLTE":
        entries = [tuple(payload[index : index + 3]) for index in range(0, len(payload), 3)]
        return {
            "palette_entry_count": len(entries),
            "palette_entries": entries,
        }

    if chunk_type == "tRNS":
        if color_type == 0 and len(payload) >= 2:
            return {
                "transparent_gray_sample": struct.unpack(">H", payload[:2])[0],
            }
        if color_type == 2 and len(payload) >= 6:
            red, green, blue = struct.unpack(">HHH", payload[:6])
            return {
                "transparent_red_sample": red,
                "transparent_green_sample": green,
                "transparent_blue_sample": blue,
            }
        if color_type == 3:
            return {"alpha_values": list(payload)}
        return {"data_size": len(payload)}

    if chunk_type == "fcTL" and len(payload) == 26:
        sequence_number = struct.unpack_from(">I", payload)[0]
        delay_num, delay_den = struct.unpack_from(">HH", payload, 20)
        # APNG defines a zero delay denominator as 100.
        duration = Fraction(delay_num, delay_den or 100)
        milliseconds = f"{float(duration) * 1000:.3f}".rstrip("0").rstrip(".")
        return {
            "sequence_number": sequence_number,
            "duration": f"{delay_num}/{delay_den} s ({milliseconds} ms)",
        }

    if chunk_type == "fdAT" and len(payload) >= 4:
        return {"sequence_number": struct.unpack_from(">I", payload)[0]}

    if chunk_type == "IDAT":
        return {}

    if chunk_type == "IEND":
        return {"end_of_image": True}

    return {}


def _parse_png(path: Path) -> Iterator[PngChunk]:
    """Yield the fields found in *path* without validating PNG conformance."""
    data = path.read_bytes()
    if data[:8] != _PNG_SIGNATURE:
        raise ValueError(f"{path} is not a PNG file")

    offset = len(_PNG_SIGNATURE)
    color_type: int | None = None
    while offset < len(data):
        if offset + 12 > len(data):
            raise ValueError(f"truncated PNG chunk header at byte {offset}")

        length = struct.unpack_from(">I", data, offset)[0]
        chunk_type_bytes = data[offset + 4 : offset + 8]
        chunk_type = chunk_type_bytes.decode("ascii", errors="replace")
        chunk_start = offset + 8
        chunk_end = chunk_start + length
        crc_end = chunk_end + 4
        if crc_end > len(data):
            raise ValueError(f"truncated {chunk_type} chunk at byte {offset}")

        payload = data[chunk_start:chunk_end]
        crc = struct.unpack_from(">I", data, chunk_end)[0]
        fields: dict[str, object] = _fields_for_chunk(chunk_type, payload, color_type)
        if chunk_type == "IHDR" and len(payload) == 13:
            color_type = payload[9]
        if not fields and chunk_type not in {"IDAT", "fdAT", "fcTL"}:
            fields = {"data_size": length}

        yield PngChunk(
            chunk_type=chunk_type,
            offset=offset,
            length=length,
            crc=crc,
            fields=fields,
        )
        offset = crc_end


def png_info(path: Path, console: Console | None = None) -> None:
    """Print the fields found in a PNG using Rich."""
    console = console or Console()

    for chunk in _parse_png(path):
        console.print(
            f"[bold cyan]{chunk.chunk_type}[/] [dim]@ {chunk.offset}[/] "
            f"[green]length[/]=[white]{chunk.length}[/] "
            f"[green]crc[/]=[white]0x{chunk.crc:08x}[/]"
        )
        for name, value in chunk.fields.items():
            console.print(f"  [yellow]{name}[/]=[white]{value}[/]")


@click.command(name="png-info")
@click.argument("path", type=click.Path(exists=True, dir_okay=False, path_type=Path))
def command(path: Path) -> None:
    """Display fields found in a PNG file."""
    png_info(path)
