"""Puts freshly drawn pictures into models that are already packed. Usage: relabel.py diner=dinerslip [into=folder]"""

import io
import json
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WORLD, DRAWN = ROOT / "public" / "world", ROOT / "assets" / "generated"


def relabel(model: str, picture: str, into: Path) -> None:
    data = (WORLD / f"{model}.glb").read_bytes()
    long = struct.unpack_from("<I", data, 12)[0]
    gltf, body = json.loads(data[20 : 20 + long]), bytearray(data[28 + long :])
    image = next(image for image in gltf["images"] if image["name"] == picture)
    old = gltf["bufferViews"][image["bufferView"]]
    before = Image.open(io.BytesIO(body[old.get("byteOffset", 0) :][: old["byteLength"]]))
    after, packed = Image.open(next(DRAWN.glob(f"{picture}.*"))).resize(before.size, Image.LANCZOS), io.BytesIO()
    after.convert(before.mode).save(packed, "WEBP", quality=90, method=6)
    body += b"\0" * (-len(body) % 4)
    old["byteOffset"], old["byteLength"] = len(body), packed.tell()
    body += packed.getvalue()
    body += b"\0" * (-len(body) % 4)
    gltf["buffers"][old["buffer"]]["byteLength"] = len(body)
    head = json.dumps(gltf, separators=(",", ":")).encode()
    head += b" " * (-len(head) % 4)
    whole = struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(body)) + struct.pack("<I4s", len(head), b"JSON") + head + struct.pack("<I4s", len(body), b"BIN\0") + body
    (into / f"{model}.glb").write_bytes(whole)
    print(model, picture, before.size, before.mode, len(data), "->", len(whole))


pairs = dict(pair.split("=") for pair in sys.argv[1:])
into = Path(pairs.pop("into", WORLD))
for model, picture in pairs.items():
    relabel(model, picture, into)
