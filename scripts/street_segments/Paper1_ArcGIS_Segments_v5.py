# =====================================================================================================
# Paper 1 (Richardson & Curtin) - ArcGIS Pro check of the STREET-SEGMENT Gi* results, version 5 (Nov 18, 2026)
#
# HOW TO RUN: new ArcGIS Pro project (any template) > Insert > New Notebook > paste this whole file into ONE cell > Run.
# Nothing in the project is used; all work happens in Documents\Paper1_Segments_Work.
#
# Fixes for the errors seen on Nov 17:
#   * Box Drive read errors     -> inputs are copied from Box to a local folder (with retries) before anything runs
#   * schema lock (ERROR 000464)-> every run writes to a new, time-stamped geodatabase
#   * ID field type (003911)    -> an integer SEGID field is added before any weights are built
#   * network contiguity failed -> weights table is built inside the geodatabase with integer fields, then converted
#                                  to .swm; if that fails, an ASCII weights file is tried; full ArcGIS messages are logged
#   * Optimized Hot Spot (003917: lines not allowed) -> run on segment centroids (points) with the same counts
#   * zone of indifference took ~40 min per run -> off by default (RUN_ZOID)
#   * a crash no longer loses finished work -> each result is saved as it finishes, and finished runs are skipped
#     when the cell is run again (resume)
#
# Send back: Paper1_Segments_ArcGIS_Compare_v5.csv, Paper1_Segments_OHSA_v5.txt, Paper1_Segments_Log_v5.txt
# (copied to the Box StreetSegment_Example folder at the end, and always in Documents\Paper1_Segments_Work)
# =====================================================================================================
import arcpy, csv, os, time, shutil, traceback

# ----------------------------- settings -----------------------------
BOX = r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\StreetSegment_Example"
FOLDER = os.path.join(os.path.expanduser("~"), "Documents", "Paper1_Segments_Work")
CITIES = ["Houston", "Chicago"]   # Chicago finished on Nov 17 except network contiguity; finished runs are skipped
CRIMES = ["All", "Violent", "Property", "Narcotics"]
RUN_ZOID = False                  # True adds the zone of indifference (~40 min per run in Chicago, longer in Houston)
RUN_NET, RUN_OHSA = True, True
# ---------------------------------------------------------------------

arcpy.env.overwriteOutput = True
os.makedirs(FOLDER, exist_ok=True)
OUTCSV = os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare_v5.csv")
OHSATXT = os.path.join(FOLDER, "Paper1_Segments_OHSA_v5.txt")
LOG = os.path.join(FOLDER, "Paper1_Segments_Log_v5.txt")
def log(msg):
    print(msg)
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + msg + "\n")

def copy_retry(src, dst, tries=6):
    for k in range(tries):
        try: shutil.copyfile(src, dst); return True
        except OSError: time.sleep(3)
    return False

# 1) copy inputs from Box to the local folder (skip files already copied with the same size)
needed = []
for city in ["Chicago", "Houston"]:
    needed += [f"Paper1_Segments_{city}_2024.{e}" for e in ("shp", "shx", "dbf", "prj", "cpg")]
    needed += [f"Paper1_Segments_{city}_NetworkNeighbors.csv", f"Paper1_Segments_{city}_PythonBins.csv"]
needed += ["Paper1_Segments_Settings.csv"]
for f in needed:
    src, dst = os.path.join(BOX, f), os.path.join(FOLDER, f)
    if os.path.exists(dst) and os.path.exists(src) and os.path.getsize(dst) == os.path.getsize(src): continue
    if not copy_retry(src, dst):
        if os.path.exists(dst): log(f"Box copy failed for {f}; using the copy already in {FOLDER}")
        else: raise OSError(f"Cannot copy {f} from Box. In File Explorer, right-click the StreetSegment_Example folder > Make available offline, then run again.")
log(f"Inputs ready in {FOLDER}")

# 2) new geodatabase for this run
GDBNAME = "Seg_" + time.strftime("%Y%m%d_%H%M%S") + ".gdb"
arcpy.management.CreateFileGDB(FOLDER, GDBNAME); GDB = os.path.join(FOLDER, GDBNAME)
log(f"Working geodatabase: {GDB}")

