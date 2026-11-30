# =====================================================================================================
# Paper 1 - network-contiguity COMPARISON only (v7, Nov 19, 2026). Nothing is rerun.
# The v6 cell ran Hot Spot Analysis successfully with the .gwt weights file; only the comparison failed,
# because outputs made from a weights file carry the ID field (SEGID) instead of SOURCE_ID.
# This cell reads the eight GiNET_* outputs from the newest Net_*.gdb and compares them with Python.
# =====================================================================================================
import arcpy, csv, os, glob, shutil
FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Paper1_Segments_Work")
BOX = r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\StreetSegment_Example"
OUTCSV = os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare_v5.csv")
GDB = sorted(glob.glob(os.path.join(FOLDER, "Net_*.gdb")))[-1]; print("Reading", GDB)
done = {}
if os.path.exists(OUTCSV):
    for r in csv.DictReader(open(OUTCSV)): done[(r["City"], r["Crime"], r["Spec"])] = r
for city in ["Houston", "Chicago"]:
    py = {int(float(r["SEG_ID"])): r for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_PythonBins.csv")))}
    for cat in ["All", "Violent", "Property", "Narcotics"]:
        out = os.path.join(GDB, f"GiNET_{city}_{cat}")
        if not arcpy.Exists(out): print(city, cat, "output not found"); continue
        names = [f.name for f in arcpy.ListFields(out)]
        idf = "SEGID" if "SEGID" in names else ("SEG_ID" if "SEG_ID" in names else None)
        if idf is None: print(city, cat, "no ID field; fields are:", names); continue
        hot = cold = same = n = 0
        with arcpy.da.SearchCursor(out, [idf, "Gi_Bin"]) as cur:
            for s, b in cur:
                n += 1; hot += b >= 2; cold += b <= -2; same += int(py[int(s)][f"{cat[:4]}_NET"]) == b
        pct = round(100 * same / n, 3)
        done[(city, cat, "NET")] = dict(City=city, Crime=cat, Spec="NET", Segments=n, Hot95=hot, Cold95=cold, Bins_identical_pct=pct, Note=".gwt weights file")
        print(f"{city:8s} {cat:9s} NET   hot {hot:6d} cold {cold:6d}  bins identical {pct:7.3f}%")
with open(OUTCSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["City", "Crime", "Spec", "Segments", "Hot95", "Cold95", "Bins_identical_pct", "Note"], extrasaction="ignore")
    w.writeheader(); w.writerows(done.values())
try: shutil.copyfile(OUTCSV, os.path.join(BOX, os.path.basename(OUTCSV))); print("Copied to Box")
except OSError: print("Could not copy to Box; the file is in", FOLDER)
print("\nAll results in", os.path.basename(OUTCSV), ":")
for k, r in sorted(done.items()): print(f"{r['City']:8s} {r['Crime']:9s} {r['Spec']:5s} hot {r['Hot95']:>6} cold {r['Cold95']:>6}  identical {r['Bins_identical_pct']}%")
