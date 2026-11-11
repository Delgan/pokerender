"""Shared PNG encoding helpers."""

import struct
import zlib
from io import BytesIO

from PIL.Image import Image
from PIL.PngImagePlugin import PngInfo


def encode_indexed_rgb555(image: Image, *, bits: int) -> bytes:
    """Encode image as indexed PNG (5-bit RGB palette)."""
    assert image.mode == "P" and image.palette
    output = BytesIO()
    # Transparency is provided by `image.info`, though `transparency` keyword could override it.
    image.save(output, format="PNG", bits=bits, pnginfo=_sbit(5, 5, 5), compress_level=9)
    return output.getvalue()


def encode_grayscale_l2a1(image: Image, *, bits: int) -> bytes:
    """Encode image as grayscale PNG (2-bit luminance + 1-bit alpha)."""
    assert image.mode in {"L", "LA"}
    assert image.mode != "LA" or bits == 8
    # Pillow packs the N lowest bits when saving and expands samples to 8-bit when loading.
    # On save, it does **not** scale and round 8-bit luminance to the PNG sample range.
    # When working with expanded grayscale images, we must make sure the values stay correct.
    scale = 255 // ((1 << bits) - 1)
    assert all(value % scale == 0 for value in image.tobytes())
    assert image.info.get("transparency", 0) % scale == 0
    output = BytesIO()
    pnginfo = _sbit(2, 1) if image.mode == "LA" else None
    image.save(output, format="PNG", bits=bits, pnginfo=pnginfo, compress_level=9)
    return output.getvalue()


def encode_truecolor_rgb5551(image: Image) -> bytes:
    """Encode image as truecolor PNG (5-bit RGB channels + 1-bit alpha)."""
    assert image.mode == "RGBA"
    output = BytesIO()
    image.save(output, format="PNG", bits=8, pnginfo=_sbit(5, 5, 5, 1), compress_level=9)
    return output.getvalue()


def encode_animated_indexed_rgb555(
    frames: list[Image], durations: list[tuple[int, int]], *, bits: int
) -> bytes:
    """Encode frames and fractional durations as indexed APNG (5-bit RGB palette)."""
    assert all(frame.mode == "P" and frame.palette for frame in frames)
    return _encode_animated_png(frames, durations, bits=bits, pnginfo=_sbit(5, 5, 5))


def encode_animated_grayscale_l2a1(
    frames: list[Image], durations: list[tuple[int, int]], *, bits: int
) -> bytes:
    """Encode frames and fractional durations as grayscale APNG (2-bit luminance + 1-bit alpha)."""
    assert all(frame.mode in {"L", "LA"} for frame in frames)
    return _encode_animated_png(frames, durations, bits=bits)


def _sbit(*bits: int) -> PngInfo:
    info = PngInfo()
    info.add(b"sBIT", bytes(bits))
    return info


def _encode_animated_png(
    frames: list[Image],
    durations: list[tuple[int, int]],
    *,
    bits: int,
    pnginfo: PngInfo | None = None,
) -> bytes:
    output = BytesIO()
    frames[0].save(
        output,
        format="PNG",
        save_all=True,
        append_images=frames[1:],
        loop=0,  # Omitting duration prevents Pillow from merging identical frames.
        bits=bits,
        pnginfo=pnginfo,
        compress_level=9,
    )
    return _patch_animated_png_durations(output.getvalue(), durations)


def _patch_animated_png_durations(apng: bytes, durations: list[tuple[int, int]]) -> bytes:
    patched = bytearray(apng)

    offset = 8  # PNG signature.
    frame_index = 0

    while offset < len(patched):
        length = struct.unpack_from(">I", patched, offset)[0]
        kind = patched[offset + 4 : offset + 8]
        start = offset + 8
        end = start + length

        assert end + 4 <= len(patched)

        if kind == b"fcTL":
            assert length == 26  # Frame control.
            assert frame_index < len(durations)

            numerator, denominator = durations[frame_index]
            assert 0 <= numerator <= 65535
            assert 1 <= denominator <= 65535

            struct.pack_into(">HH", patched, start + 20, numerator, denominator)
            checksum = zlib.crc32(patched[offset + 4 : end]) & 0xFFFFFFFF
            struct.pack_into(">I", patched, end, checksum)
            frame_index += 1

        offset = end + 4  # Include CRC.

    assert frame_index == len(durations)

    return bytes(patched)
