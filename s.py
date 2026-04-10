"""
dxf_to_json.py
--------------
Reads a DXF file and dumps ALL entities from ALL blocks into output.json
as a single flat array: [ {entity1}, {entity2}, ... ]

Usage:
    python dxf_to_json.py <path_to_dxf_file>
"""

import sys
import json
from collections import Counter
import ezdxf


def vec_to_list(v):
    if v is None:
        return None
    try:
        return [round(float(x), 6) for x in v]
    except Exception:
        return str(v)


def base_props(entity, block_name):
    return {
        "block":       block_name,
        "handle":      entity.dxf.get("handle", None),
        "entity_type": entity.dxftype(),
        "layer":       entity.dxf.get("layer", "0"),
        "linetype":    entity.dxf.get("linetype", None),
        "lineweight":  entity.dxf.get("lineweight", None),
        "color_index": entity.dxf.get("color", None),
        "true_color":  entity.dxf.get("true_color", None),
        "visible":     entity.dxf.get("invisible", 0) == 0,
    }


def serialize_entity(entity, block_name):
    t = entity.dxftype()
    b = base_props(entity, block_name)

    try:
        if t == "LINE":
            b.update({"start": vec_to_list(entity.dxf.start), "end": vec_to_list(entity.dxf.end)})

        elif t == "ARC":
            b.update({"center": vec_to_list(entity.dxf.center), "radius": round(entity.dxf.radius, 6),
                      "start_angle": round(entity.dxf.start_angle, 6), "end_angle": round(entity.dxf.end_angle, 6)})

        elif t == "CIRCLE":
            b.update({"center": vec_to_list(entity.dxf.center), "radius": round(entity.dxf.radius, 6)})

        elif t == "ELLIPSE":
            b.update({"center": vec_to_list(entity.dxf.center), "major_axis": vec_to_list(entity.dxf.major_axis),
                      "ratio": round(entity.dxf.ratio, 6), "start_param": round(entity.dxf.start_param, 6),
                      "end_param": round(entity.dxf.end_param, 6)})

        elif t == "LWPOLYLINE":
            pts = [{"x": round(p[0],6), "y": round(p[1],6), "start_width": round(p[2],6),
                    "end_width": round(p[3],6), "bulge": round(p[4],6)}
                   for p in entity.get_points("xyseb")]
            b.update({"closed": entity.closed, "elevation": entity.dxf.get("elevation", 0), "vertices": pts})

        elif t == "POLYLINE":
            b.update({"closed": bool(entity.is_closed),
                      "vertices": [vec_to_list(v.dxf.location) for v in entity.vertices]})

        elif t == "SPLINE":
            b.update({"degree": entity.dxf.degree, "closed": entity.closed,
                      "control_points": [vec_to_list(p) for p in entity.control_points],
                      "knots": [round(k,6) for k in entity.knots],
                      "weights": list(entity.weights) if entity.weights else []})

        elif t == "INSERT":
            attribs = [{"tag": a.dxf.tag, "text": a.dxf.text,
                        "insert": vec_to_list(a.dxf.insert), "height": a.dxf.get("height", None)}
                       for a in entity.attribs]
            b.update({"block_name": entity.dxf.name, "insert": vec_to_list(entity.dxf.insert),
                      "x_scale": entity.dxf.get("xscale", 1.0), "y_scale": entity.dxf.get("yscale", 1.0),
                      "z_scale": entity.dxf.get("zscale", 1.0), "rotation": entity.dxf.get("rotation", 0.0),
                      "attribs": attribs})

        elif t == "TEXT":
            b.update({"text": entity.dxf.text, "insert": vec_to_list(entity.dxf.insert),
                      "height": entity.dxf.get("height", None), "rotation": entity.dxf.get("rotation", 0.0),
                      "style": entity.dxf.get("style", None)})

        elif t == "MTEXT":
            b.update({"text": entity.text, "insert": vec_to_list(entity.dxf.insert),
                      "char_height": entity.dxf.get("char_height", None),
                      "attachment_point": entity.dxf.get("attachment_point", None),
                      "style": entity.dxf.get("style", None)})

        elif t == "HATCH":
            boundaries = []
            for path in entity.paths:
                if path.PATH_TYPE == "PolylinePath":
                    boundaries.append({"type": "polyline", "is_closed": path.is_closed,
                                       "vertices": [[round(v[0],6), round(v[1],6)] for v in path.vertices]})
                else:
                    edges = []
                    for edge in path.edges:
                        et = edge.EDGE_TYPE
                        if et == "LineEdge":
                            edges.append({"edge": "line", "start": vec_to_list(edge.start), "end": vec_to_list(edge.end)})
                        elif et == "ArcEdge":
                            edges.append({"edge": "arc", "center": vec_to_list(edge.center),
                                          "radius": round(edge.radius,6), "start_angle": round(edge.start_angle,6),
                                          "end_angle": round(edge.end_angle,6)})
                        elif et == "EllipseEdge":
                            edges.append({"edge": "ellipse", "center": vec_to_list(edge.center),
                                          "major_axis": vec_to_list(edge.major_axis), "ratio": round(edge.ratio,6)})
                        elif et == "SplineEdge":
                            edges.append({"edge": "spline",
                                          "control_points": [vec_to_list(p) for p in edge.control_points]})
                        else:
                            edges.append({"edge": et})
                    boundaries.append({"type": "edge", "edges": edges})
            b.update({"pattern_name": entity.dxf.get("pattern_name", None),
                      "solid_fill": entity.has_solid_fill, "boundaries": boundaries})

        elif t == "DIMENSION":
            b.update({"dim_type": entity.dxf.get("dimtype", None),
                      "defpoint": vec_to_list(entity.dxf.get("defpoint", None)),
                      "defpoint2": vec_to_list(entity.dxf.get("defpoint2", None)),
                      "defpoint3": vec_to_list(entity.dxf.get("defpoint3", None)),
                      "text_midpoint": vec_to_list(entity.dxf.get("text_midpoint", None)),
                      "text": entity.dxf.get("text", None), "dim_style": entity.dxf.get("dimstyle", None)})

        elif t == "POINT":
            b.update({"location": vec_to_list(entity.dxf.location)})

        elif t in ("SOLID", "TRACE", "3DFACE"):
            b.update({"vtx0": vec_to_list(entity.dxf.get("vtx0", None)),
                      "vtx1": vec_to_list(entity.dxf.get("vtx1", None)),
                      "vtx2": vec_to_list(entity.dxf.get("vtx2", None)),
                      "vtx3": vec_to_list(entity.dxf.get("vtx3", None))})

        elif t == "LEADER":
            b.update({"vertices": [vec_to_list(v) for v in entity.vertices]})

        elif t == "ATTDEF":
            b.update({"tag": entity.dxf.tag, "prompt": entity.dxf.get("prompt", None),
                      "text": entity.dxf.text, "insert": vec_to_list(entity.dxf.insert),
                      "height": entity.dxf.get("height", None)})

        elif t == "VIEWPORT":
            b.update({"center": vec_to_list(entity.dxf.get("center", None)),
                      "width": entity.dxf.get("width", None), "height": entity.dxf.get("height", None),
                      "view_center": vec_to_list(entity.dxf.get("view_center_point", None)),
                      "view_height": entity.dxf.get("view_height", None)})

        else:
            raw = {}
            for key in entity.dxf.all_existing_dxf_attribs():
                try:
                    val = entity.dxf.get(key)
                    raw[key] = vec_to_list(val) if hasattr(val, '__iter__') and not isinstance(val, str) else val
                except Exception:
                    pass
            b["raw_dxf"] = raw

    except Exception as ex:
        b["parse_error"] = str(ex)

    return b


def main():
    doc = ezdxf.readfile("output/AR02-2-02-00-DWG[K]_Key Plan Level 02.dxf")

    all_objects = []
    for block in doc.blocks:
        for entity in block:
            all_objects.append(serialize_entity(entity, block.name))

    output_path = "output.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_objects, f, indent=2, ensure_ascii=False)

    print(f"\nDone! {len(all_objects)} objects written to {output_path}")
    counts = Counter(o["entity_type"] for o in all_objects)
    print("Entity type breakdown:")
    for etype, count in counts.most_common():
        print(f"  {etype}: {count}")


if __name__ == "__main__":
    main()
