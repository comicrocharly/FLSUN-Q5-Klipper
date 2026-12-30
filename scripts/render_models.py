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
XML (no external mesh library needed). Rendering is a flat-shaded,
supersampled rasterizer with a z-buffer on PIL -- no GPU / X server
required. Faces are shaded per-face and no triangle outlines are
drawn, so only the solid is shown.
"""

import json
import re
import sys
import time
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import numpy as np
from PIL import Image

NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PNS = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
SIZE = 1024            # output resolution
SS = 2                  # supersampling factor (render at 2x, downsample)
MARGIN = 80             # margin in high-res pixels
BASE_COLOR = (186, 198, 210)  # light grey-blue filament
LIGHT = np.array([0.45, 0.45, 0.79])  # normalized, from upper-front-right
LIGHT /= np.linalg.norm(LIGHT)

# Fallback for STEP solids whose presentation colour cannot be
# recovered (the dominant STEP colour, "Acciaio - Satinato").
DEFAULT_STEEL = (160, 160, 160)

# Colour overrides for the Cage_Adaptor.step assembly, keyed by brep
# id (matched to OCCT solids by vertex signature). The printed parts
# are shown in their real build colours instead of the CAD file's
# generic presentation colours: plate (Q5_Basisplatte) in black
# anodized aluminium, cage and 5015 fan support in white, 5015 fan
# in black. The merged Duct_Dualspout_v3.step is recoloured black
# in load_assembly.
CAGE_COLOR_OVERRIDES = {
    701: (52, 54, 58),    # Q5_Basisplatte (plate): black anodized aluminium
    731: (242, 242, 242),  # 5015Fan_Support: white
    734: (30, 30, 30),    # Radial_Fan_50x15 v8 (5015 fan): black
    735: (242, 242, 242),  # Cage_Adaptor: white
}
DUCT_COLOR = (30, 30, 30)  # Duct_Dualspout_v3: black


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


def parse_step_entities(path: Path):
    """Parse a STEP file into {id: (type, body)} from its DATA section."""
    text = Path(path).read_text()
    return {int(m.group(1)): (m.group(2), m.group(3))
            for m in re.finditer(r"#(\d+)=(\w+)\((.*?)\)\s*;", text, re.S)}


def step_brep_colors(path: Path):
    """Map brep ids to the presentation colours stored in the STEP file.

    Follows STYLED_ITEM -> PRESENTATION_STYLE_ASSIGNMENT -> ... ->
    FILL_AREA_STYLE_COLOUR -> COLOUR_RGB. Returns {id: (r, g, b)} with
    components in 0..1.
    """
    ents = parse_step_entities(path)

    def first_ref(body):
        m = re.search(r"#(\d+)", body)
        return int(m.group(1)) if m else None

    def resolve_style(style_id):
        seen, cur = set(), style_id
        while cur and cur not in seen:
            seen.add(cur)
            typ, body = ents.get(cur, (None, None))
            if typ == "COLOUR_RGB":
                nums = re.findall(r"-?\d+\.?\d*", body)
                return tuple(float(x) for x in nums[-3:])
            cur = first_ref(body)
            if cur is None:
                return None
        return None

    colors = {}
    for eid, (typ, body) in ents.items():
        if typ == "STYLED_ITEM":
            refs = [int(x) for x in re.findall(r"#(\d+)", body)]
            if len(refs) >= 2:
                color = resolve_style(refs[0])
                if color:
                    colors[refs[1]] = color
    return colors


def step_brep_signatures(path: Path):
    """Map brep ids to a rotation/translation-invariant signature.

    The signature is the sorted list of distances of the shell's
    vertex points from their centroid. It is used to match tessellated
    OCCT solids back to the breps they came from: the STEP reader
    returns solids in no particular order and drops presentation
    colours, but each solid keeps the vertex points of its brep.
    """
    from collections import deque
    ents = parse_step_entities(path)

    def refs(body):
        return [int(x) for x in re.findall(r"#(\d+)", body)]

    def cart_point(eid):
        nums = re.findall(r"-?\d+\.?\d*(?:E[+-]?\d+)?", ents[eid][1])
        return tuple(float(x) for x in nums[:3])

    signatures = {}
    for eid, (typ, body) in ents.items():
        if typ not in ("MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS"):
            continue
        seen, queue, pts = set(), deque([refs(body)[0]]), []
        while queue:
            cur = queue.popleft()
            if cur in seen or cur not in ents:
                continue
            seen.add(cur)
            ctype, cbody = ents[cur]
            if ctype == "VERTEX_POINT":
                pts.append(cart_point(refs(cbody)[0]))
                continue
            queue.extend(refs(cbody))
        if pts:
            arr = np.array(pts)
            signatures[eid] = np.sort(
                np.linalg.norm(arr - arr.mean(axis=0), axis=1))
    return signatures


def load_step(path: Path, tolerance=0.4, color_overrides=None):
    """Tessellate a .step assembly with CadQuery (OCCT).

    Returns a list of (verts, faces, color) meshes, one per solid,
    coloured with the presentation colours stored in the STEP file
    (matched back to their breps by vertex signature). Brep ids in
    color_overrides {brep_id: (r, g, b)} take precedence over the
    stored presentation colours.
    """
    import cadquery as cq
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.BRep import BRep_Tool
    from OCP.TopoDS import TopoDS

    shape = cq.importers.importStep(str(path))
    solids = []
    for val in shape.vals():
        solids.extend(val.Solids() if hasattr(val, "Solids") else [val])
    # Some STEP exports contain duplicate instances of a part placed far
    # from the main assembly. Keep only the main connected cluster:
    # solids whose bounding boxes are within 20 mm of each other form
    # one component, and only the component with the largest total
    # volume is kept. (Comparing against the single largest solid's
    # bounding box wrongly dropped parts below it, e.g. the plate.)
    if len(solids) > 1:
        bboxes = [s.BoundingBox() for s in solids]
        parent = list(range(len(solids)))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for i in range(len(solids)):
            for j in range(i + 1, len(solids)):
                a, b = bboxes[i], bboxes[j]
                gaps = max(
                    a.xmin - b.xmax, b.xmin - a.xmax,
                    a.ymin - b.ymax, b.ymin - a.ymax,
                    a.zmin - b.zmax, b.zmin - a.zmax,
                )
                if gaps <= 20.0:
                    ra, rb = find(i), find(j)
                    if ra != rb:
                        parent[ra] = rb
        components = {}
        for i in range(len(solids)):
            components.setdefault(find(i), []).append(i)
        main = max(components.values(),
                   key=lambda idxs: sum(solids[i].Volume() for i in idxs))
        solids = [solids[i] for i in main]
    colors = step_brep_colors(path)
    signatures = step_brep_signatures(path)

    def solid_signature(solid):
        exp = TopExp_Explorer(solid.wrapped, TopAbs_ShapeEnum.TopAbs_VERTEX)
        pts = set()
        while exp.More():
            p = BRep_Tool.Pnt_s(TopoDS.Vertex_s(exp.Current()))
            pts.add((round(p.X(), 4), round(p.Y(), 4), round(p.Z(), 4)))
            exp.Next()
        arr = np.array(sorted(pts))
        return np.sort(np.linalg.norm(arr - arr.mean(axis=0), axis=1))

    def solid_color(solid):
        try:
            sig = solid_signature(solid)
        except Exception:
            return DEFAULT_STEEL
        best, best_d = None, np.inf
        for brep_id, bsig in signatures.items():
            if len(bsig) != len(sig):
                continue
            d = float(np.linalg.norm(sig - bsig))
            if d < best_d:
                best, best_d = brep_id, d
        if best is not None and best_d < 1.0:
            if color_overrides and best in color_overrides:
                return color_overrides[best]
            if best in colors:
                return tuple(round(c * 255) for c in colors[best])
        return DEFAULT_STEEL

    meshes = []
    for solid in solids:
        verts, tris = solid.tessellate(tolerance)
        if not verts:
            continue
        meshes.append((
            np.array([[v.x, v.y, v.z] for v in verts], dtype=float),
            np.array(tris, dtype=np.int64),
            solid_color(solid),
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
# The duct gallery photo is shown rotated 30 deg on X and -90 deg on Y.
VIEW_ROTATIONS = {("dualspaut-duct-v3-3mf", "front"): (30.0, -90.0)}


def render_meshes(meshes, view, out_path: Path, rotation=(0.0, 0.0)):
    """Render a list of (verts, faces, color) meshes into one view.

    Flat shading with a z-buffer, supersampled. No triangle
    outlines are drawn.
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
    if len(rotation) == 2:
        rotation = (*rotation, 0.0)
    if any(rotation):
        rx, ry, rz = np.radians(rotation)
        rot_x = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)],
                          [0, np.sin(rx), np.cos(rx)]])
        rot_y = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0],
                          [-np.sin(ry), 0, np.cos(ry)]])
        rot_z = np.array([[np.cos(rz), -np.sin(rz), 0],
                          [np.sin(rz), np.cos(rz), 0], [0, 0, 1]])
        rot = rot_z @ rot_y @ rot_x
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
    for (verts, faces, color), rel in zip(meshes, rels):
        xs = rel @ u * scale + res / 2
        ys = res / 2 - rel @ v * scale
        zs = rel @ w
        # Flat shading: one shade per face from its normal. No triangle
        # outlines are drawn -- only the solid is shown.
        tri = rel[faces]
        fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        flen = np.linalg.norm(fn, axis=1)
        fn = fn / np.where(flen > 0, flen, 1.0)[:, None]
        face_shade = 0.45 + 0.55 * np.clip(fn @ LIGHT, 0.0, 1.0)
        for fi, f in enumerate(faces):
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
            sub_d = depth[ymin:ymax + 1, xmin:xmax + 1]
            hit = inside & (d < sub_d)
            if hit.any():
                sub_d[hit] = d[hit]
                sub_rgb = rgb[ymin:ymax + 1, xmin:xmax + 1]
                sub_rgb[hit] = np.array(color, dtype=np.float32) * face_shade[fi]

    img_rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    alpha = np.where(np.isfinite(depth), 255, 0).astype(np.uint8)
    Image.fromarray(np.dstack([img_rgb, alpha]), "RGBA").resize(
        (SIZE, SIZE), Image.LANCZOS).save(out_path)


