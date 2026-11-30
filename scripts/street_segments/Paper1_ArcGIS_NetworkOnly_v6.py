# =====================================================================================================
# Paper 1 - network-contiguity check only (v6, Nov 19, 2026). Run AFTER the v5 cell has finished,
# in a NEW cell of the same notebook (or any notebook). Uses the files v5 already copied to
# Documents\Paper1_Segments_Work and adds its results to Paper1_Segments_ArcGIS_Compare_v5.csv.
#
# v5 errors: CONVERT_TABLE -> ERROR 000582; ASCII .txt -> ERROR 000814 (invalid file type).
# This cell tries three routes per city and stops at the first that works:
#   A) the same ASCII weights saved with the .gwt extension (the extension .txt is not accepted)
#   B) a .swm written with ArcGIS's own writer (WeightsUtilities.SWMWriter in the Pro install)
#   C) contiguity of 0.5-ft buffers around each segment (segments that touch at an intersection are neighbors;
#      differs from the Python list only where streets cross without an intersection, e.g. overpasses)
# =====================================================================================================
import arcpy, csv, os, sys, time, shutil, traceback, inspect, glob
FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Paper1_Segments_Work")
BOX = r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\StreetSegment_Example"
CITIES = ["Houston", "Chicago"]
CRIMES = {"All": "ALL_C", "Violent": "VIOL_C", "Property": "PROP_C", "Narcotics": "NARC_C"}
OUTCSV = os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare_v5.csv")
LOG = os.path.join(FOLDER, "Paper1_Segments_Log_v6_network.txt")
arcpy.env.overwriteOutput = True
def log(m):
    print(m)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + m + "\n")
GDBNAME = "Net_" + time.strftime("%Y%m%d_%H%M%S") + ".gdb"
arcpy.management.CreateFileGDB(FOLDER, GDBNAME); GDB = os.path.join(FOLDER, GDBNAME); log("Working geodatabase: " + GDB)
done = {}
if os.path.exists(OUTCSV):
    for r in csv.DictReader(open(OUTCSV)): done[(r["City"], r["Crime"], r["Spec"])] = r
def save(row):
    done[(row["City"], row["Crime"], row["Spec"])] = row
    with open(OUTCSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["City", "Crime", "Spec", "Segments", "Hot95", "Cold95", "Bins_identical_pct", "Note"], extrasaction="ignore")
        w.writeheader(); w.writerows(done.values())

def compare(out, oid2seg, py, cat):
    hot = cold = same = n = 0
    with arcpy.da.SearchCursor(out, ["SOURCE_ID", "Gi_Bin"]) as cur:
        for src, b in cur:
            n += 1; hot += b >= 2; cold += b <= -2; same += int(py[oid2seg[src]][f"{cat[:4]}_NET"]) == b
    return n, hot, cold, round(100 * same / n, 3)

def swm_with_arcgis_writer(fc, city, pairs):
    sp = os.path.join(os.path.dirname(os.path.dirname(arcpy.__file__)), "..", "ArcToolbox", "Scripts")
    for cand in [sp, os.path.join(os.path.dirname(sys.executable), "..", "..", "Resources", "ArcToolbox", "Scripts"),
                 r"C:\Program Files\ArcGIS\Pro\Resources\ArcToolbox\Scripts"]:
        if os.path.exists(os.path.join(cand, "WeightsUtilities.py")): sys.path.insert(0, os.path.abspath(cand)); break
    import WeightsUtilities as WU
    log("SWMWriter signature: " + str(inspect.signature(WU.SWMWriter.__init__)))
    nb = {}
    for a, b in pairs: nb.setdefault(a, []).append(b)
    ids = [s for (s,) in arcpy.da.SearchCursor(fc, ["SEGID"])]
    swm = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network_writer.swm")
    sr = arcpy.Describe(fc).spatialReference.name
    params = inspect.signature(WU.SWMWriter.__init__).parameters
    kw = {k: v for k, v in dict(swmFile=swm, masterField="SEGID", spatialRefName=sr, numObs=len(ids), rowStandard=False,
                                inputFC=fc, wType=8, distanceMethod="EUCLIDEAN", exponent=1.0, threshold=None,
                                kNeighs=None).items() if k in params}
    w = WU.SWMWriter(**kw)
    for s in ids:
        n_ = nb.get(s, []); w.writeEntry(s, n_, [1.0] * len(n_))
    w.close(); return swm

