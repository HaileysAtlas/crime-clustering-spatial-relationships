# =====================================================================================================
# Paper 1 (Richardson & Curtin) - ArcGIS Pro confirmation of the STREET-SEGMENT results (2024)
#
# HOW TO RUN (any ArcGIS Pro notebook or the Python window; no project needed):
#   open this file in Notepad, copy everything, paste it into ONE notebook cell, and run it
#   (pasting is the most reliable way; Box Drive can block exec(open(...)) on a file that is not downloaded)
#
# Needs the files in the same folder: Paper1_Segments_<City>_2024.shp, Paper1_Segments_<City>_NetworkNeighbors.csv,
# Paper1_Segments_<City>_PythonBins.csv, Paper1_Segments_Settings.csv.
# Writes: Paper1_Segments.gdb, two .swm files, Paper1_Segments_ArcGIS_Compare.csv, Paper1_Segments_OHSA.txt
#
# Steps: 1) import segments   2) network-contiguity weights (.swm) from the neighbor table
#        3) Gi* for 6 relationships x 4 crime types per city, compared segment by segment with Python
#        4) Optimized Hot Spot Analysis on all-crime segment counts (reports the scale it chose)
# Expect roughly 20-40 minutes; the zone of indifference runs are the slowest. Progress prints as it goes.
# =====================================================================================================
import arcpy, csv, os, time, shutil, glob
# Box Drive sometimes refuses direct reads (OSError 22), so every input is copied to a local working folder first,
# the analysis runs there, and the two result files are copied back to Box at the end.
BOX = r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\StreetSegment_Example"
FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Paper1_Segments_Work")
os.makedirs(FOLDER, exist_ok=True)
def _copy(src, dst):
    for k in range(5):
        try: shutil.copyfile(src, dst); return
        except OSError: time.sleep(3)
    raise OSError("Could not copy " + src + " (open the Box folder in File Explorer, right-click > Make available offline, then rerun)")
need = [f for f in os.listdir(BOX) if f.startswith("Paper1_Segments_") and not f.endswith((".gdb", ".swm"))]
for f in need: _copy(os.path.join(BOX, f), os.path.join(FOLDER, f))
print(f"Copied {len(need)} input files to {FOLDER}")
CITIES = ["Chicago", "Houston"]
RUN_GI, RUN_OHSA = True, True
arcpy.env.overwriteOutput = True
GDB = os.path.join(FOLDER, "Paper1_Segments.gdb")
if not arcpy.Exists(GDB): arcpy.management.CreateFileGDB(FOLDER, "Paper1_Segments.gdb")
SET = {r["City"]: r for r in csv.DictReader(open(os.path.join(FOLDER, "Paper1_Segments_Settings.csv")))}
FIELDS = {"All": "ALL_C", "Violent": "VIOL_C", "Property": "PROP_C", "Narcotics": "NARC_C"}
SPEC = {"IVD": "INVERSE_DISTANCE", "IVD2": "INVERSE_DISTANCE_SQUARED", "FDB": "FIXED_DISTANCE_BAND",
        "ZOID": "ZONE_OF_INDIFFERENCE", "KNN": "K_NEAREST_NEIGHBORS", "NET": "GET_SPATIAL_WEIGHTS_FROM_FILE"}
