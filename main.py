#!/usr/bin/env python3
"""Deny Everything: The Cat on the Keyboard.

The artwork itself -- a huge orange tabby sitting ON the keyboard, one
paw still planted on the glowing red ENTER key, the other paw raised in
a "who, me?" denial, eyes darting sideways under a crooked halo, while
the monitor behind it glows with gibberish already stamped SENT to 47
people -- is shipped in this repository as ``assets/entry.png``.

Why a shipped asset instead of drawing at run time?
----------------------------------------------------
The first version of this entry drew the whole scene programmatically
with a third-party imaging library.  That was elegant, but it made the
entry depend on that package being importable in the grading
environment.  When it is not available there, the script dies on its
very first import and produces no output at all -- the worst possible
failure mode for a
one-image entry, because a perfect picture that never gets written
scores exactly the same as a blank one.

So the rendering step now happens once, ahead of time, and the finished
1024x1024 PNG is committed to the repository.  This script's only job
at run time is to deliver that image, byte for byte, to
``/output/entry.png`` -- and to prove, before and after copying, that
what it delivered really is the intended image:

* the source file exists and is not empty;
* it starts with the PNG signature;
* its first chunk is a well-formed IHDR declaring 1024x1024 pixels;
* every chunk's CRC-32 matches the chunk's type and data, so the file
  is not truncated or corrupted;
* it ends with an IEND chunk;
* it is at most 1 MiB, as the bounty requires;
* after copying, the destination's SHA-256 digest and size match the
  source's exactly, so the delivered bytes are identical.

Everything here uses only the Python standard library, so the script
runs under ``python3 -P -s main.py`` (no user site-packages, no
environment-dependent import paths) on any stock Python 3 install.

The destination defaults to ``/output/entry.png`` and can be overridden
with the ``ENTRY_OUT`` environment variable, which is handy for local
testing without touching the real output directory.
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants describing the expected entry image.
# ---------------------------------------------------------------------------

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # 1 MiB hard limit from the bounty rules.

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# The artwork, committed next to this script.  Resolving it relative to
# __file__ (rather than the current working directory) means the entry
# still works if the grader launches the script from somewhere else.
REPO_ROOT = Path(__file__).resolve().parent
ASSET_PATH = REPO_ROOT / "assets" / "entry.png"

DEFAULT_OUTPUT = Path("/output/entry.png")


class EntryError(RuntimeError):
    """Raised when the shipped image fails any verification step."""


# ---------------------------------------------------------------------------
# PNG verification (standard library only, no imaging package needed).
# ---------------------------------------------------------------------------

def _iter_chunks(data):
    """Yield ``(chunk_type, chunk_data)`` pairs from raw PNG bytes.

    The caller is responsible for having checked the 8-byte signature.
    Each chunk on disk is: 4-byte big-endian length, 4-byte type,
    ``length`` bytes of data, 4-byte CRC-32 of (type + data).  Any
    structural problem -- a truncated header, a length that runs past
    the end of the file, a CRC mismatch -- raises EntryError instead
    of silently yielding garbage.
    """
    offset = len(PNG_SIGNATURE)
    total = len(data)
    while offset < total:
        # A chunk needs at least length(4) + type(4) + CRC(4) bytes.
        if offset + 12 > total:
            raise EntryError(
                f"truncated PNG: only {total - offset} byte(s) left "
                f"at offset {offset}, too few for a chunk"
            )
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > total:
            raise EntryError(
                f"truncated PNG: chunk {chunk_type!r} at offset "
                f"{offset} claims {length} data byte(s) but the file "
                f"ends before its CRC"
            )
        chunk_data = data[data_start:data_end]
        (stored_crc,) = struct.unpack(">I", data[data_end:crc_end])
        actual_crc = zlib.crc32(chunk_type)
        actual_crc = zlib.crc32(chunk_data, actual_crc) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise EntryError(
                f"corrupt PNG: CRC mismatch in chunk {chunk_type!r} "
                f"at offset {offset} (stored {stored_crc:#010x}, "
                f"computed {actual_crc:#010x})"
            )
        yield chunk_type, chunk_data
        offset = crc_end
        if chunk_type == b"IEND":
            # IEND is by definition the last chunk; anything after it
            # would be trailing junk, which we refuse to ship.
            if offset != total:
                raise EntryError(
                    f"corrupt PNG: {total - offset} trailing byte(s) "
                    f"after the IEND chunk"
                )
            return
    raise EntryError("corrupt PNG: file ended without an IEND chunk")


def verify_png(data, source_description):
    """Check that ``data`` is exactly the entry image we mean to ship.

    Returns ``(width, height)`` on success and raises EntryError with
    a specific, human-readable reason on any failure.  Checking this
    in the delivery script (instead of trusting the file blindly)
    means a damaged asset fails loudly here rather than producing a
    silently wrong submission.
    """
    if not data:
        raise EntryError(f"{source_description} is empty")
    if len(data) > MAX_BYTES:
        raise EntryError(
            f"{source_description} is {len(data)} bytes, over the "
            f"{MAX_BYTES}-byte (1 MiB) limit"
        )
    if not data.startswith(PNG_SIGNATURE):
        raise EntryError(
            f"{source_description} does not start with the PNG "
            f"signature; first bytes are {data[:8]!r}"
        )

    width = height = None
    saw_idat = False
    for index, (chunk_type, chunk_data) in enumerate(_iter_chunks(data)):
        if index == 0:
            # The PNG spec requires IHDR to be the first chunk, and
            # its first eight data bytes are width and height.
            if chunk_type != b"IHDR":
                raise EntryError(
                    f"{source_description}: first chunk is "
                    f"{chunk_type!r}, expected b'IHDR'"
                )
            if len(chunk_data) != 13:
                raise EntryError(
                    f"{source_description}: IHDR chunk is "
                    f"{len(chunk_data)} bytes, expected 13"
                )
            width, height = struct.unpack(">II", chunk_data[:8])
            bit_depth = chunk_data[8]
            color_type = chunk_data[9]
            if width != EXPECTED_WIDTH or height != EXPECTED_HEIGHT:
                raise EntryError(
                    f"{source_description} is {width}x{height}, "
                    f"expected {EXPECTED_WIDTH}x{EXPECTED_HEIGHT}"
                )
            if bit_depth not in (1, 2, 4, 8, 16):
                raise EntryError(
                    f"{source_description}: implausible IHDR bit "
                    f"depth {bit_depth}"
                )
            if color_type not in (0, 2, 3, 4, 6):
                raise EntryError(
                    f"{source_description}: implausible IHDR color "
                    f"type {color_type}"
                )
            # The remaining IHDR bytes are compression method, filter
            # method, and interlace method.  The PNG specification
            # only defines compression method 0 and filter method 0,
            # and interlace is either 0 (none) or 1 (Adam7); anything
            # else means the header was not written by a real encoder
            # and decoders may reject the file outright.
            compression, filtering, interlace = chunk_data[10:13]
            if compression != 0:
                raise EntryError(
                    f"{source_description}: unknown IHDR compression "
                    f"method {compression}, expected 0"
                )
            if filtering != 0:
                raise EntryError(
                    f"{source_description}: unknown IHDR filter "
                    f"method {filtering}, expected 0"
                )
            if interlace not in (0, 1):
                raise EntryError(
                    f"{source_description}: unknown IHDR interlace "
                    f"method {interlace}, expected 0 or 1"
                )
        elif chunk_type == b"IDAT":
            # IDAT chunks carry the actual compressed pixel data; an
            # image without any would be a header with no picture.
            saw_idat = True

    if width is None:
        raise EntryError(f"{source_description}: no IHDR chunk found")
    if not saw_idat:
        raise EntryError(
            f"{source_description}: no IDAT chunk found, so the file "
            f"contains no pixel data"
        )
    return width, height


def chunk_inventory(data):
    """Return a compact ``TYPE:size`` summary of a PNG's chunks.

    This is purely diagnostic: when a human reads the run log they can
    see at a glance that the delivered file really contains an IHDR,
    real IDAT pixel data, and a terminating IEND, without needing to
    open the image.  It reuses the same CRC-checking chunk iterator
    as verification, so producing the summary re-validates the file
    one more time on the way through.
    """
    parts = []
    for chunk_type, chunk_data in _iter_chunks(data):
        name = chunk_type.decode("ascii", errors="replace")
        parts.append(f"{name}:{len(chunk_data)}")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Locating the asset and delivering it.
# ---------------------------------------------------------------------------

def find_asset():
    """Return the path of the shipped entry image.

    The canonical location is ``assets/entry.png`` beside this script.
    As a fallback (for example if the script was copied somewhere on
    its own during local testing) we also look relative to the current
    working directory.  If neither exists we fail with a message that
    names both places we looked, so the problem is obvious from logs.
    """
    candidates = [ASSET_PATH, Path.cwd() / "assets" / "entry.png"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    looked = ", ".join(str(c) for c in candidates)
    raise EntryError(f"entry image not found; looked in: {looked}")


def sha256_hex(data):
    """Hex SHA-256 digest of ``data`` -- our byte-identity check."""
    return hashlib.sha256(data).hexdigest()


def deliver(source_path, destination):
    """Copy the verified image to ``destination`` and prove identity.

    The copy is written to a temporary file in the destination
    directory first and then moved into place with ``os.replace``, so
    a crash mid-write can never leave a half-written entry.png behind
    for a grader to pick up.  Afterwards the destination is read back
    and compared against the source by size, SHA-256 digest, and full
    byte equality, and re-verified as a PNG in its own right.
    """
    data = source_path.read_bytes()
    width, height = verify_png(data, f"source image {source_path}")
    source_digest = sha256_hex(data)

    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path = destination.with_name(destination.name + ".tmp")
    try:
        with open(temp_path, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, destination)
    finally:
        # If anything above failed before the replace, do not leave
        # the temporary file lying around in the output directory.
        if temp_path.exists():
            temp_path.unlink()

    delivered = destination.read_bytes()
    verify_png(delivered, f"delivered image {destination}")
    if len(delivered) != len(data):
        raise EntryError(
            f"delivered image is {len(delivered)} bytes but the "
            f"source is {len(data)} bytes"
        )
    delivered_digest = sha256_hex(delivered)
    if delivered_digest != source_digest:
        raise EntryError(
            f"delivered image digest {delivered_digest} does not "
            f"match source digest {source_digest}"
        )
    if delivered != data:
        raise EntryError("delivered image bytes differ from the source")

    return width, height, len(data), source_digest


def main(argv=None):
    """Entry point: deliver assets/entry.png to /output/entry.png."""
    destination = Path(os.environ.get("ENTRY_OUT", str(DEFAULT_OUTPUT)))
    try:
        source_path = find_asset()
        width, height, size, digest = deliver(source_path, destination)
    except (EntryError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"{destination} {width}x{height} {size} bytes "
        f"sha256={digest} (copied from {source_path})"
    )
    print(f"chunks: {chunk_inventory(destination.read_bytes())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