def load_assembly(path: Path, max_faces: int = 60_000):
    """Load a .step assembly as decimated (verts, faces, color) meshes.

    Each solid is coloured with the presentation colour stored in
    the STEP file. If a sibling Duct_Dualspout_v3.step exists (same
    coordinate system, hanging below the plate) it is merged into
    the assembly.
    """
    meshes = []
    for verts, faces, color in load_step(path, color_overrides=CAGE_COLOR_OVERRIDES):
        # The assembly tessellates to ~1M faces; decimate per solid.
        verts, faces = decimate(verts, faces, max_faces=max_faces)
        meshes.append((verts, faces, color))
    duct = path.parent / "Duct_Dualspout_v3.step"
    if duct.is_file():
        for verts, faces, color in load_step(duct):
            verts, faces = decimate(verts, faces, max_faces=max_faces)
            meshes.append((verts, faces, DUCT_COLOR))
        print(f"  merged {duct.name}", flush=True)
    return meshes


def load_orientations():
    """Load saved front-view orientations from the browser tool.

    Returns {slug: {"front": (rx, ry, rz)}} from
    docs/preview/orientations.json (written by the orientation
    viewer). Missing or malformed file -> empty dict, so the
    built-in defaults in VIEW_ROTATIONS / render_assembly apply.
    """
    path = Path(__file__).resolve().parent.parent / "docs" / "preview" / "orientations.json"
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    out = {}
    for slug, views in data.items():
        if not isinstance(views, dict):
            continue
        for view, rot in views.items():
            try:
                rot = tuple(float(a) for a in rot)
            except (TypeError, ValueError):
                continue
            out.setdefault(slug, {})[view] = rot
    return out


def render_assembly(path: Path, out_dir: Path):
    """Render top/front/side views of a single .step assembly file.

    The front view uses the orientation saved with the browser
    orientation tool (docs/preview/orientations.json) when present,
    otherwise a 180 deg turn about the vertical (Z) axis plus a
    -20 deg tilt on X.
    """
    dest = out_dir / slugify(path.name)
    dest.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    meshes = load_assembly(path)
    print(f"{path.name}: {len(meshes)} solids, "
          f"{sum(len(m[1]) for m in meshes)} faces "
          f"(tessellated+decimated in {time.time() - t0:.1f}s)", flush=True)
    saved = load_orientations().get(slugify(path.name), {})
    for view in ("top", "front", "side"):
        t1 = time.time()
        rotation = saved.get(view, (-20.0, 0.0, 180.0) if view == "front" else (0.0, 0.0))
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
    saved = load_orientations()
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
            rotation = saved.get(slug, {}).get(view, VIEW_ROTATIONS.get((slug, view), (0.0, 0.0)))
            render_meshes([(verts, faces, BASE_COLOR)], view,
                          dest / f"{view}.png", rotation=rotation)
            print(f"  {view}: {time.time() - t1:.1f}s", flush=True)


if __name__ == "__main__":
    main()