rows = []; t0 = time.time()
for city in CITIES:
    thr = float(SET[city]["Threshold_ft"])
    fc = os.path.join(GDB, f"Seg_{city}")
    arcpy.conversion.ExportFeatures(os.path.join(FOLDER, f"Paper1_Segments_{city}_2024.shp"), fc)
    # step 2: network contiguity weights. ArcGIS reads an ASCII weights file directly (first line = ID field name,
    # then "ID NEIGHBOR_ID WEIGHT"), which avoids the table-conversion step that failed on Box/CSV field types.
    if "SEGID" not in [f.name for f in arcpy.ListFields(fc)]:
        arcpy.management.AddField(fc, "SEGID", "LONG")
    arcpy.management.CalculateField(fc, "SEGID", "int(!SEG_ID!)", "PYTHON3")
    swm = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network.txt")
    with open(os.path.join(FOLDER, f"Paper1_Segments_{city}_NetworkNeighbors.csv")) as f_in, open(swm, "w") as f_out:
        f_out.write("SEGID\n")
        for r in csv.DictReader(f_in):
            f_out.write(f"{int(float(r['SEG_ID']))} {int(float(r['NID']))} 1\n")
    oid2seg = {o: int(s) for o, s in arcpy.da.SearchCursor(fc, ["OID@", "SEG_ID"])}
    py = {}
    with open(os.path.join(FOLDER, f"Paper1_Segments_{city}_PythonBins.csv")) as f:
        for r in csv.DictReader(f): py[int(r["SEG_ID"])] = r
    if RUN_GI:
        for cat, fld in FIELDS.items():
            for sp, concept in SPEC.items():
                out = os.path.join(GDB, f"Gi_{city}_{cat}_{sp}")
                kw = dict(Distance_Method="EUCLIDEAN_DISTANCE", Standardization="NONE")
                if sp in ("IVD", "IVD2", "FDB", "ZOID"): kw["Distance_Band_or_Threshold_Distance"] = thr
                if sp == "KNN": kw["number_of_neighbors"] = 4
                if sp == "NET": kw["Weights_Matrix_File"] = swm
                try:
                    arcpy.stats.HotSpots(fc, fld, out, concept, **kw)
                except Exception as e:
                    print(f"{city} {cat} {sp} FAILED: {str(e).strip().splitlines()[-1]}")
                    rows.append(dict(City=city, Crime=cat, Spec=sp, Segments=0, Hot95=-1, Cold95=-1, Bins_identical_pct=-1)); continue
                hot = cold = same = 0; n = 0
                for src, b in arcpy.da.SearchCursor(out, ["SOURCE_ID", "Gi_Bin"]):
                    seg = oid2seg[src]; n += 1
                    hot += b >= 2; cold += b <= -2; same += int(py[seg][f"{cat[:4]}_{sp}"]) == b
                rows.append(dict(City=city, Crime=cat, Spec=sp, Segments=n, Hot95=hot, Cold95=cold, Bins_identical_pct=round(100 * same / n, 3)))
                print(f"{city:8s} {cat:9s} {sp:5s} hot {hot:6d} cold {cold:6d}  bins identical {100*same/n:7.3f}%   ({(time.time()-t0)/60:.1f} min)")
                with open(os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare.csv"), "w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    if RUN_OHSA:
        out = os.path.join(GDB, f"OHSA_{city}_All")
        res = arcpy.stats.OptimizedHotSpotAnalysis(fc, out, "ALL_C")
        msg = res.getMessages()
        hot = sum(1 for (b,) in arcpy.da.SearchCursor(out, ["Gi_Bin"]) if b >= 2)
        cold = sum(1 for (b,) in arcpy.da.SearchCursor(out, ["Gi_Bin"]) if b <= -2)
        with open(os.path.join(FOLDER, "Paper1_Segments_OHSA.txt"), "a" if city != CITIES[0] else "w") as f:
            f.write(f"===== {city}: 95% hot {hot}, 95% cold {cold}\n{msg}\n\n")
        print(f"{city} OHSA: 95% hot {hot}, cold {cold}. Scale and messages saved to Paper1_Segments_OHSA.txt")
for f in ("Paper1_Segments_ArcGIS_Compare.csv", "Paper1_Segments_OHSA.txt"):
    if os.path.exists(os.path.join(FOLDER, f)):
        try: shutil.copyfile(os.path.join(FOLDER, f), os.path.join(BOX, f))
        except OSError: print("Could not copy", f, "back to Box; it is in", FOLDER)
print("Done. The two result files are in", BOX, "and", FOLDER)
