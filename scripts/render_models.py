#!/usr/bin/env python3
"""Render top / front / side views of every model in models/.

Usage:
    python3 scripts/render_models.py [models_dir] [out_dir]

Outputs PNGs under <out_dir>/<slug>/{top,front,side}.png where <slug> is
the model filename (including extension, e.g. cage-adaptor-3mf),
lowercased with non-alphanumerics replaced by '-'.

.3mf files are parsed directly from their 3D XML (no external mesh
library needed); .step files are tessellated with CadQuery (OCCT).
Rendering is a painter's-algorithm flat-shaded rasterizer on PIL --
no GPU / X server required.
"""

import math
import re
import sys
import time
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image, ImageDraw

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PNS = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
SIZE = 480
MARGIN = 40
BASE_COLOR = (186, 198, 210)  # light grey-blue filament
LIGHT = np.array([0.45, 0.45, 0.79])  # normalized, from upper-front-right
LIGHT /= np.linalg.norm(LIGHT)


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def mat_from_transform(values):
    """3MF transform: 12 numbers, row-major 3x4 -> 4x4 homogeneous."""
    if not values:
        return np.eye(4)
    m = np.eye(4)
    vals = [float(x) for x in values.split()]
    m[:3, :3] = np.array(vals[:9]).reshape(3, 3)
    m[:3, 3] = vals[9:12]
    return m


def apply_mat(verts, mat):
    homog = np.concatenate([verts, np.ones((len(verts), 1))], axis=1)
    return (mat @ homog.T).T[:, :3]


def parse_3mf(path: Path):
    """Return (vertices Nx3, faces Mx3) for a .3mf file."""
    with zipfile.ZipFile(path) as zf:
        files = {n: zf.read(n) for n in zf.namelist() if n.endswith(".model")}
    # objects[file][id] -> ("mesh", verts, faces) | ("components", [...])
    objects = {}
    for fname, data in files.items():
        root = ET.fromstring(data)
        objs = {}
        for obj in root.iter(f"{NS}object"):
            oid = obj.get("id")
            mesh = obj.find(f"{NS}mesh")
            comps = obj.find(f"{NS}components")
            if mesh is not None:
                verts = np.array(
                    [[float(v.get("x")), float(v.get("y")), float(v.get("z"))]
                     for v in mesh.find(f"{NS}vertices")],
                    dtype=float,
                )
                faces = np.array(
                    [[int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))]
                     for t in mesh.find(f"{NS}triangles")],
                    dtype=np.int64,
                )
                objs[oid] = ("mesh", verts, faces)
            elif comps is not None:
                entries = []
                for c in comps:
                    entries.append(
                        (c.get(f"{PNS}path"), c.get("objectid"), c.get("transform"))
                    )
                objs[oid] = ("components", entries)
        objects[fname] = objs

    def resolve(fname, oid, mat):
        """Collect (verts, faces) for object oid in file fname, transformed by mat."""
        kind = objects[fname][oid]
        if kind[0] == "mesh":
            _, verts, faces = kind
            return [(apply_mat(verts, mat), faces)]
        out = []
        for ref_path, child_id, transform in kind[1]:
            child_file = ref_path.lstrip("/") if ref_path else fname
            total = mat @ mat_from_transform(transform)
            out.extend(resolve(child_file, child_id, total))
        return out

    main = "3D/3dmodel.model"
    root = ET.fromstring(files[main])
    all_verts, all_faces = [], []
    offset = 0
    for item in root.find(f"{NS}build"):
        for verts, faces in resolve(main, item.get("objectid"),
                                   mat_from_transform(item.get("transform"))):
            all_verts.append(verts)
            all_faces.append(faces + offset)
            offset += len(verts)
    return np.concatenate(all_verts), np.concatenate(all_faces)


