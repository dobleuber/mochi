"""One Bambu Studio project (3MF, P1P 0.4 nozzle, PLA) with a named plate for each piece and its own settings.

    python3 src/print_project.py OUT.3mf PROFILES_BBL "Plate name=piece.stl:tree" "Plate name=piece_with_supports.3mf" ...

A .stl (already in print orientation) prints with the slicer's tree supports (:tree; :outside keeps them to those that
stand on the bed) or none. piece.stl+break_away.stl carries a support of our own as a second part; a .3mf made by src/supports.py
keeps its own supports as a second part. "a.stl:tree;b.stl*2" puts several pieces, and copies, on one plate. PROFILES_BBL is Bambu Studio's own folder of profiles
(resources/profiles/BBL in its repository; OrcaSlicer's copy differs).
"""
import json
import pathlib
import sys
import zipfile
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

import numpy as np
import trimesh

from supports import RELS, TYPES

BED, STRIDE = 256.0, 256.0 * 1.2
GAP, ROW = 14.0, 200.0                                  # between the pieces of a plate; longest row of them
PRINTER, PROCESS, FILAMENT = "Bambu Lab P1P 0.4 nozzle", "0.20mm Standard @BBL P1P", "Bambu PLA Basic @BBL P1P"
COMMON = dict(extruder=1, layer_height=0.2, wall_loops=3, wall_generator="arachne", brim_type="outer_only", brim_width=5)
TREE = dict(enable_support=1, support_type="tree(auto)", support_threshold_angle=30)
OUTSIDE = dict(TREE, support_on_build_plate_only=1)      # nothing that stands on the piece, inside it
# The chunky pieces print denser than the shells, which three walls already fill: what the neck's strength check assumes
DENSE = dict(wall_loops=4, sparse_infill_density="60%")
BY_NAME = dict(neck=DENSE, motor_clamp=DENSE, wheel_rim=DENSE, battery_nut=DENSE, **{f"motor_stop_{k}": DENSE for k in range(1, 7)})
SUPPORT_PART = dict(wall_loops=1, sparse_infill_density="0%", top_shell_layers=0, bottom_shell_layers=1)
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"


def flat(root, kind, name):
    """A system profile with everything it inherits."""
    files = {f.stem: f for f in (root / kind).rglob("*.json")}

    def load(n):
        d = json.loads(files[n].read_text())
        out = load(d["inherits"]) if d.get("inherits") else {}
        for k in d.get("include", []):
            out.update(load(k))
        out.update(d)
        return out
    out = load(name)
    for k in ("type", "name", "inherits", "from", "setting_id", "instantiation", "include", "description", "renamed_from"):
        out.pop(k, None)
    return out


def project_settings(root):
    out = {}
    for kind, name in (("process", PROCESS), ("filament", FILAMENT), ("machine", PRINTER)):
        d = flat(root, kind, name)
        for k in ("compatible_printers", "compatible_prints", "compatible_printers_condition", "compatible_prints_condition"):
            d.pop(k, None)
        out.update(d)
    # Bambu Studio drops the whole project (plates and settings) and loads "geometry data only" unless there is one
    # filament_self_index per filament_extruder_variant: a P1P filament has two, standard and high flow
    out["filament_self_index"] = ["1"] * len(out["filament_extruder_variant"])
    out["filament_ids"] = [out.pop("filament_id")]
    out["nozzle_volume_type"] = ["Standard"]
    out.update({"name": "project_settings", "from": "project", "version": "02.00.00.00", "printer_settings_id": PRINTER,
                "print_settings_id": PROCESS, "filament_settings_id": [FILAMENT], "filament_colour": ["#D9D9D9"],
                "curr_bed_type": "Textured PEI Plate", "different_settings_to_system": ["", "", ""], "inherits_group": ["", "", ""]})
    return out


def check(c):
    """The tests Bambu Studio 2.9 makes before it accepts a project (check_project_config in its PresetBundle.cpp)."""
    n = len(c["filament_colour"])
    assert len(c["filament_extruder_variant"]) == len(c["filament_self_index"]) >= n
    assert len(c["nozzle_diameter"]) == len(c["extruder_type"]) == 1
    assert len(c["different_settings_to_system"]) == len(c["inherits_group"]) == n + 2
    assert c["machine_start_gcode"] and c["machine_end_gcode"]
    for k, v in c.items():                             # one kind of thing in each list, all of it text
        assert isinstance(v, str) or (isinstance(v, list) and all(isinstance(q, str) for q in v)), k
    return c


