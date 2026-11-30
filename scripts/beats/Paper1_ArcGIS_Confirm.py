# =====================================================================================================
# Paper 1 (Richardson & Curtin) - ArcGIS Pro confirmation of the 2024 Python results (police beats)
#
# HOW TO RUN (works in ANY ArcGIS Pro notebook or the Python window, no project needed):
#   Option A: open a new notebook (Insert > New Notebook), paste this whole file into ONE cell, run it.
#   Option B: in a notebook cell type
#       exec(open(r"C:\Users\hnric\Box\CrimeClustering\Paper1_2024_Reanalysis\Paper1_ArcGIS_Confirm.py").read())
#
# The script finds the beat layers by itself (searching under BOX_ROOT). If it cannot, set CHI_BEATS / HOU_BEATS.
# It needs only: Paper1_Beat_Counts_2024.csv, Paper1_Python_Beat_Results_ISA.csv, Paper1_OHSA_Python_2024.xlsx
# (all in Paper1_2024_Reanalysis). Everything it writes goes to Paper1_2024_Reanalysis\Paper1_ArcGIS.gdb and two CSVs.
#
# Steps: 1) beat layers + 2024 counts   2) Incremental Spatial Autocorrelation (all crime)
#        3) Moran's I, General G, Gi* (7 relationships x 4 crime types)   4) Optimized Hot Spot Analysis (Figure 9)
# Set RUN_STEP3 = False to run only the Optimized Hot Spot check (fast).
# =====================================================================================================
import arcpy, csv, os, re

BOX_ROOT = r"C:\Users\hnric\Box\CrimeClustering"
FOLDER   = os.path.join(BOX_ROOT, "Paper1_2024_Reanalysis")
CHI_BEATS = ""   # leave blank to auto-find a feature class named like ChicagoPoliceBeats / PoliceBeats with field beat_num
HOU_BEATS = ""   # leave blank to auto-find COH_POLICE_BEATS (field Beats)
RUN_STEP3 = True

