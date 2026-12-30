#!/usr/bin/env python3
"""Render top / front / side views of every .3mf model in models/.

Usage:
    python3 scripts/render_models.py [models_dir] [out_dir]
    python3 scripts/render_models.py --step <file.step> [out_dir]

Outputs PNGs under <out_dir>/<slug>/{top,front,side}.png where <slug> is
the model filename (including extension, e.g. cage-adaptor-3mf),
lowercased with non-alphanumerics replaced by '-'. Each view is taken
from a slightly angled (perspective) camera position, not perfectly
orthographic.

Only .3mf files are rendered (the print-ready models); .step CAD
sources are skipped. .3mf files are parsed directly from their 3D
XML (no external mesh library needed). Rendering is a painter's-
algorithm flat-shaded rasterizer on PIL -- no GPU / X server required.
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
    """Tessellate a .step assembly with CadQuery (OCCT)."""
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


def render_assembly(path: Path, out_dir: Path):
    """Render top/front/side views of a single .step assembly file."""
    dest = out_dir / slugify(path.name)
    dest.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    verts, faces = load_step(path)
    # The assembly tessellates to ~1M faces; decimate for render speed.
    verts, faces = decimate(verts, faces)
    print(f"{path.name}: {len(verts)} verts, {len(faces)} faces "
          f"(tessellated+decimated in {time.time() - t0:.1f}s)", flush=True)
    for view in ("top", "front", "side"):
        t1 = time.time()
        render_view(verts, faces, view, dest / f"{view}.png")
        print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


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


# Camera offset direction (from the object toward the camera) per view.
# Each view is taken from a slightly angled position so the model shows
# perspective detail instead of a perfectly flat orthographic projection.
CAMERA = {
    "top": (0.5, -0.5, 1.0),      # above, slightly from the front-right
    "front": (0.5, -1.0, 0.45),   # from the front, slightly right and above
    "side": (1.0, 0.5, 0.45),     # from the side, slightly from the front
}


# Per-model view overrides: (slug, view) -> (rot_x_deg, rot_y_deg).
# The duct gallery photo is shown rotated 180 deg on X and 90 deg on Y.
VIEW_ROTATIONS = {("dualspaut-duct-v3-3mf", "front"): (180.0, 90.0)}


def vertex_normals(verts, faces):
    """Area-weighted averaged normals per vertex (smooth shading)."""
    tri = verts[faces]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    acc = np.zeros_like(verts)
    np.add.at(acc, faces[:, 0], fn)
    np.add.at(acc, faces[:, 1], fn)
    np.add.at(acc, faces[:, 2], fn)
    length = np.linalg.norm(acc, axis=1, keepdims=True)
    return np.divide(acc, length, out=np.zeros_like(acc), where=length > 0)


def render_view(verts, faces, view, out_path: Path, rotation=(0.0, 0.0)):
    """Smooth-shaded rasterizer: interpolates normals across each
    triangle so mesh facets stay invisible (Gouraud shading + z-buffer)."""
    cam = np.array(CAMERA[view], dtype=float)
    cam /= np.linalg.norm(cam)
    w = -cam  # into the scene
    up = np.array([0.0, 0.0, 1.0])
    v = up - (up @ w) * w
    v /= np.linalg.norm(v)
    u = np.cross(w, v)
    u /= np.linalg.norm(u)
    center = (verts.min(axis=0) + verts.max(axis=0)) / 2.0
    rel = verts - center
    if rotation != (0.0, 0.0):
        rx, ry = np.radians(rotation)
        rot_x = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)],
                          [0, np.sin(rx), np.cos(rx)]])
        rot_y = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0],
                          [-np.sin(ry), 0, np.cos(ry)]])
        rel = (rot_y @ rot_x @ rel.T).T
    extent_u = rel @ u
    extent_v = rel @ v
    span = max(extent_u.max() - extent_u.min(),
               extent_v.max() - extent_v.min(), 1e-9)
    scale = (SIZE / 2 - MARGIN) / (span / 2)
    xs = rel @ u * scale + SIZE / 2
    ys = SIZE / 2 - rel @ v * scale
    zs = rel @ w
    normals = vertex_normals(rel, faces)
    depth = np.full((SIZE, SIZE), np.inf)
    shade = np.zeros((SIZE, SIZE), dtype=np.float32)
    for f in faces:
        x0, x1, x2 = xs[f]
        y0, y1, y2 = ys[f]
        xmin = max(0, int(np.floor(min(x0, x1, x2))))
        xmax = min(SIZE - 1, int(np.ceil(max(x0, x1, x2))))
        ymin = max(0, int(np.floor(min(y0, y1, y2))))
        ymax = min(SIZE - 1, int(np.ceil(max(y0, y1, y2))))
        if xmin > xmax or ymin > ymax:
            continue
        denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if denom == 0:
            continue
        px, py = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5,
                             np.arange(ymin, ymax + 1) + 0.5)
        w0 = ((y1 - y2) * (px - x2) + (x2 - x1) * (py - y2)) / denom
        w1 = ((y2 - y0) * (px - x2) + (x0 - x2) * (py - y2)) / denom
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-7) & (w1 >= -1e-7) & (w2 >= -1e-7)
        if not inside.any():
            continue
        d = w0 * zs[f[0]] + w1 * zs[f[1]] + w2 * zs[f[2]]
        n = (w0[..., None] * normals[f[0]] + w1[..., None] * normals[f[1]]
             + w2[..., None] * normals[f[2]])
        n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12
        s = 0.55 + 0.45 * np.clip(n @ LIGHT, 0.0, 1.0)
        sub_d = depth[ymin:ymax + 1, xmin:xmax + 1]
        sub_s = shade[ymin:ymax + 1, xmin:xmax + 1]
        hit = inside & (d < sub_d)
        sub_d[hit] = d[hit]
        sub_s[hit] = s[hit]
    rgb = np.stack([np.clip(BASE_COLOR[i] * shade, 0, 255)
                    for i in range(3)], axis=-1).astype(np.uint8)
    alpha = np.where(np.isfinite(depth), 255, 0).astype(np.uint8)
    Image.fromarray(np.dstack([rgb, alpha]), "RGBA").save(out_path)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--step":
        # Render a single .step assembly (e.g. the full effector)
        # instead of the .3mf gallery set.
        out_dir = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("docs/images/models")
        render_assembly(Path(sys.argv[2]), out_dir)
        return
    models_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("models")
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("docs/images/models")
    files = sorted(
        p for p in models_dir.iterdir()
        if p.suffix.lower() == ".3mf" and p.is_file()
    )
    for path in files:
        slug = slugify(path.name)
        dest = out_dir / slug
        dest.mkdir(parents=True, exist_ok=True)
        t0 = time.time()
        verts, faces = parse_3mf(path)
        verts, faces = decimate(verts, faces, max_faces=10_000_000)
        print(f"{path.name}: {len(verts)} verts, {len(faces)} faces "
              f"(loaded+decimated in {time.time() - t0:.1f}s)", flush=True)
        for view in ("top", "front", "side"):
            t1 = time.time()
            render_view(verts, faces, view, dest / f"{view}.png",
                         rotation=VIEW_ROTATIONS.get((slug, view), (0.0, 0.0)))
            print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