SETTINGS = {r["City"]: r for r in csv.DictReader(open(os.path.join(FOLDER, "Paper1_Segments_Settings.csv")))}
FIELDS = {"All": "ALL_C", "Violent": "VIOL_C", "Property": "PROP_C", "Narcotics": "NARC_C"}
SPEC = {"IVD": "INVERSE_DISTANCE", "IVD2": "INVERSE_DISTANCE_SQUARED", "FDB": "FIXED_DISTANCE_BAND",
        "ZOID": "ZONE_OF_INDIFFERENCE", "KNN": "K_NEAREST_NEIGHBORS", "NET": "GET_SPATIAL_WEIGHTS_FROM_FILE"}

# resume: runs already finished (with a result) are skipped
done = {}
OLD = os.path.join(FOLDER, "Paper1_Segments_ArcGIS_Compare.csv")   # Nov 17 Chicago results, reused if present
if os.path.exists(OLD):
    for r in csv.DictReader(open(OLD)):
        if r["Bins_identical_pct"] not in ("", "-1"): r["Note"] = "Nov 17 run"; done[(r["City"], r["Crime"], r["Spec"])] = r
if os.path.exists(OUTCSV):
    for r in csv.DictReader(open(OUTCSV)): done[(r["City"], r["Crime"], r["Spec"])] = r
def save(row):
    done[(row["City"], row["Crime"], row["Spec"])] = row
    with open(OUTCSV, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["City", "Crime", "Spec", "Segments", "Hot95", "Cold95", "Bins_identical_pct", "Note"])
        w.writeheader(); w.writerows(done.values())

def network_weights(fc, city):
    """Build network-contiguity weights; returns a weights-file path or None. Logs the full ArcGIS messages."""
    nbr_csv = os.path.join(FOLDER, f"Paper1_Segments_{city}_NetworkNeighbors.csv")
    pairs = [(int(float(r["SEG_ID"])), int(float(r["NID"]))) for r in csv.DictReader(open(nbr_csv))]
    # (a) table with integer fields inside the geodatabase -> Generate Spatial Weights Matrix (CONVERT_TABLE)
    try:
        tbl = arcpy.management.CreateTable(GDB, f"NetNbr_{city}")[0]
        arcpy.management.AddField(tbl, "SEGID", "LONG"); arcpy.management.AddField(tbl, "NID", "LONG"); arcpy.management.AddField(tbl, "WEIGHT", "DOUBLE")
        with arcpy.da.InsertCursor(tbl, ["SEGID", "NID", "WEIGHT"]) as cur:
            for a, b in pairs: cur.insertRow((a, b, 1.0))
        swm = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network_{GDBNAME[4:-4]}.swm")
        arcpy.stats.GenerateSpatialWeightsMatrix(fc, "SEGID", swm, "CONVERT_TABLE", Input_Table=tbl)
        log(f"{city}: network weights built as .swm ({len(pairs):,} neighbor pairs)"); return swm
    except Exception:
        log(f"{city}: .swm conversion failed:\n{arcpy.GetMessages(2) or traceback.format_exc()}")
    # (b) ASCII weights file
    try:
        txt = os.path.join(FOLDER, f"Paper1_Segments_{city}_Network.txt")
        with open(txt, "w") as f:
            f.write("SEGID\n")
            for a, b in pairs: f.write(f"{a} {b} 1\n")
        log(f"{city}: trying ASCII weights file"); return txt
    except Exception:
        log(f"{city}: ASCII weights file failed:\n{traceback.format_exc()}"); return None

