# doc = ezdxf.readfile("output/AR-Z-1001-CC1-01.dxf")
import ezdxf
import math
import openpyxl

doc = ezdxf.readfile("output/AR02-2-02-00-DWG[K]_Key Plan Level 02.dxf")
# doc = ezdxf.readfile("output/AR-Z-1001-CC1-01.dxf")


block = doc.blocks.get("Drawing_1_2")

MM_TO_M = 1 / 1000
AREA_FACTOR = 1 / 1e6  # mm² to m²

def shoelace_area(vertices):
    """Calculate area from vertices using Shoelace formula"""
    pts = [(v[0], v[1]) for v in vertices]
    n = len(pts)
    area = 0
    for j in range(n):
        x1, y1 = pts[j]
        x2, y2 = pts[(j + 1) % n]
        area += x1 * y2 - x2 * y1
    return abs(area) / 2

boq = {}
# print("Available blocks:", [b.name for b in doc.blocks])

print("Available blocks:")
for b in doc.blocks:
    print(b.name)
    print("---------------------------")

block = doc.blocks.get("Drawing_1_2")
if block is None:
    print("Warning: Block 'Drawing_1_2' not found! Defaulting to Modelspace.")
    block = doc.modelspace()

for e in block:
    layer = e.dxf.layer
    etype = e.dxftype()

    if layer not in boq:
        boq[layer] = {"length_m": 0, "area_m2": 0, "count": 0}

    if etype == "LINE":
        length = math.dist(e.dxf.start, e.dxf.end)
        boq[layer]["length_m"] += length * MM_TO_M

    elif etype == "LWPOLYLINE":
        try:
            boq[layer]["length_m"] += e.length() * MM_TO_M
        except:
            pass
        try:
            area = abs(e.area())
            boq[layer]["area_m2"] += area * AREA_FACTOR
        except:
            pass

    elif etype == "HATCH":
        for path in e.paths:
            if hasattr(path, 'vertices') and path.is_closed and len(path.vertices) >= 3:
                area = shoelace_area(path.vertices)
                boq[layer]["area_m2"] += area * AREA_FACTOR

    elif etype in ("INSERT", "CIRCLE", "ARC"):
        boq[layer]["count"] += 1

# Print results
print("\n" + "=" * 75)
print(f"{'Layer':<35} {'Length (m)':>12} {'Area (m²)':>12} {'Count':>8}")
print("=" * 75)
for layer, data in sorted(boq.items()):
    print(f"{layer:<35} {data['length_m']:>12.3f} {data['area_m2']:>12.3f} {data['count']:>8}")

# Layer descriptions
layer_descriptions = {
    "Site_Plant.2":           "Landscaping / Planting",
    "Site_Context.2":         "Existing Buildings / Context",
    "Site_Context_Detail.2":  "Site Detail Elements",
    "Site_Road.2":            "Roads / Pavements",
    "Grid_Boundary.1":        "Site Boundary",
    "Anno_CC1-&-2.1":         "Annotations",
    "Anno_Site.1":            "Site Annotations",
}

# Export to Excel
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "BOQ"

# Style headers
header_row = ["#", "Layer", "Description", "Length (m)", "Area (m²)", "Count", "Unit"]
ws.append(header_row)

# Bold headers
from openpyxl.styles import Font, PatternFill, Alignment
for cell in ws[1]:
    cell.font = Font(bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor="2F4F8F")
    cell.alignment = Alignment(horizontal="center")

i = 1
for layer, data in sorted(boq.items()):
    if layer == "0":
        continue

    desc = layer_descriptions.get(layer, layer)

    if data["area_m2"] > 0:
        unit = "m²"
    elif data["length_m"] > 0:
        unit = "m"
    else:
        unit = "nos"

    ws.append([
        i, layer, desc,
        round(data["length_m"], 3),
        round(data["area_m2"], 3),
        data["count"],
        unit
    ])

    # Alternate row color
    fill_color = "EEF2FF" if i % 2 == 0 else "FFFFFF"
    for cell in ws[i + 1]:
        cell.fill = PatternFill("solid", fgColor=fill_color)

    i += 1

# Auto column width
for col in ws.columns:
    max_len = max(len(str(cell.value or "")) for cell in col)
    ws.column_dimensions[col[0].column_letter].width = max_len + 4

wb.save("boq_output.xlsx")
print("\n✅ BOQ saved to boq_output.xlsx")
