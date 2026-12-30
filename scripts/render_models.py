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
XML (no external mesh library needed). Rendering is a smooth-shaded
(Gouraud) supersampled rasterizer with a z-buffer on PIL -- no GPU /
X server required. Sharp crease edges are drawn so the model stays
defined without showing the mesh triangulation.
"""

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
SIZE = 1024            # output resolution
SS = 2                  # supersampling factor (render at 2x, downsample)
MARGIN = 80             # margin in high-res pixels
BASE_COLOR = (186, 198, 210)  # light grey-blue filament
LIGHT = np.array([0.45, 0.45, 0.79])  # normalized, from upper-front-right
LIGHT /= np.linalg.norm(LIGHT)
CREASE_COS = np.cos(np.radians(25.0))  # faces differing by >25 deg = crease

PALETTE = [
    (200, 60, 60), (60, 110, 200), (60, 170, 90), (230, 160, 40),
    (150, 80, 200), (40, 170, 170), (220, 90, 160), (120, 120, 120),
    (90, 180, 60), (200, 120, 40), (70, 200, 230), (180, 90, 200),
]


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
    """Parse a .3mf file into (verts Nx3, faces Mx3) arrays."""
    with zipfile.ZipFile(path) as zf:
        files = {name: zf.read(name) for name in zf.namelist()}

    def child(parent, tag):
        """Find a child element in either the core or production NS."""
        for ns in (NS, PNS):
            el = parent.find(f"{ns}{tag}")
            if el is not None:
                return el
        return None

    def children(parent, tag):
        """All child elements with the given tag, in either NS."""
        out = []
        for ns in (NS, PNS):
            out.extend(parent.findall(f"{ns}{tag}"))
        return out

    def find_object(root, object_id):
        for container in (child(root, "resources"), root):
            if container is not None:
                for obj in children(container, "object"):
                    if obj.get("id") == str(object_id):
                        return obj
        return None

    def mesh_of(obj):
        mesh = child(obj, "mesh")
        if mesh is None:
            return None
        verts = np.array(
            [[float(v.get("x")), float(v.get("y")), float(v.get("z"))]
             for v in children(child(mesh, "vertices"), "vertex")], dtype=float)
        faces = np.array(
            [[int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))]
             for t in children(child(mesh, "triangles"), "triangle")],
            dtype=np.int64)
        return verts, faces

    def resolve(root, object_id, mat):
        """Return [(verts, faces)] for object_id, following components
        (including <source> references to other files)."""
        obj = find_object(root, object_id)
        if obj is None:
            raise ValueError(f"object {object_id} not found")
        parsed = mesh_of(obj)
        if parsed is not None:
            verts, faces = parsed
            return [(apply_mat(verts, mat), faces)]
        out = []
        for comp in children(child(obj, "components"), "component"):
            total = mat @ mat_from_transform(comp.get("transform"))
            source = comp.get("source") or comp.get(f"{PNS}path")
            if source:
                child_root = ET.fromstring(files[source.lstrip("/")])
                out.extend(resolve(child_root, comp.get("objectid"), total))
            else:
                out.extend(resolve(root, comp.get("objectid"), total))
        return out

    main = "3D/3dmodel.model"
    root = ET.fromstring(files[main])
    all_verts, all_faces = [], []
    offset = 0
    for item in child(root, "build"):
        for verts, faces in resolve(
                root, item.get("objectid"),
                mat_from_transform(item.get("transform"))):
            all_verts.append(verts)
            all_faces.append(faces + offset)
            offset += len(verts)
    return np.concatenate(all_verts), np.concatenate(all_faces)


def load_step(path: Path, tolerance=0.4):
    """Tessellate a .step assembly with CadQuery (OCCT).

    Returns a list of (verts, faces) meshes, one per solid, so the
    assembly can be rendered with a distinct colour per part.
    """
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
    meshes = []
    for solid in solids:
        verts, tris = solid.tessellate(tolerance)
        if not verts:
            continue
        meshes.append((
            np.array([[v.x, v.y, v.z] for v in verts], dtype=float),
            np.array(tris, dtype=np.int64),
        ))
    return meshes


def decimate(verts, faces, max_faces=60000):
    """Vertex-cluster decimation: merge vertices in the same grid cell.

    Only used for very dense meshes; the cell size keeps ~180 cells
    across the longest axis, well above the render resolution.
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


def crease_edges(rel, faces):
    """Vertex-index pairs of sharp edges (dihedral angle > 25 deg),
    plus boundary edges, so the model keeps definition without
    showing the full mesh triangulation."""
    tri = rel[faces]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    length = np.linalg.norm(fn, axis=1, keepdims=True)
    fn = np.divide(fn, length, out=np.zeros_like(fn), where=length > 0)
    edge_faces = {}
    for fi, (a, b, c) in enumerate(faces):
        for e in ((a, b), (b, c), (c, a)):
            edge_faces.setdefault(tuple(sorted(e)), []).append(fi)
    out = []
    for (a, b), fis in edge_faces.items():
        if len(fis) == 1 or float(fn[fis[0]] @ fn[fis[1]]) < CREASE_COS:
            out.append((a, b))
    return out