for city in CITIES:
    todo = [c for c in CRIMES if done.get((city, c, "NET"), {}).get("Bins_identical_pct", "-1") in ("", "-1")]
    if not todo: log(f"{city}: network contiguity already done"); continue
    fc = os.path.join(GDB, f"Seg_{city}")
    arcpy.conversion.ExportFeatures(os.path.join(FOLDER, f"Paper1_Segments_{city}_2024.shp"), fc)
    arcpy.management.AddField(fc, "SEGID", "LONG"); arcpy.management.CalculateField(fc, "SEGID", "int(!SEG_ID!)", "PYTHON3")
    with arcpy.da.SearchCursor(fc, ["OID@", "SEGID"]) as cur: oid2seg = {o: s for o, s in cur}
    py = {int(float(r["SEG_ID"])): r for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_PythonBins.csv")))}
    pairs = [(int(float(r["SEG_ID"])), int(float(r["NID"]))) for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_NetworkNeighbors.csv")))]
    route = None
    # Route A: .gwt
    try:
        gwt = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network.gwt")
        with open(gwt, "w") as f:
            f.write("SEGID\n")
            for a, b in pairs: f.write(f"{a} {b} 1\n")
        out = os.path.join(GDB, f"GiNET_{city}_test")
        arcpy.stats.HotSpots(fc, "ALL_C", out, "GET_SPATIAL_WEIGHTS_FROM_FILE", "EUCLIDEAN_DISTANCE", "NONE", Weights_Matrix_File=gwt)
        route = ("A .gwt file", dict(Conceptualization_of_Spatial_Relationships="GET_SPATIAL_WEIGHTS_FROM_FILE", Weights_Matrix_File=gwt), fc)
    except Exception:
        log(f"{city} route A (.gwt) failed:\n{(arcpy.GetMessages(2) or traceback.format_exc()).strip()}")
    # Route B: ArcGIS's own .swm writer
    if route is None:
        try:
            swm = swm_with_arcgis_writer(fc, city, pairs)
            out = os.path.join(GDB, f"GiNET_{city}_test")
            arcpy.stats.HotSpots(fc, "ALL_C", out, "GET_SPATIAL_WEIGHTS_FROM_FILE", "EUCLIDEAN_DISTANCE", "NONE", Weights_Matrix_File=swm)
            route = ("B .swm (ArcGIS writer)", dict(Conceptualization_of_Spatial_Relationships="GET_SPATIAL_WEIGHTS_FROM_FILE", Weights_Matrix_File=swm), fc)
        except Exception:
            log(f"{city} route B (.swm writer) failed:\n{(arcpy.GetMessages(2) or traceback.format_exc()).strip()}")
    # Route C: buffer contiguity
    if route is None:
        try:
            poly = os.path.join(GDB, f"SegBuf_{city}")
            arcpy.analysis.PairwiseBuffer(fc, poly, "0.5 Feet", "NONE")
            with arcpy.da.SearchCursor(poly, ["OID@", "SEGID"]) as cur: oid2seg_p = {o: s for o, s in cur}
            route = ("C buffer contiguity (0.5 ft)", dict(Conceptualization_of_Spatial_Relationships="CONTIGUITY_EDGES_CORNERS"), poly)
            oid2seg = oid2seg_p
        except Exception:
            log(f"{city} route C (buffer) failed:\n{(arcpy.GetMessages(2) or traceback.format_exc()).strip()}")
    if route is None:
        for c in todo: save(dict(City=city, Crime=c, Spec="NET", Segments=0, Hot95=-1, Cold95=-1, Bins_identical_pct=-1, Note="all routes failed"))
        continue
    log(f"{city}: network contiguity via route {route[0]}")
    for c in todo:
        out = os.path.join(GDB, f"GiNET_{city}_{c}")
        try:
            arcpy.stats.HotSpots(route[2], CRIMES[c], out, Distance_Method="EUCLIDEAN_DISTANCE", Standardization="NONE", **route[1])
            n, hot, cold, pct = compare(out, oid2seg, py, c)
            save(dict(City=city, Crime=c, Spec="NET", Segments=n, Hot95=hot, Cold95=cold, Bins_identical_pct=pct, Note=route[0]))
            log(f"{city:8s} {c:9s} NET   hot {hot:6d} cold {cold:6d}  bins identical {pct:7.3f}%   [{route[0]}]")
        except Exception:
            log(f"{city} {c} NET FAILED:\n{(arcpy.GetMessages(2) or traceback.format_exc()).strip()}")
for f in (OUTCSV, LOG):
    try: shutil.copyfile(f, os.path.join(BOX, os.path.basename(f)))
    except OSError: print("Could not copy", os.path.basename(f), "to Box; it is in", FOLDER)
log("Done. Send Claude: Paper1_Segments_ArcGIS_Compare_v5.csv, Paper1_Segments_Log_v6_network.txt, and the v5 OHSA/log files")