t0 = time.time()
for city in CITIES:
    thr = float(SETTINGS[city]["Threshold_ft"])
    fc = os.path.join(GDB, f"Seg_{city}")
    arcpy.conversion.ExportFeatures(os.path.join(FOLDER, f"Paper1_Segments_{city}_2024.shp"), fc)
    arcpy.management.AddField(fc, "SEGID", "LONG")
    arcpy.management.CalculateField(fc, "SEGID", "int(!SEG_ID!)", "PYTHON3")
    with arcpy.da.SearchCursor(fc, ["OID@", "SEGID"]) as cur: oid2seg = {o: s for o, s in cur}
    py = {int(float(r["SEG_ID"])): r for r in csv.DictReader(open(os.path.join(FOLDER, f"Paper1_Segments_{city}_PythonBins.csv")))}
    log(f"{city}: {len(oid2seg):,} segments, distance threshold {thr:,.2f} ft")
    wfile = None
    for cat in CRIMES:
        for sp, concept in SPEC.items():
            if (city, cat, sp) in done and done[(city, cat, sp)]["Bins_identical_pct"] not in ("", "-1"): continue
            if sp == "ZOID" and not RUN_ZOID: continue
            if sp == "NET":
                if not RUN_NET: continue
                if wfile is None: wfile = network_weights(fc, city) or "none"
                if wfile == "none": save(dict(City=city, Crime=cat, Spec=sp, Segments=0, Hot95=-1, Cold95=-1, Bins_identical_pct=-1, Note="no weights file")); continue
            out = os.path.join(GDB, f"Gi_{city}_{cat}_{sp}")
            kw = dict(Distance_Method="EUCLIDEAN_DISTANCE", Standardization="NONE")
            if sp in ("IVD", "IVD2", "FDB", "ZOID"): kw["Distance_Band_or_Threshold_Distance"] = thr
            if sp == "KNN": kw["number_of_neighbors"] = 4
            if sp == "NET": kw["Weights_Matrix_File"] = wfile
            try:
                arcpy.stats.HotSpots(fc, FIELDS[cat], out, concept, **kw)
            except Exception:
                msg = (arcpy.GetMessages(2) or traceback.format_exc()).strip()
                log(f"{city} {cat} {sp} FAILED:\n{msg}")
                save(dict(City=city, Crime=cat, Spec=sp, Segments=0, Hot95=-1, Cold95=-1, Bins_identical_pct=-1, Note=msg.splitlines()[0][:150])); continue
            hot = cold = same = n = 0
            with arcpy.da.SearchCursor(out, ["SOURCE_ID", "Gi_Bin"]) as cur:
                for src, b in cur:
                    seg = oid2seg[src]; n += 1; hot += b >= 2; cold += b <= -2
                    same += int(py[seg][f"{cat[:4]}_{sp}"]) == b
            pct = round(100 * same / n, 3)
            save(dict(City=city, Crime=cat, Spec=sp, Segments=n, Hot95=hot, Cold95=cold, Bins_identical_pct=pct, Note=os.path.basename(wfile) if sp == "NET" else ""))
            log(f"{city:8s} {cat:9s} {sp:5s} hot {hot:6d} cold {cold:6d}  bins identical {pct:7.3f}%   ({(time.time()-t0)/60:.1f} min)")
    if RUN_OHSA:
        try:
            pts = os.path.join(GDB, f"SegPts_{city}")
            arcpy.management.FeatureToPoint(fc, pts, "CENTROID")      # the tool accepts points or polygons, not lines
            out = os.path.join(GDB, f"OHSA_{city}_All")
            res = arcpy.stats.OptimizedHotSpotAnalysis(pts, out, "ALL_C")
            with arcpy.da.SearchCursor(out, ["Gi_Bin"]) as cur: bins = [b for (b,) in cur]
            hot, cold = sum(b >= 2 for b in bins), sum(b <= -2 for b in bins)
            with open(OHSATXT, "a", encoding="utf-8") as f:
                f.write(f"===== {city} (segment centroids): 95% hot {hot}, 95% cold {cold}\n{res.getMessages()}\n\n")
            log(f"{city} Optimized Hot Spot Analysis on centroids: 95% hot {hot}, cold {cold} (scale in {os.path.basename(OHSATXT)})")
        except Exception:
            log(f"{city} Optimized Hot Spot Analysis FAILED:\n{(arcpy.GetMessages(2) or traceback.format_exc()).strip()}")

for f in (OUTCSV, OHSATXT, LOG):
    if os.path.exists(f) and not copy_retry(f, os.path.join(BOX, os.path.basename(f)), 3):
        print("Could not copy", os.path.basename(f), "to Box; it is in", FOLDER)
log(f"Done in {(time.time()-t0)/60:.1f} min. Send Claude: {os.path.basename(OUTCSV)}, {os.path.basename(OHSATXT)}, {os.path.basename(LOG)}")
