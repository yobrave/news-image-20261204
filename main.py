"""news-image-20261204 entry builder.

Reads the finished poster from the repo root, sanity-checks it against the
competition gate (real PNG, 1024px edges, under 1 MiB), then copies it into
the output directory the grader points at via MAKEFUN_OUTPUT_DIR. Prints a
single JSON receipt line and exits 0 on success, 1 on any gate failure.
"""

import hashlib
import json
import os
import shutil
import struct
import sys

MAX_BYTES = 1024 * 1024
MAX_EDGE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def receipt(ok, **fields):
    fields["ok"] = ok
    print(json.dumps(fields))
    return 0 if ok else 1


def probe_png(raw):
    """Return (width, height) for a PNG byte string, or None if malformed."""
    if raw[:8] != PNG_MAGIC:
        return None
    length, kind = struct.unpack(">I4s", raw[8:16])
    if kind != b"IHDR" or length != 13:
        return None
    width, height = struct.unpack(">II", raw[16:24])
    return width, height


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    if not os.path.isfile(src):
        return receipt(False, error="entry.png not found next to builder")

    with open(src, "rb") as fh:
        payload = fh.read()

    if len(payload) > MAX_BYTES:
        return receipt(False, error=f"poster oversized: {len(payload)} > {MAX_BYTES} bytes")

    dims = probe_png(payload)
    if dims is None:
        return receipt(False, error="entry.png is not a decodable PNG")
    width, height = dims
    if max(width, height) > MAX_EDGE:
        return receipt(False, error=f"poster {width}x{height} exceeds {MAX_EDGE}px edge")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(here, "out")
    os.makedirs(out_dir, exist_ok=True)
    dst = os.path.join(out_dir, "entry.png")
    shutil.copyfile(src, dst)

    echo = open(dst, "rb").read()
    if echo != payload:
        return receipt(False, error="copied bytes differ from source")

    return receipt(True, entry=dst, width=width, height=height,
                   bytes=len(payload), sha256=hashlib.sha256(payload).hexdigest())


if __name__ == "__main__":
    sys.exit(main(sys.argv))