def load_step(path: Path, tolerance=0.4):
    import cadquery as cq

    shape = cq.importers.importStep(str(path))
    solids = []
    for val in shape.vals():
        solids.extend(val.Solids() if hasattr(val, "Solids") else [val])
    # Some STEP exports contain duplicate instances of a part placed far
    # from the main assembly (e.g. >100 mm away). Keep only solids in the
    # main cluster: within 50 mm of the largest solid's bounding box.
    if len(solids) > 1:
        largest = max(solids, key=lambda s: s.Volume())
        bb = largest.BoundingBox()
        kept = []
        for solid in solids:
            sbb = solid.BoundingBox()
            gaps = max(
                bb.xmin - sbb.xmax, sbb.xmin - bb.xmax,
                bb.ymin - sbb.ymax, sbb.ymin - bb.ymax,
                bb.zmin - sbb.zmax, sbb.zmin - bb.zmax,
            )
            if gaps <= 50.0:
                kept.append(solid)
        solids = kept
    verts_all, faces_all = [], []
    offset = 0
    for solid in solids:
        verts, tris = solid.tessellate(tolerance)
        if not verts:
            continue
        verts_all.append(np.array([[v.x, v.y, v.z] for v in verts], dtype=float))
        faces_all.append(np.array(tris, dtype=np.int64) + offset)
        offset += len(verts)
    return np.concatenate(verts_all), np.concatenate(faces_all)


def decimate(verts, faces, max_faces=60000):
    """Vertex-cluster decimation: merge vertices in the same grid cell.

    Only used for very dense meshes; the cell size keeps ~180 cells
    across the longest axis, well above the 480px render resolution.
    """
    if len(faces) <= max_faces:
        return verts, faces
    extent = verts.max(axis=0) - verts.min(axis=0)
    cell = float(extent.max()) / 180.0
    if cell <= 0:
        return verts, faces
    keys = np.floor(verts / cell).astype(np.int64)
    rep = {}
    remap = np.empty(len(verts), dtype=np.int64)
    new_verts = []
    for i, key in enumerate(map(tuple, keys)):
        if key not in rep:
            rep[key] = len(new_verts)
            new_verts.append(verts[i])
        remap[i] = rep[key]
    faces = remap[faces]
    keep = (faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (
        faces[:, 0] != faces[:, 2]
    )
    return np.array(new_verts), faces[keep]


# view: (u_axis, v_axis, w_axis) -- screen-right, screen-up, away-from-camera
VIEWS = {
    "top": ((1, 0, 0), (0, 1, 0), (0, 0, -1)),      # looking down -Z
    "front": ((1, 0, 0), (0, 0, 1), (0, 1, 0)),     # looking along +Y
    "side": ((0, 1, 0), (0, 0, 1), (-1, 0, 0)),    # looking along -X
}


def render_view(verts, faces, view, out_path: Path):
    u, v, w = VIEWS[view]
    center = (verts.min(axis=0) + verts.max(axis=0)) / 2.0
    rel = verts - center
    extent_u = rel @ np.array(u, dtype=float)
    extent_v = rel @ np.array(v, dtype=float)
    span = max(extent_u.max() - extent_u.min(), extent_v.max() - extent_v.min(), 1e-9)
    scale = (SIZE / 2 - MARGIN) / (span / 2)
    tri = rel[faces]  # Mx3x3
    depth = tri.mean(axis=1) @ np.array(w, dtype=float)
    # painter: farthest first (largest depth along w = away from camera)
    order = np.argsort(-depth)
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    for idx in order:
        pts = tri[idx]
        xy = np.stack([pts @ np.array(u, dtype=float) * scale + SIZE / 2,
                       SIZE / 2 - pts @ np.array(v, dtype=float) * scale], axis=1)
        normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        n = np.linalg.norm(normal)
        shade = 0.55 + 0.45 * max(0.0, float(normal @ LIGHT / n)) if n > 0 else 0.55
        color = tuple(int(c * shade) for c in BASE_COLOR) + (255,)
        draw.polygon([tuple(p) for p in xy], fill=color)
    img.save(out_path)


def main():
    models_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("models")
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("docs/images/models")
    files = sorted(
        p for p in models_dir.iterdir()
        if p.suffix.lower() in (".3mf", ".step") and p.is_file()
    )
    for path in files:
        slug = slugify(path.name)
        dest = out_dir / slug
        dest.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        if path.suffix.lower() == ".3mf":
            verts, faces = parse_3mf(path)
        else:
            verts, faces = load_step(path)
        verts, faces = decimate(verts, faces, max_faces=10_000_000)
        print(f"{path.name}: {len(verts)} verts, {len(faces)} faces "
              f"(loaded+decimated in {time.time() - t0:.1f}s)", flush=True)
        for view in ("top", "front", "side"):
            t1 = time.time()
            render_view(verts, faces, view, dest / f"{view}.png")
            print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
