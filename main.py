"""Entry builder: validate the poster PNG and place it into the grader output dir."""

import hashlib
import json
import os
import sys
from pathlib import Path

PNG_SIGNATURE = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A])
BYTE_LIMIT = 1_048_576
EDGE_LIMIT = 1024


def fail(msg):
    print(json.dumps({"ok": False, "error": msg}))
    return 1


def read_ihdr(blob):
    if blob[:8] != PNG_SIGNATURE:
        return None
    if blob[12:16] != b"IHDR":
        return None
    w = int.from_bytes(blob[16:20], "big")
    h = int.from_bytes(blob[20:24], "big")
    return w, h


def digest_of(path):
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def run():
    here = Path(__file__).resolve().parent
    poster = here / "entry.png"
    if not poster.is_file():
        return fail(f"missing poster at {poster}")

    blob = poster.read_bytes()
    if len(blob) > BYTE_LIMIT:
        return fail(f"poster is {len(blob)} bytes, limit is {BYTE_LIMIT}")

    ihdr = read_ihdr(blob)
    if ihdr is None:
        return fail("poster is not a valid PNG (bad signature or IHDR)")
    w, h = ihdr
    if w > EDGE_LIMIT or h > EDGE_LIMIT:
        return fail(f"poster is {w}x{h}, limit is {EDGE_LIMIT}x{EDGE_LIMIT}")

    out_root = os.environ.get("MAKEFUN_OUTPUT_DIR")
    target_dir = Path(out_root) if out_root else here / "out"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / "entry.png"
    target.write_bytes(blob)

    if target.stat().st_size != len(blob):
        return fail("byte count differs after copy")
    if digest_of(target) != hashlib.sha256(blob).hexdigest():
        return fail("sha256 differs after copy")

    print(json.dumps({
        "ok": True,
        "entry": str(target),
        "width": w,
        "height": h,
        "bytes": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(run())