COUNTS = os.path.join(FOLDER, "Paper1_Beat_Counts_2024.csv")
PY_RESULTS = """City,Crime,Spec,MoransI,Moran_z,GeneralG,G_z,Hot95,Cold95
Chicago,All,IVD,0.27246546005515404,15.506869127464727,0.00375960678924239,7.907338709930546,8,6
Chicago,All,IVD2,0.3262356286552122,13.295616070878372,0.0037802514788453662,7.163555345020873,8,6
Chicago,All,FDB,0.22111609183127795,14.694422494675814,0.003726931772274659,5.698531273669034,58,34
Chicago,All,ZOID,0.22083324696440884,14.699501850672819,0.0037270219967923458,5.706514316153414,58,34
Chicago,All,KNN,0.4007574421954055,10.187560838092468,0.003807726738110985,5.441283563849284,29,20
Chicago,All,CE,0.3857289567697622,10.157061161317083,0.0038930040951431558,8.311364874662571,32,18
Chicago,All,CEC,0.36451269536369835,10.189363274661005,0.003878360864651131,7.9783616043233785,36,19
Chicago,Violent,IVD,0.47099021458728774,26.505729294884155,0.0041156672054301685,19.236019705904145,11,0
Chicago,Violent,IVD2,0.5199016389281379,20.981722651975165,0.004156348332294374,16.058204112359,11,0
Chicago,Violent,FDB,0.4275135925945346,28.029471690702565,0.004072439150123367,17.232853206789937,102,85
Chicago,Violent,ZOID,0.4272070115756101,28.05453069370779,0.004072403512402588,17.243320766071488,102,85
Chicago,Violent,KNN,0.5735430984981916,14.45786254337068,0.004190110327969728,10.949060737225922,43,38
Chicago,Violent,CE,0.570308520832848,14.887059525432187,0.004215381607110826,11.921945959269081,46,43
Chicago,Violent,CEC,0.5588005377286267,15.478398736459383,0.0041994993540300715,11.904038608710417,47,45
Chicago,Property,IVD,0.37304101396924727,21.198183657281426,0.003990439483695788,13.405145186375112,15,0
Chicago,Property,IVD2,0.4316985781770036,17.58165405429674,0.004040354476405162,11.704891347899316,15,0
Chicago,Property,FDB,0.31068353911773927,20.591842099837987,0.0039218630228874465,10.769883964665363,58,91
Chicago,Property,ZOID,0.31023568526735007,20.595528859256195,0.003921657172209971,10.770142553252786,58,91
Chicago,Property,KNN,0.5001766441715548,12.7176523073669,0.004089292593689298,8.375748020243151,30,29
Chicago,Property,CE,0.4826838999188236,12.711745054502277,0.004209176084418242,10.972784781640907,31,29
Chicago,Property,CEC,0.4758550862675478,13.297708324013692,0.0042015465442762695,11.129595705271617,34,29
Chicago,Narcotics,IVD,0.19137234796870267,12.826386242227612,0.0072937521817746445,13.1671196688949,8,0
Chicago,Narcotics,IVD2,0.26399716221607833,12.63358025519183,0.008556753092067788,12.818531839229857,8,0
Chicago,Narcotics,FDB,0.13794189950946142,10.838385244218514,0.006314000174039091,10.937621949932932,61,22
Chicago,Narcotics,ZOID,0.13768730439477075,10.83625981558291,0.006310856324369439,10.94055866101527,61,22
Chicago,Narcotics,KNN,0.4165327016916106,12.39722972534698,0.011187476281029366,12.32131714379071,21,0
Chicago,Narcotics,CE,0.3966396498158931,12.229450514793765,0.010796923383321496,12.109075368844511,22,0
Chicago,Narcotics,CEC,0.341802703886928,11.197481133686225,0.009805596133962247,11.028739376751851,24,0
Houston,All,IVD,0.2561420576648678,11.524610029613905,0.009601616938545946,6.7619349367695305,6,0
Houston,All,IVD2,0.2947676690536224,7.994969312088173,0.009568644863324944,4.9409758562236705,6,0
Houston,All,FDB,0.178127196186647,12.140280814413494,0.00962905014990617,8.319781752322921,68,20
Houston,All,ZOID,0.17807026120420444,12.141682933340935,0.009628646098388335,8.318285820324961,68,20
Houston,All,KNN,0.28080287014687055,4.851448892627983,0.009574251328695643,3.5364262125778048,11,20
Houston,All,CE,0.25978992311468435,4.2533428305802135,0.009940914196259582,4.040355007056627,12,10
Houston,All,CEC,0.2575085403367999,4.2641245058095745,0.009936315185849521,4.042399500746981,12,10
Houston,Violent,IVD,0.19330429857891337,8.842210860864247,0.009583483553676173,5.268817512975376,5,0
Houston,Violent,IVD2,0.24627114274449924,6.757798828804446,0.009708952298485176,4.333273911824887,5,0
Houston,Violent,FDB,0.10726294945296469,7.5772232689913555,0.009501167589832143,5.9264239564975725,55,9
Houston,Violent,ZOID,0.10723969486738671,7.578887811879907,0.009500912874957041,5.92608241543623,55,9
Houston,Violent,KNN,0.3061324890281052,5.30851039810974,0.010236593208272176,4.401740895016136,12,19
Houston,Violent,CE,0.3157381553781582,5.171607299561683,0.01063867001858215,4.639661491432943,16,8
Houston,Violent,CEC,0.31548455321033025,5.225080759254738,0.010624481717785596,4.63074083297943,16,8
Houston,Property,IVD,0.23833316784882908,10.806078816637983,0.009849142436713523,7.11776271065357,4,0
Houston,Property,IVD2,0.28823443763581713,7.864345903978763,0.009867824986732457,5.342912809406116,4,0
Houston,Property,FDB,0.16510611965523872,11.352773064642808,0.009815884317204742,8.423657845563715,65,23
Houston,Property,ZOID,0.16502003230135648,11.351917258352588,0.009815295526316874,8.421468769682013,65,23
Houston,Property,KNN,0.27528571894499687,4.784285138593435,0.009721745030245655,3.338571131257293,12,15
Houston,Property,CE,0.2670041539534334,4.390885038121237,0.010142234284783693,3.8673625283446253,16,8
Houston,Property,CEC,0.26621807511171897,4.42709300998231,0.010152109332146303,3.9071858589363204,17,8
Houston,Narcotics,IVD,0.16312895091061103,7.521479314914856,0.009855998653320213,5.687548160581696,6,0
Houston,Narcotics,IVD2,0.21011269189631243,5.799738798586669,0.010066119527261445,4.750704294433462,6,0
Houston,Narcotics,FDB,0.09860094615551332,7.011518300662315,0.009720627209938538,6.318135556597946,49,9
Houston,Narcotics,ZOID,0.09857857797852504,7.013002724842682,0.009720323362219407,6.31789863356945,49,9
Houston,Narcotics,KNN,0.24731858388652594,4.316989688775752,0.01061116677293014,4.45583943377826,14,18
Houston,Narcotics,CE,0.2758451443806258,4.536080801857869,0.011103442582492674,4.754684746174078,17,8
Houston,Narcotics,CEC,0.2690923860729472,4.477663843011142,0.011037362873482054,4.659964492564867,18,8"""   # Python results (Paper1_Python_Beat_Results_ISA.csv), built in so no file read is needed
GDB    = os.path.join(FOLDER, "Paper1_ArcGIS.gdb")
arcpy.env.overwriteOutput = True
import io, time, shutil, tempfile
def read_text(path):
    # Box Drive can refuse to read a file that is still being downloaded (OSError 22): retry, then read a local copy.
    for attempt in range(5):
        try:
            with open(path, encoding="utf-8-sig") as f: return f.read()
        except OSError:
            time.sleep(2)
    tmp = os.path.join(tempfile.gettempdir(), os.path.basename(path)); shutil.copyfile(path, tmp)
    with open(tmp, encoding="utf-8-sig") as f: return f.read()
