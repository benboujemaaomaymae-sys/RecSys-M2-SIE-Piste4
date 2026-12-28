from pathlib import Path
import gzip

root = Path(__file__).resolve().parent
for name in ("item_neighbors.json", "ondevice_catalog.json"):
    parts = sorted((root / "assets").glob(name + ".gz.part*"))
    if not parts:
        raise RuntimeError("Modèle absent : " + name)
    dest = root / "data" / "processed" / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(gzip.decompress(b"".join(p.read_bytes() for p in parts)))
