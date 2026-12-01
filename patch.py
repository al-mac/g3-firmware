#!/usr/bin/env python3
"""Build the "always manual source" firmware for the Samsung Odyssey G3 27" (S27AG32 / LS27AG32x).

Takes Samsung's official firmware (S27AG32.zip, or the MJE-G3227AGLA-1003.0.bin inside it),
verifies it, and writes a patched image that never switches input on its own.

    python3 patch.py S27AG32.zip             -> MJE-G3227AGLA-1007.0.bin  (patched)
    python3 patch.py S27AG32.zip --revert    -> MJE-G3227AGLA-1008.0.bin  (stock code, to go back)

Only the Python standard library is used.
"""
import argparse
import hashlib
import sys
import zipfile
from pathlib import Path

ORIG_NAME = "MJE-G3227AGLA-1003.0.bin"
ORIG_SHA256 = "4541c4b018f1f3cb9e3a1e5bd0ef6ddb3f47dd18827a430bd6c78cf2d65e19f5"
ORIG_VERSION = b"MJE-G3227AGLA-1003.0"
VERSION_COUNT = 34  # the version string appears twice in each 64 KB bank (plus a few extra)

# (file offset, original bytes, patched bytes, description)
PATCHES = [
    (0x0C00F, "90a009", "02c09a",
     "bank 0:C00F  'find the other port with a signal' -> LJMP to its own tail (returns current port)"),
    (0x0EC96, "7f01", "801c",
     "bank 0:EC96  'next port to scan' -> SJMP to its own tail (returns current port)"),
]

BUILDS = {
    # name: (version string, apply code patches?, expected sha256 of output)
    "patched": (b"MJE-G3227AGLA-1007.0", True,
                "8c6c5b7733fee4b61b12f6a622ae999b1c646f0f253a13be30d048d275f44261"),
    "revert": (b"MJE-G3227AGLA-1008.0", False,
               "2fe54815a16aaf2c2b559c351c4e07a30857dc706b8abef8f3bafd426966a58d"),
}


def die(msg):
    sys.exit(f"error: {msg}")


def load_original(path: Path) -> bytes:
    if not path.exists():
        die(f"{path} not found")
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            if ORIG_NAME not in z.namelist():
                die(f"{path} does not contain {ORIG_NAME} (found: {', '.join(z.namelist())})")
            data = z.read(ORIG_NAME)
    else:
        data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != ORIG_SHA256:
        die(f"input is not the expected {ORIG_NAME}\n  expected sha256 {ORIG_SHA256}\n  got      {digest}")
    return data


def build(data: bytes, kind: str) -> tuple[str, bytes]:
    version, apply_code, expected = BUILDS[kind]
    out = bytearray(data)
    if apply_code:
        for off, old, new, desc in PATCHES:
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            if out[off:off + len(old)] != old:
                die(f"unexpected bytes at 0x{off:05x}: {out[off:off + len(old)].hex()}")
            out[off:off + len(new)] = new
            print(f"  0x{off:05x}  {old.hex(' ')} -> {new.hex(' ')}   {desc}")
    if out.count(ORIG_VERSION) != VERSION_COUNT:
        die("unexpected number of version strings")
    out = out.replace(ORIG_VERSION, version)
    print(f"  version string: {ORIG_VERSION.decode()} -> {version.decode()} ({VERSION_COUNT} occurrences)")
    digest = hashlib.sha256(out).hexdigest()
    if digest != expected:
        die(f"output hash mismatch (expected {expected}, got {digest})")
    return version.decode() + ".bin", bytes(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path, help="S27AG32.zip or MJE-G3227AGLA-1003.0.bin from Samsung")
    ap.add_argument("--revert", action="store_true",
                    help="build stock code with a higher version number (1008.0) to undo the patch")
    ap.add_argument("-o", "--outdir", type=Path, default=Path("."), help="output directory (default: .)")
    args = ap.parse_args()

    data = load_original(args.input)
    print(f"input OK: {ORIG_NAME} (sha256 {ORIG_SHA256[:16]}...)")
    name, out = build(data, "revert" if args.revert else "patched")
    args.outdir.mkdir(parents=True, exist_ok=True)
    dest = args.outdir / name
    dest.write_bytes(out)
    print(f"wrote {dest}  (sha256 {hashlib.sha256(out).hexdigest()})")


if __name__ == "__main__":
    main()
