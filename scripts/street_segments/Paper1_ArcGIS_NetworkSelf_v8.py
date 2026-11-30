# =====================================================================================================
# Paper 1 - network contiguity WITH each segment as its own neighbor (v8, Nov 19, 2026)
# Why: ArcGIS adds the feature itself (weight 1) to Gi* for distance and k-nearest relationships, but NOT when the
# neighbors come from a weights file. The v6/v7 counts (3,157 Chicago; 3,040 Houston, all crime) equal Gi without the
# feature itself, exactly as recomputed in Python. Adding "i i 1" for every segment gives Gi*, as in the paper.
# Runs 8 Hot Spot Analyses (~1 min each) and updates Paper1_Segments_ArcGIS_Compare_v5.csv.
# =====================================================================================================
import arcpy, csv, os, glob, shutil, time
FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Paper1_Segments_Work")
BOX = r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\StreetSegment_Example"
OUTCSV = os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare_v5.csv")
CRIMES = {"All": "ALL_C", "Violent": "VIOL_C", "Property": "PROP_C", "Narcotics": "NARC_C"}
arcpy.env.overwriteOutput = True
GDB = sorted(glob.glob(os.path.join(FOLDER, "Net_*.gdb")))[-1]; print("Using", GDB)
done = {}
for r in csv.DictReader(open(OUTCSV)): done[(r["City"], r["Crime"], r["Spec"])] = r
for city in ["Houston", "Chicago"]:
    fc = os.path.join(GDB, f"Seg_{city}")
    py = {int(float(r["SEG_ID"])): r for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_PythonBins.csv")))}
    ids = [s for (s,) in arcpy.da.SearchCursor(fc, ["SEGID"])]
    gwt = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network_self.gwt")
    with open(gwt, "w") as f:
        f.write("SEGID\n")
        for s in ids: f.write(f"{s} {s} 1\n")
        for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_NetworkNeighbors.csv"))):
            f.write(f"{int(float(r['SEG_ID']))} {int(float(r['NID']))} 1\n")
    for cat, fld in CRIMES.items():
        out = os.path.join(GDB, f"GiNETself_{city}_{cat}"); t = time.time()
        arcpy.stats.HotSpots(fc, fld, out, "GET_SPATIAL_WEIGHTS_FROM_FILE", "EUCLIDEAN_DISTANCE", "NONE", Weights_Matrix_File=gwt)
        idf = "SEGID" if "SEGID" in [x.name for x in arcpy.ListFields(out)] else "SOURCE_ID"
        hot = cold = same = n = 0
        with arcpy.da.SearchCursor(out, [idf, "Gi_Bin"]) as cur:
            for s, b in cur:
                n += 1; hot += b >= 2; cold += b <= -2; same += int(py[int(s)][f"{cat[:4]}_NET"]) == b
        pct = round(100 * same / n, 3)
        done[(city, cat, "NET")] = dict(City=city, Crime=cat, Spec="NET", Segments=n, Hot95=hot, Cold95=cold, Bins_identical_pct=pct, Note=".gwt with self-neighbors")
        print(f"{city:8s} {cat:9s} NET   hot {hot:6d} cold {cold:6d}  bins identical {pct:7.3f}%   ({time.time()-t:.0f} s)")
with open(OUTCSV, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["City", "Crime", "Spec", "Segments", "Hot95", "Cold95", "Bins_identical_pct", "Note"], extrasaction="ignore")
    w.writeheader(); w.writerows(done.values())
try: shutil.copyfile(OUTCSV, os.path.join(BOX, os.path.basename(OUTCSV))); print("Copied to Box")
except OSError: print("Could not copy to Box; the file is in", FOLDER)