def pieces(spec):
    """[(part name, mesh)], settings for one plate."""
    if spec.endswith(".3mf"):
        with zipfile.ZipFile(spec) as z:
            model = ET.fromstring(z.read("3D/3dmodel.model"))
        out = []
        for o in model.iter(NS + "object"):
            if o.find(NS + "mesh") is not None:
                v = [[float(q.get(k)) for k in "xyz"] for q in o.iter(NS + "vertex")]
                f = [[int(q.get(k)) for k in ("v1", "v2", "v3")] for q in o.iter(NS + "triangle")]
                out.append((o.get("name"), trimesh.Trimesh(v, f, process=False)))
        return out, dict(enable_support=0)
    path, _, mode = spec.partition(":")
    parts = [(pathlib.Path(q).stem, trimesh.load(q)) for q in path.split("+")]
    return parts, {"tree": TREE, "outside": OUTSIDE}.get(mode, dict(enable_support=0))


def meta(d):
    return "".join(f'<metadata key="{k}" value="{escape(str(v))}"/>' for k, v in d.items())


def layout(sizes):
    """Centre of each piece from the plate's centre: rows, GAP between pieces so that their brims stay apart."""
    rows = [[]]
    for k, (w, _) in enumerate(sizes):
        if rows[-1] and sum(sizes[q][0] + GAP for q in rows[-1]) + w > ROW:
            rows.append([])
        rows[-1].append(k)
    deep = [max(sizes[k][1] for k in r) for r in rows]
    y, at = (sum(deep) + GAP * (len(rows) - 1)) / 2, {}
    assert y <= BED / 2 - 10, "too much for one plate"
    for r, d in zip(rows, deep):
        x = -(sum(sizes[k][0] for k in r) + GAP * (len(r) - 1)) / 2
        for k in r:
            at[k] = (x + sizes[k][0] / 2, y - d / 2)
            x += sizes[k][0] + GAP
        y -= d + GAP
    return [at[k] for k in range(len(sizes))]


def main():
    out, root, plates = sys.argv[1], pathlib.Path(sys.argv[2]), [a.split("=", 1) for a in sys.argv[3:]]
    objects, items, config, plate_config, i, serial = [], [], [], [], 1, 100
    cols = int(np.ceil(np.sqrt(len(plates))))
    for n, (title, specs) in enumerate(plates):
        group = []
        for spec in specs.split(";"):
            spec, _, copies = spec.partition("*")
            group += [pieces(spec)] * int(copies or 1)
        boxes = [(np.min([m.bounds[0] for _, m in parts], 0), np.max([m.bounds[1] for _, m in parts], 0)) for parts, _ in group]
        instances = []
        for (parts, settings), (lo, hi), (dx, dy) in zip(group, boxes, layout([(hi - lo)[:2] for lo, hi in boxes])):
            ids, name = [], parts[0][0]
            for q, m in parts:
                v = m.vertices - [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]]
                objects.append(f'<object id="{i}" type="model" name="{escape(q)}"><mesh><vertices>'
                               + "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(p) for p in v) + "</vertices><triangles>"
                               + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(f) for f in m.faces) + "</triangles></mesh></object>")
                ids.append(i)
                i += 1
            objects.append(f'<object id="{i}" type="model" name="{escape(name)}"><components>'
                           + "".join(f'<component objectid="{k}"/>' for k in ids) + "</components></object>")
            x, y = BED / 2 + (n % cols) * STRIDE + dx, BED / 2 - (n // cols) * STRIDE + dy
            items.append(f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.3f} {y:.3f} 0" printable="1"/>')
            config.append(f'<object id="{i}">' + meta({"name": name, **COMMON, **settings, **BY_NAME.get(name, {})})
                          + "".join(f'<part id="{k}" subtype="normal_part">' + meta(dict(name=q, **(SUPPORT_PART if j else {}))) + "</part>"
                                    for j, (k, (q, _)) in enumerate(zip(ids, parts))) + "</object>")
            instances.append("<model_instance>" + meta(dict(object_id=i, instance_id=0, identify_id=serial)) + "</model_instance>")
            serial += 1
            i += 1
        plate_config.append("<plate>" + meta(dict(plater_id=n + 1, plater_name=title, locked="false")) + "".join(instances) + "</plate>")
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">'
             '<metadata name="Application">BambuStudio-02.00.00.00</metadata><metadata name="BambuStudio:3mfVersion">1</metadata>'
             "<resources>" + "".join(objects) + "</resources><build>" + "".join(items) + "</build></model>")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", TYPES)
        z.writestr("_rels/.rels", RELS)
        z.writestr("3D/3dmodel.model", model)
        z.writestr("Metadata/model_settings.config", '<?xml version="1.0" encoding="UTF-8"?>\n<config>' + "".join(config + plate_config) + "</config>")
        z.writestr("Metadata/project_settings.config", json.dumps(check(project_settings(root)), indent=4))
    print(out, len(plates), "plates")


if __name__ == "__main__":
    main()