if not os.path.exists(COUNTS): raise FileNotFoundError(f"Missing input: {COUNTS}")
if not arcpy.Exists(GDB): arcpy.management.CreateFileGDB(FOLDER, "Paper1_ArcGIS.gdb")

# ---------- find the beat layers ----------
def find_layer(pattern, field):
    hits = []
    for dirpath, dirnames, fnames in arcpy.da.Walk(BOX_ROOT, datatype="FeatureClass", type="Polygon"):
        if "Paper1_ArcGIS.gdb" in dirpath: continue
        for fn in fnames:
            if re.search(pattern, fn, re.I):
                p = os.path.join(dirpath, fn)
                if field in [f.name for f in arcpy.ListFields(p)]: hits.append(p)
    if not hits: raise RuntimeError(f"No layer matching {pattern} with field {field} under {BOX_ROOT}; set the path at the top.")
    hits.sort(key=len); print("  using", hits[0], f"({len(hits)} candidates)"); return hits[0]
print("Locating beat layers ...")
CHI_BEATS = CHI_BEATS or find_layer(r"chicago.*beat|^police_?beats", "beat_num")
HOU_BEATS = HOU_BEATS or find_layer(r"COH_POLICE_BEATS", "Beats")

THR = {"Chicago": 17163.01, "Houston": 63670.63}          # ISA first peak used in the paper (feet)
SR  = {"Chicago": 3435, "Houston": 2278}                   # NAD83 StatePlane Illinois East / Texas South Central, US feet
SPEC = {"IVD": "INVERSE_DISTANCE", "IVD2": "INVERSE_DISTANCE_SQUARED", "FDB": "FIXED_DISTANCE_BAND", "ZOID": "ZONE_OF_INDIFFERENCE",
        "KNN": "K_NEAREST_NEIGHBORS", "CE": "CONTIGUITY_EDGES_ONLY", "CEC": "CONTIGUITY_EDGES_CORNERS"}
CATS = ["ALL", "VIOLENT", "PROPERTY", "NARCOTICS"]
counts = {}
for r in csv.DictReader(io.StringIO(read_text(COUNTS))):
    counts[(r["City"], r["BEAT_ID"])] = {k: int(r["N_" + k]) for k in CATS}

# ---------- 1) beat layers with counts (projected to US feet if needed) ----------
layers = {}
for city, src, fld in (("Chicago", CHI_BEATS, "beat_num"), ("Houston", HOU_BEATS, "Beats")):
    tmp = os.path.join(GDB, city + "_Beats_src"); out = os.path.join(GDB, city + "_Beats_2024")
    arcpy.conversion.ExportFeatures(src, tmp, f"{arcpy.AddFieldDelimiters(src, fld)} IS NOT NULL")
    sr = arcpy.Describe(tmp).spatialReference
    if sr.type != "Projected" or "foot" not in sr.linearUnitName.lower():
        arcpy.management.Project(tmp, out, arcpy.SpatialReference(SR[city])); print(f"  {city}: projected from {sr.name}")
    else: arcpy.management.CopyFeatures(tmp, out)
    arcpy.management.Delete(tmp)
    arcpy.management.AddField(out, "BEAT_ID", "TEXT", field_length=10)
    for k in CATS: arcpy.management.AddField(out, "N_" + k, "LONG")
    missing = 0
    with arcpy.da.UpdateCursor(out, [fld, "BEAT_ID"] + ["N_" + k for k in CATS]) as cur:
        for row in cur:
            bid = str(int(float(row[0]))) if city == "Chicago" else str(row[0]).strip()
            v = counts.get((city, bid))
            if v is None: missing += 1; cur.deleteRow(); continue
            cur.updateRow([row[0], bid] + [v[k] for k in CATS])
    n = int(arcpy.management.GetCount(out)[0])
    print(f"{city}: {n} beats with counts (expected 277 / 118); {missing} features without counts removed")
    layers[city] = out

