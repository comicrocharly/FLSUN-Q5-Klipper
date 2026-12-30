#!/usr/bin/env python3
"""Export models as JSON for the interactive browser orientation tool.

Usage:
    python3 scripts/export_preview.py [models_dir] [out_file]

Writes docs/preview/models.json with, per model, its mesh data
(positions + triangle indices, and a colour per part for the
Cage_Adaptor.step assembly). The viewer (docs/preview/index.html)
loads this file, lets the user rotate the model, and saves the
front-view orientation to docs/preview/orientations.json, which
scripts/render_models.py then uses for the screenshots.

Meshes are decimated so the JSON stays small enough for a browser:
.3mf models to 200k faces, assembly solids to 10k faces each.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_models as rm


def mesh_json(verts, faces, color):
    return {
        "positions": [round(float(x), 4) for v in verts for x in v],
        "indices": [int(i) for f in faces for i in f],
        "color": [int(c) for c in color],
    }


def main():
    models_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("models")
    out_file = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("docs/preview/models.json")

    data = {}
    for path in sorted(models_dir.glob("*.3mf")):
        t0 = time.time()
        verts, faces = rm.parse_3mf(path)
        verts, faces = rm.decimate(verts, faces, max_faces=200_000)
        data[rm.slugify(path.name)] = {
            "label": path.name,
            "parts": [mesh_json(verts, faces, rm.BASE_COLOR)],
        }
        print(f"{path.name}: {len(faces)} faces in {time.time() - t0:.1f}s", flush=True)

    cage = models_dir / "Cage_Adaptor.step"
    if cage.is_file():
        t0 = time.time()
        meshes = rm.load_assembly(cage, max_faces=10_000)
        data[rm.slugify(cage.name)] = {
            "label": cage.name,
            "parts": [mesh_json(v, f, c) for v, f, c in meshes],
        }
        print(f"{cage.name}: {len(meshes)} solids, "
              f"{sum(len(m[1]) for m in meshes)} faces in {time.time() - t0:.1f}s",
              flush=True)

    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(json.dumps(data))
    print(f"wrote {out_file} ({out_file.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
