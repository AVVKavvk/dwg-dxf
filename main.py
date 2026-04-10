import ezdxf

doc = ezdxf.readfile("output/AR02-1-01-00-DWG[L]_Key_Plan_Basement_02.dxf")

print("ALL BLOCKS:")
for block in doc.blocks:
    entities = len(list(block))
    if entities == 0:
        continue
    type_counts = {}
    for e in block:
        t = e.dxftype()
        type_counts[t] = type_counts.get(t, 0) + 1
    print(f"\n  {block.name} ({entities} entities)")
    for t, c in sorted(type_counts.items(), key=lambda x: -x[1]):
        print(f"    {t}: {c}")