# ---------- 2) Incremental Spatial Autocorrelation (all crime, 10 bands, default start/increment) ----------
for city, fc in layers.items():
    r = arcpy.stats.IncrementalSpatialAutocorrelation(fc, "N_ALL", 10, None, None, "EUCLIDEAN", "ROW_STANDARDIZATION", os.path.join(GDB, city + "_ISA"))
    print(f"\n{city} ISA first/max peak: {r.getOutput(2)} / {r.getOutput(3)} ft | paper uses {THR[city]:,.2f} ft")
    print(r.getMessages())
    tab = os.path.join(GDB, city + "_ISA"); flds = [f.name for f in arcpy.ListFields(tab) if f.type not in ("OID", "Geometry")]
    print("  " + " | ".join(flds))
    for row in arcpy.da.SearchCursor(tab, flds): print("  " + " | ".join(f"{v:,.4f}" if isinstance(v, float) else str(v) for v in row))
    with open(os.path.join(FOLDER, f"Paper1_ArcGIS_ISA_{city}.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(flds); w.writerows(arcpy.da.SearchCursor(tab, flds))

# ---------- 3) Moran's I, General G, Gi* for 7 relationships x 4 crime types ----------
if RUN_STEP3:
    py = {}
    for r in csv.DictReader(io.StringIO(PY_RESULTS)): py[(r["City"], r["Crime"].upper(), r["Spec"])] = r
    rows = []
    for city, fc in layers.items():
        for k in CATS:
            for s, concept in SPEC.items():
                d = None if s in ("KNN", "CE", "CEC") else THR[city]
                m = arcpy.stats.SpatialAutocorrelation(fc, "N_" + k, "NO_REPORT", concept, "EUCLIDEAN_DISTANCE", "ROW", d, None, 4)
                g = arcpy.stats.HighLowClustering(fc, "N_" + k, "NO_REPORT", concept, "EUCLIDEAN_DISTANCE", "ROW", d, None, 4)
                hs = os.path.join(GDB, f"Gi_{city}_{k}_{s}")
                arcpy.stats.HotSpots(fc, "N_" + k, hs, concept, "EUCLIDEAN_DISTANCE", "NONE", d, None, None, "NO_FDR", 4)
                bins = [b for (b,) in arcpy.da.SearchCursor(hs, ["Gi_Bin"])]
                p = py[(city, k, s)]
                row = dict(City=city, Crime=k, Spec=s,
                           I_arcgis=round(float(m.getOutput(0)), 4), I_python=round(float(p["MoransI"]), 4),
                           G_z_arcgis=round(float(g.getOutput(1)), 3), G_z_python=round(float(p["G_z"]), 3),
                           Hot95_arcgis=sum(b >= 2 for b in bins), Hot95_python=int(p["Hot95"]),
                           Cold95_arcgis=sum(b <= -2 for b in bins), Cold95_python=int(p["Cold95"]))
                row["MATCH"] = abs(row["I_arcgis"] - row["I_python"]) < 0.001 and row["Hot95_arcgis"] == row["Hot95_python"] and row["Cold95_arcgis"] == row["Cold95_python"]
                rows.append(row); print(row)
    out_csv = os.path.join(FOLDER, "Paper1_ArcGIS_vs_Python.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"Step 3: {sum(r['MATCH'] for r in rows)} of {len(rows)} specifications match -> {out_csv}")

# ---------- 4) Optimized Hot Spot Analysis, all crime (Figure 9) ----------
PY_OHSA = {"Chicago": (17839.50, 52, 21), "Houston": (64956.95, 65, 20)}   # Python reproduction: scale (ft), hot 95%+, cold 95%+
ohsa_rows = []
for city, fc in layers.items():
    out = os.path.join(GDB, f"OHSA_{city}_All_2024")
    arcpy.stats.OptimizedHotSpotAnalysis(fc, out, "N_ALL")
    msgs = arcpy.GetMessages()
    m = re.search(r"([\d,]+\.?\d*)\s*(?:US\s*)?(?:Feet|Foot|ft)", msgs, re.I)
    bins = [b for (b,) in arcpy.da.SearchCursor(out, ["Gi_Bin"])]
    r = dict(City=city, Scale_text=(m.group(0) if m else "see messages"), Hot95_arcgis=sum(b >= 2 for b in bins), Cold95_arcgis=sum(b <= -2 for b in bins),
             Scale_python_ft=PY_OHSA[city][0], Hot95_python=PY_OHSA[city][1], Cold95_python=PY_OHSA[city][2])
    ohsa_rows.append(r); print("\n" + city.upper() + " OPTIMIZED HOT SPOT MESSAGES\n" + msgs); print(r)
with open(os.path.join(FOLDER, "Paper1_OHSA_ArcGIS_vs_Python.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(ohsa_rows[0])); w.writeheader(); w.writerows(ohsa_rows)
print("\nDone. Send Claude: Paper1_ArcGIS_vs_Python.csv, Paper1_OHSA_ArcGIS_vs_Python.csv, and the two OHSA message blocks above.")
