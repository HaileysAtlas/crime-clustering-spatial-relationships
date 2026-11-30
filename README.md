# Same Crimes, Different Hotspots

Code, derived data, and results for:

> Richardson, H. N., & Curtin, K. M. *Same Crimes, Different Hotspots: The Influence of Spatial Representation on Crime Clustering Analyses.* Manuscript in preparation for submission.

This repository supports Paper 1 (Local scale) of the dissertation *Geographic Approaches to Intelligence-Based Law Enforcement Resource Allocation Across Spatial Scales* (Richardson, The University of Alabama, 2027).

## What the study does

The Getis-Ord Gi\* hot-spot statistic depends on how neighbors are defined. Using 2024 recorded crime in Chicago and Houston, the analysis compares the seven spatial relationships available in ArcGIS Pro (inverse distance, inverse distance squared, fixed distance band, zone of indifference, k nearest neighbors, contiguity edges only, and contiguity edges and corners) for police beats, police districts or divisions, and 118,833 street segments. It reports how many units are hot under each relationship, how much the hot-spot sets agree, global Moran's I and General G, Incremental Spatial Autocorrelation distances, Optimized Hot Spot Analysis results, and whether any specification anticipates later crime better than a simple ranking of beats by their counts.

## Repository layout

| Folder | Contents |
|---|---|
| `scripts/beats/` | Beat- and district-level pipeline: input build (`build_p1.py`), spatial weights and Gi\* (`gistat.py`), Moran's I and General G (`spstats.py`), main runs (`run_p1.py`, `run_p1_isa.py`), ISA and OHSA (`isa_p1.py`, `ohsa_p1.py`), reviewer analyses (`review_p1.py`), figures, and the ArcGIS Pro confirmation script (`Paper1_ArcGIS_Confirm.py`) |
| `scripts/street_segments/` | Street-segment build for each city, network neighbors, Gi\* on segments, summaries, figures, and ArcGIS Pro confirmation scripts |
| `data/derived/` | `p1_inputs.pkl`: beat and district geometries with 2024 counts by crime category for both cities (input to `run_p1.py`) |
| `data/street_segments/` | Street-segment shapefiles with 2024 counts (EPSG:3435 Chicago, EPSG:2278 Houston) and network-neighbor tables |
| `results/beats/` | Beat and district results, ISA thresholds, OHSA results, Python-versus-ArcGIS comparisons, 4-NN sensitivity, reviewer analyses |
| `results/street_segments/` | Street-segment results, settings, Python summaries, ArcGIS comparison, and run logs |
| `figures/` | Manuscript figures (400 dpi) |

## Data sources

Raw incident files are not included because of their size. They are public and can be downloaded from:

- **Chicago crimes, 2024**: City of Chicago Data Portal, *Crimes – 2001 to Present* (dataset `ijzp-q8t2`), https://data.cityofchicago.org/Public-Safety/Crimes-2001-to-Present/ijzp-q8t2, filtered to calendar year 2024.
- **Chicago police beats and districts**: City of Chicago Data Portal, *Boundaries – Police Beats (current)* and *Boundaries – Police Districts (current)*.
- **Chicago street centerlines**: City of Chicago Data Portal, *Street Center Lines* (transportation export dated 2024-09-30).
- **Houston crimes, 2024**: Houston Police Department, NIBRS public crime data for 2024 (`NIBRSPublicView2024.xlsx`), from the HPD crime statistics page (https://www.houstontx.gov/police/cs/).
- **Houston police beats**: City of Houston, `COH_POLICE_BEATS`.
- **Houston roads**: U.S. Census Bureau, TIGER/Line 2022 roads, Harris County, TX (`tl_rd22_48201_roads`).

To rerun from raw data, place the files under `data/raw/` with the names used in the scripts (for example `data/raw/ijzp-q8t2__1_.csv` and `data/raw/Houston_2024_Crime/NIBRSPublicView2024.xlsx`). `build_p1.py` also expects the ArcGIS Pro fixed-distance-band layers exported from the project geodatabase; the derived `p1_inputs.pkl` is provided so that `run_p1.py` can be run without them.

## Reproducing the results

```bash
pip install -r requirements.txt
cd scripts/beats
python run_p1.py        # beat/district Gi*, Moran's I, General G, overlap, concentration
python run_p1_isa.py    # same analysis with ISA-derived distance thresholds
python ohsa_p1.py       # Optimized Hot Spot Analysis (Python implementation)
python figs_p1.py       # manuscript figures
```

Scripts read and write files in their working folder, so copy `data/derived/p1_inputs.pkl` next to them (or adjust the path at the top of each script). The ArcGIS Pro scripts (`Paper1_ArcGIS_Confirm.py`, `Paper1_ArcGIS_Confirm_Segments.py`, and the `Paper1_ArcGIS_Network*` scripts) were run in ArcGIS Pro 3.5 to confirm that the Python Gi\* bins match the ArcGIS Pro tools; their comparison outputs are in `results/`.

## Software

Python 3 with NumPy, pandas, SciPy, GeoPandas, Shapely, and Matplotlib; ArcGIS Pro 3.5 (Spatial Statistics toolbox) for confirmation.

## License

Code is released under the MIT License (see `LICENSE`). Derived data, results, and figures are released under the Creative Commons Attribution 4.0 International License (CC BY 4.0). The underlying crime records remain subject to the terms of the City of Chicago and City of Houston data portals.

## Contact

Hailey N. Richardson, Laboratory for Location Science, Department of Geography and the Environment, The University of Alabama.
