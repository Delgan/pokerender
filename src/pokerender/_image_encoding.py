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


def encode_grayscale_l2(image: Image, *, bits: int) -> bytes:
    """Encode image as grayscale PNG (2-bit luminance)."""
    assert image.mode == "L"
    scale = 255 // ((1 << bits) - 1)
    assert all(value % scale == 0 for value in image.tobytes())
    expected_transparency = (1 << bits) - 2  # Near white.
    assert image.info.get("transparency", expected_transparency) == expected_transparency
    output = BytesIO()
    pnginfo = _sbit(2) if bits > 2 else None
    image.save(output, format="PNG", bits=bits, pnginfo=pnginfo, compress_level=9)
    return output.getvalue()


def encode_truecolor_rgb5551(image: Image) -> bytes:
    """Encode image as truecolor PNG (5-bit RGB channels + 1-bit alpha)."""
    assert image.mode == "RGBA"
    output = BytesIO()
    image.save(output, format="PNG", bits=8, pnginfo=_sbit(5, 5, 5, 1), compress_level=9)
    return output.getvalue()


def encode_animated_indexed_rgb555(
    frames: list[Image],
    durations: list[tuple[int, int]],
    default_image: Image | None = None,
    *,
    bits: int,
) -> bytes:
    """Encode frames and fractional durations as indexed APNG (5-bit RGB palette)."""
    assert default_image is None or (default_image.mode == "P" and default_image.palette)
    assert all(frame.mode == "P" and frame.palette for frame in frames)
    return _encode_animated_png(frames, durations, default_image, bits=bits, pnginfo=_sbit(5, 5, 5))


def encode_animated_grayscale_l2(
    frames: list[Image],
    durations: list[tuple[int, int]],
    default_image: Image | None = None,
    *,
    bits: int,
) -> bytes:
    """Encode frames and fractional durations as grayscale APNG (2-bit luminance)."""
    assert default_image is None or default_image.mode == "L"
    assert all(frame.mode == "L" for frame in frames)
    scale = 255 // ((1 << bits) - 1)
    assert all(all(value % scale == 0 for value in frame.tobytes()) for frame in frames)
    expected = (1 << bits) - 2  # Near white.
    assert all(frame.info.get("transparency", expected) == expected for frame in frames)
    assert default_image is None or all(value % scale == 0 for value in default_image.tobytes())
    assert default_image is None or default_image.info.get("transparency", expected) == expected
    pnginfo = _sbit(2) if bits > 2 else None
    return _encode_animated_png(frames, durations, default_image, bits=bits, pnginfo=pnginfo)


def _sbit(*bits: int) -> PngInfo:
    info = PngInfo()
    info.add(b"sBIT", bytes(bits))
    return info


def _encode_animated_png(
    frames: list[Image],
    durations: list[tuple[int, int]],
    default_image: Image | None,
    *,
    bits: int,
    pnginfo: PngInfo | None,
) -> bytes:
    assert frames
    assert len(frames) == len(durations)
    assert default_image is not None or len(frames) > 1

    if default_image is None:
        first_frame = frames[0]
        append_images = frames[1:]
    else:
        first_frame = default_image
        append_images = frames

    output = BytesIO()
    first_frame.save(
        output,
        format="PNG",
        save_all=True,
        append_images=append_images,
        default_image=default_image is not None,
        loop=0,  # Omitting duration prevents Pillow from merging identical frames.
        bits=bits,
        pnginfo=pnginfo,
        compress_level=9,
    )

    # After saving the APNG with distinctive animation frames, we must re-write the chunk durations.
    # This ensures the numerator and denominator are encoded as-is without being simplified.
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
