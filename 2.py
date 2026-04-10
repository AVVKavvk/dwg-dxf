from ezdxf.addons import odafc
import ezdxf
import math
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment


# Directly read DWG file!
doc = odafc.readfile('output/AR-Z-1051-EW-CC2-01.dxf')


block = doc.blocks.get("Drawing_3_2")

# --- Inspect first LWPOLYLINE on each key layer ---
target_layers = [
    "Struct_Foundation-Pile.3",
    "Struct_Foundation-Retaining.3",
    "Struct_Concrete-Capping-Beam.3",
    "Site_Terrain-Existing.2",
]

seen = set()

for e in block:
    layer = e.dxf.layer
    etype = e.dxftype()

    if layer in target_layers and layer not in seen:
        if etype == "LWPOLYLINE":
            seen.add(layer)
            print(f"\n{'='*60}")
            print(f"LWPOLYLINE on layer: {layer}")
            print(f"  is_closed: {e.is_closed}")
            print(f"  vertex count: {len(e)}")
            print(f"  first 3 vertices: {list(e.vertices())[:3]}")
            try:
                print(f"  length(): {e.length():.4f}")
            except Exception as ex:
                print(f"  length() error: {ex}")
            try:
                print(f"  area(): {e.area():.6f}")
            except Exception as ex:
                print(f"  area() error: {ex}")

        elif etype == "HATCH" and layer not in seen:
            seen.add(layer)
            print(f"\n{'='*60}")
            print(f"HATCH on layer: {layer}")
            print(f"  paths count: {len(e.paths)}")
            for i, path in enumerate(e.paths):
                print(f"  Path {i}: {type(path).__name__}")
                if hasattr(path, 'vertices'):
                    print(f"    vertices: {len(path.vertices)}")
                    print(f"    is_closed: {path.is_closed}")
                    print(f"    sample: {path.vertices[:2]}")
                if hasattr(path, 'edges'):
                    print(f"    edges: {len(path.edges)}")
                    for j, edge in enumerate(path.edges[:2]):
                        print(f"      edge {j}: {type(edge).__name__} → {edge}")