def render_meshes(meshes, view, out_path: Path, rotation=(0.0, 0.0)):
    """Render a list of (verts, faces, color) meshes into one view.

    Smooth (Gouraud) shading with a z-buffer, supersampled, with
    sharp crease edges drawn afterwards for definition.
    """
    res = SIZE * SS
    cam = np.array(CAMERA[view], dtype=float)
    cam /= np.linalg.norm(cam)
    w = -cam  # into the scene
    up = np.array([0.0, 0.0, 1.0])
    v = up - (up @ w) * w
    v /= np.linalg.norm(v)
    u = np.cross(w, v)
    u /= np.linalg.norm(u)
    # Combined bounding box over all meshes.
    lo = np.min([m[0].min(axis=0) for m in meshes], axis=0)
    hi = np.max([m[0].max(axis=0) for m in meshes], axis=0)
    center = (lo + hi) / 2.0
    if rotation != (0.0, 0.0):
        rx, ry = np.radians(rotation)
        rot_x = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)],
                          [0, np.sin(rx), np.cos(rx)]])
        rot_y = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0],
                          [-np.sin(ry), 0, np.cos(ry)]])
        rot = rot_y @ rot_x
    else:
        rot = None

    def project(verts):
        rel = verts - center
        if rot is not None:
            rel = (rot @ rel.T).T
        return rel

    rels = [project(m[0]) for m in meshes]
    ext_u = np.concatenate([r @ u for r in rels])
    ext_v = np.concatenate([r @ v for r in rels])
    span = max(ext_u.max() - ext_u.min(), ext_v.max() - ext_v.min(), 1e-9)
    scale = (res / 2 - MARGIN) / (span / 2)

    depth = np.full((res, res), np.inf)
    rgb = np.zeros((res, res, 3), dtype=np.float32)
    projected = []
    for (verts, faces, color), rel in zip(meshes, rels):
        xs = rel @ u * scale + res / 2
        ys = res / 2 - rel @ v * scale
        zs = rel @ w
        normals = vertex_normals(rel, faces)
        projected.append((rel, xs, ys, zs, normals, faces, color))
        for f in faces:
            x0, x1, x2 = xs[f]
            y0, y1, y2 = ys[f]
            xmin = max(0, int(np.floor(min(x0, x1, x2))))
            xmax = min(res - 1, int(np.ceil(max(x0, x1, x2))))
            ymin = max(0, int(np.floor(min(y0, y1, y2))))
            ymax = min(res - 1, int(np.ceil(max(y0, y1, y2))))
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
            s = 0.4 + 0.6 * np.clip(n @ LIGHT, 0.0, 1.0)
            sub_d = depth[ymin:ymax + 1, xmin:xmax + 1]
            hit = inside & (d < sub_d)
            if hit.any():
                sub_d[hit] = d[hit]
                sub_rgb = rgb[ymin:ymax + 1, xmin:xmax + 1]
                sub_rgb[hit] = np.array(color, dtype=np.float32) * s[hit, None]

    img_rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    alpha = np.where(np.isfinite(depth), 255, 0).astype(np.uint8)
    img = Image.fromarray(np.dstack([img_rgb, alpha]), "RGBA")
    # Draw sharp crease edges (depth-tested at the midpoint) so the
    # model stays defined without showing the mesh triangulation.
    draw = ImageDraw.Draw(img)
    tol = 0.005 * span
    for rel, xs, ys, zs, normals, faces, color in projected:
        for a, b in crease_edges(rel, faces):
            mx = int(round((xs[a] + xs[b]) / 2))
            my = int(round((ys[a] + ys[b]) / 2))
            if not (0 <= mx < res and 0 <= my < res):
                continue
            if depth[my, mx] >= (zs[a] + zs[b]) / 2 - tol:
                draw.line([(xs[a], ys[a]), (xs[b], ys[b])],
                          fill=(30, 30, 30, 255), width=1)
    img.resize((SIZE, SIZE), Image.LANCZOS).save(out_path)


def render_assembly(path: Path, out_dir: Path):
    """Render top/front/side views of a single .step assembly file.

    Each solid gets a distinct colour; the front view is rotated
    120 deg on X so the whole effector is clearly visible.
    """
    dest = out_dir / slugify(path.name)
    dest.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    meshes = []
    for i, (verts, faces) in enumerate(load_step(path)):
        # The assembly tessellates to ~1M faces; decimate per solid.
        verts, faces = decimate(verts, faces)
        meshes.append((verts, faces, PALETTE[i % len(PALETTE)]))
    print(f"{path.name}: {len(meshes)} solids, "
          f"{sum(len(m[1]) for m in meshes)} faces "
          f"(tessellated+decimated in {time.time() - t0:.1f}s)", flush=True)
    for view in ("top", "front", "side"):
        t1 = time.time()
        rotation = (120.0, 0.0) if view == "front" else (0.0, 0.0)
        render_meshes(meshes, view, dest / f"{view}.png", rotation=rotation)
        print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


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
            render_meshes([(verts, faces, BASE_COLOR)], view,
                          dest / f"{view}.png",
                          rotation=VIEW_ROTATIONS.get((slug, view), (0.0, 0.0)))
            print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
