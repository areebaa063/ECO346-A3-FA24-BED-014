"""
ECO346 Data Visualization Techniques for Economists - Assignment 3 (Section B)
Registration number: FA24-BED(S)-014  ->  focus country chosen below

Everything is read straight from the course repository (no local copies).
Run:  python code/analysis.py        (writes SVGs to ../figures and prints all numbers)
Needs: pandas, numpy, geopandas, pyogrio, shapely, pyproj, matplotlib
"""
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_hex
from matplotlib.patches import Patch

BASE = "https://raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/"
URL_MAP = BASE + "geo/world_ne110.gpkg"
URL_REMIT = BASE + "external/wb_remittances_raw/API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
URL_META = BASE + "external/wb_remittances_raw/Metadata_Country_API_BX.TRF.PWKR.DT.GD.ZS_DS2_en_csv_v2_11345.csv"
URL_COUNTRIES = BASE + "countries.csv"
URL_WDI = BASE + "wdi_multi.csv"

FIG = Path(__file__).resolve().parents[1] / "figures"
FIG.mkdir(exist_ok=True)
plt.rcParams["svg.fonttype"] = "path"      # text is stored as shapes, so the SVG looks the same everywhere
plt.rcParams["font.family"] = "DejaVu Sans"

SOURCE = "World Bank, World Development Indicators, BX.TRF.PWKR.DT.GD.ZS (updated 2026-12-16)"
EE, MERC = "EPSG:8857", "EPSG:3857"
GRAY = "#bdbdbd"


def hr(title):
    print("\n" + "=" * 78 + f"\n{title}\n" + "=" * 78)


# --------------------------------------------------------------------------- focus country
N = 14                                   # last three digits of registration number 014
k = ((N - 1) % 217) + 1
countries = pd.read_csv(URL_COUNTRIES)
focus = countries.iloc[k - 1]
FOCUS = focus["iso3"]
hr("FOCUS COUNTRY")
print(f"N = {N}, k = ((N-1) mod 217)+1 = {k}  ->  row {k} of countries.csv: {FOCUS} ({focus['country']})")

# --------------------------------------------------------------------------- Q1.1 read + reshape
hr("Q1.1  Read, reshape, remove aggregates")
raw = pd.read_csv(URL_REMIT, skiprows=4)             # 4 lines of notes sit above the header
raw = raw.loc[:, ~raw.columns.str.startswith("Unnamed")]   # trailing empty column (line ends with a comma)
year_cols = [c for c in raw.columns if c.isdigit()]
long = raw.melt(id_vars=["Country Name", "Country Code"], value_vars=year_cols,
                var_name="year", value_name="remit")
long["year"] = long["year"].astype(int)
print(f"raw file: {raw.shape[0]} rows (codes) x {len(year_cols)} year columns -> long: {len(long):,} country-year rows")

meta = pd.read_csv(URL_META)
meta = meta.loc[:, ~meta.columns.str.startswith("Unnamed")]
codes_raw, codes_meta = set(raw["Country Code"]), set(meta["Country Code"])
print(f"codes in remittance file: {len(codes_raw)}; in metadata: {len(codes_meta)}")
print(f"in remittance file but NOT in metadata (join failure): {sorted(codes_raw - codes_meta)}")
print(f"in metadata but not in remittance file: {sorted(codes_meta - codes_raw)}")

long = long.merge(meta[["Country Code", "Region", "IncomeGroup"]], on="Country Code", how="left", indicator=True)
matched = long.loc[long["_merge"] == "both", "Country Code"].nunique()
print(f"join check: {matched} of {len(codes_raw)} codes matched the metadata")
econ = long[long["Region"].notna()].drop(columns="_merge")      # aggregates have an empty Region
n_econ = econ["Country Code"].nunique()
v23_all = econ[(econ["year"] == 2023) & econ["remit"].notna()]
print(f"aggregates removed: {len(codes_raw) - n_econ} codes dropped (48 blank-region aggregates + 1 unmatched 'INX')")
print(f"ECONOMIES REMAINING: {n_econ}   (countries.csv lists {len(countries)} -> consistency check "
      f"{'OK' if n_econ == len(countries) else 'MISMATCH'})")
print(f"ECONOMIES WITH A 2023 VALUE: {len(v23_all)}")
econ_codes = set(econ["Country Code"])

# --------------------------------------------------------------------------- Q1.2 three joins
hr("Q1.2  Join 2023 values to the map on three keys")
world = gpd.read_file(URL_MAP)
print(f"map: {len(world)} units, CRS {world.crs}, columns {list(world.columns)}")
v23 = v23_all[["Country Code", "Country Name", "remit"]].rename(columns={"remit": "remit23"})
counts = {}
for key in ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]:
    j = world.merge(v23, left_on=key, right_on="Country Code", how="left", validate="m:1")
    assert len(j) == len(world)
    counts[key] = int(j["remit23"].notna().sum())
    print(f"{key:10s} -> {counts[key]:3d} of {len(world)} map units receive a value  "
          f"(units coded '-99': {(world[key] == '-99').sum()})")
best = max(counts, key=counts.get)
print(f"BEST KEY: {best}")

# --------------------------------------------------------------------------- Q1.3 anti-joins + recode
hr("Q1.3  Anti-joins with the best key, recode one unit")
j = world.merge(v23, left_on=best, right_on="Country Code", how="left")
map_no_value = j[j["remit23"].isna()]
val_no_map = v23[~v23["Country Code"].isin(world[best])]
print(f"ANTI-JOIN A: map units with NO value: {len(map_no_value)}")
no_econ = map_no_value[~map_no_value[best].isin(econ_codes)]
has_econ_na = map_no_value[map_no_value[best].isin(econ_codes)]
print(f"   - code is not a World Bank economy at all (disputed/territory/not in file): {len(no_econ)}")
print("     " + ", ".join(no_econ["ADMIN"]))
print(f"   - World Bank economy exists but 2023 value is blank: {len(has_econ_na)}")
print("     " + ", ".join(has_econ_na["ADMIN"]))
print(f"ANTI-JOIN B: 2023 values with NO map unit: {len(val_no_map)}")
print("     " + ", ".join(val_no_map["Country Name"]))

# find the unit recoverable by recoding: same name on both sides of the anti-joins
norm = lambda s: s.str.lower().str.strip()
cand = set(norm(map_no_value["ADMIN"])) & set(norm(val_no_map["Country Name"]))
print(f"name found on BOTH sides of the anti-joins: {cand}")
print("   map says:", world.loc[world["ADMIN"] == "Kosovo", ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]].iloc[0].to_dict(),
      "| World Bank uses: XKX")
world["key"] = world[best].where(world["ADMIN"] != "Kosovo", "XKX")       # the recode
world = world.merge(v23[["Country Code", "remit23"]], left_on="key", right_on="Country Code", how="left")
final_n = int(world["remit23"].notna().sum())
print(f"FINAL map units with a value after recoding Kosovo: {final_n} of {len(world)}")
print(f"   map units still without a value: {len(world) - final_n};  2023 values still without a map unit: "
      f"{len(v23) - final_n}")

# --------------------------------------------------------------------------- Q1.4 focus country
hr("Q1.4  Focus country")
row = world[world["key"] == FOCUS]
val = v23.loc[v23["Country Code"] == FOCUS, "remit23"]
print(f"{focus['country']} ({FOCUS}) 2023 value: {val.iloc[0]:.4f} % of GDP" if len(val) else "no value")
print(f"map unit after join: {'YES - ' + row['ADMIN'].iloc[0] if len(row) else 'NO'}")

# --------------------------------------------------------------------------- map helpers
SEQ_EDGES = [0, 1, 2, 5, 10, 20, np.inf]
SEQ_LABELS = ["< 1", "1 – 2", "2 – 5", "5 – 10", "10 – 20", "≥ 20"]
SEQ_COLORS = plt.get_cmap("YlGnBu")(np.linspace(0.18, 0.98, 6))

LIM = 17                                   # symmetric limit: |largest change| is 16.3 -> round up to 17
DIV_EDGES = [-LIM, -10, -5, -2, -0.5, 0.5, 2, 5, 10, LIM]
DIV_LABELS = ["−17 to −10", "−10 to −5", "−5 to −2", "−2 to −0.5", "−0.5 to +0.5 (≈ no change)",
              "+0.5 to +2", "+2 to +5", "+5 to +10", "+10 to +17"]
DIV_COLORS = plt.get_cmap("RdBu")(np.linspace(0.06, 0.94, 9))      # centre class = near white, 4 classes per side

world_nA = world[world["CONTINENT"] != "Antarctica"].copy()


def classify(values, edges):
    return pd.cut(values, bins=edges, right=False, labels=False)


def paint(ax, gdf, col, edges, colors, edge="white", lw=0.3):
    cls = classify(gdf[col], edges)
    face = [GRAY if pd.isna(c) else to_hex(colors[int(c)]) for c in cls]
    gdf.plot(ax=ax, color=face, edgecolor=edge, linewidth=lw)
    ax.set_axis_off()
    ax.set_aspect("equal")


def handles_for(colors, labels):
    handles = [Patch(facecolor=c, edgecolor="none", label=l) for c, l in zip(colors, labels)]
    handles.append(Patch(facecolor=GRAY, edgecolor="none", label="No data (gray)"))
    return handles


def legend(ax, colors, labels, title, **kw):
    return ax.legend(handles=handles_for(colors, labels), title=title, frameon=False, fontsize=8.5,
                     title_fontsize=9, **kw)


def footer(ax, text):                          # sits right under the drawn map, whatever its aspect ratio
    ax.text(0.5, -0.02, text, transform=ax.transAxes, ha="center", va="top", fontsize=8)


# --------------------------------------------------------------------------- Q1.5 map
hr("Q1.5  Map in Equal Earth")
we = world_nA.to_crs(EE)
fig, ax = plt.subplots(figsize=(11, 6))
paint(ax, we, "remit23", SEQ_EDGES, SEQ_COLORS)
ax.set_title("Personal remittances received, 2023 (% of GDP)\nSource: " + SOURCE, fontsize=11)
legend(ax, SEQ_COLORS, SEQ_LABELS, "% of GDP", loc="lower left", bbox_to_anchor=(0.02, 0.0))
footer(ax, "Projection: Equal Earth (EPSG:8857). Antarctica omitted. Gray = no data. "
          "Base map: Natural Earth 110m (177 units).")
fig.savefig(FIG / "fig1_remittances_2023_equal_earth.svg", bbox_inches="tight")
plt.close(fig)
cls_counts = classify(world["remit23"], SEQ_EDGES).value_counts().sort_index()
print("units per class:", {SEQ_LABELS[int(i)]: int(n) for i, n in cls_counts.items()})
print("saved fig1_remittances_2023_equal_earth.svg")

# --------------------------------------------------------------------------- Q2
hr("Q2.1  Continent shares of area (Antarctica excluded)")
share = {}
for name, crs in [("Web Mercator (3857)", MERC), ("Equal Earth (8857)", EE)]:
    area = world_nA.to_crs(crs).area
    share[name] = area.groupby(world_nA["CONTINENT"]).sum() / area.sum() * 100
tab = pd.DataFrame(share)
tab["Mercator minus Equal Earth"] = tab.iloc[:, 0] - tab.iloc[:, 1]
tab = tab.round(1).sort_values("Equal Earth (8857)", ascending=False)
print(tab.to_string())
print("column totals:", tab.iloc[:, :2].sum().round(1).to_dict())
m_af, e_af = tab.loc["Africa", "Web Mercator (3857)"], tab.loc["Africa", "Equal Earth (8857)"]
m_eu, e_eu = tab.loc["Europe", "Web Mercator (3857)"], tab.loc["Europe", "Equal Earth (8857)"]
print(f"Africa: {m_af} vs {e_af};  Europe: {m_eu} vs {e_eu};  Mercator Europe/Africa ratio "
      f"{m_eu / m_af:.1f}x vs Equal Earth {e_eu / e_af:.1f}x")

hr("Q2.2  Mercator beside Equal Earth")
wm = world_nA.to_crs(MERC)
aspect = lambda g: (lambda b: (b[2] - b[0]) / (b[3] - b[1]))(g.total_bounds)
fig, axes = plt.subplots(1, 2, figsize=(16, 4.6), gridspec_kw={"width_ratios": [aspect(wm), aspect(we)]})
paint(axes[0], wm, "remit23", SEQ_EDGES, SEQ_COLORS)
axes[0].set_title("Web Mercator (EPSG:3857)", fontsize=11)
paint(axes[1], we, "remit23", SEQ_EDGES, SEQ_COLORS)
axes[1].set_title("Equal Earth (EPSG:8857)", fontsize=11)
fig.suptitle("Personal remittances received, 2023 (% of GDP) — same data, two projections\nSource: " + SOURCE,
             fontsize=12, y=1.04)
fig.legend(handles=handles_for(SEQ_COLORS, SEQ_LABELS), title="% of GDP", loc="lower center", ncol=7,
           frameon=False, fontsize=9, title_fontsize=9.5, bbox_to_anchor=(0.5, -0.09))
fig.text(0.5, -0.12, "Left: Web Mercator (EPSG:3857). Right: Equal Earth (EPSG:8857). Antarctica omitted. "
         "Gray = no data. Base map: Natural Earth 110m.", ha="center", fontsize=8.5)
fig.savefig(FIG / "fig2_remittances_2023_mercator_vs_equal_earth.svg", bbox_inches="tight")
plt.close(fig)
print("saved fig2_remittances_2023_mercator_vs_equal_earth.svg")

# --------------------------------------------------------------------------- Q3
hr("Q3.1  Change 2013 -> 2023 (percentage points of GDP)")
wide = econ.pivot(index="Country Code", columns="year", values="remit")
chg = (wide[2023] - wide[2013]).dropna().rename("chg")
names = econ.drop_duplicates("Country Code").set_index("Country Code")["Country Name"]
world = world.merge(chg, left_on="key", right_index=True, how="left")
world_nA = world[world["CONTINENT"] != "Antarctica"].copy()
on_map = world[world["chg"].notna()]
print(f"economies with a value in BOTH years: {len(chg)}  (falls: {(chg < 0).sum()})")
print(f"COUNTRIES ON THE MAP WITH A CHANGE: {len(on_map)}")
print(f"   falls: {(on_map['chg'] < 0).sum()}   rises: {(on_map['chg'] > 0).sum()}   no change: {(on_map['chg'] == 0).sum()}")
hi, lo = on_map.loc[on_map["chg"].idxmax()], on_map.loc[on_map["chg"].idxmin()]
print(f"LARGEST RISE (on map): {hi['ADMIN']} {hi['chg']:+.2f} pp   (2013 {wide.loc[hi['key'], 2013]:.2f} -> 2023 {wide.loc[hi['key'], 2023]:.2f})")
print(f"LARGEST FALL (on map): {lo['ADMIN']} {lo['chg']:+.2f} pp   (2013 {wide.loc[lo['key'], 2013]:.2f} -> 2023 {wide.loc[lo['key'], 2023]:.2f})")
print("top 3 rises on map:", [(r.ADMIN, round(r.chg, 2)) for r in on_map.nlargest(3, "chg").itertuples()])
print("top 3 falls on map:", [(r.ADMIN, round(r.chg, 2)) for r in on_map.nsmallest(3, "chg").itertuples()])
print("for reference, all 167 economies -> largest rise:", names[chg.idxmax()], round(chg.max(), 2),
      "| largest fall:", names[chg.idxmin()], round(chg.min(), 2),
      "| not on map (no polygon at 110m):", sorted(set(chg.index) - set(world["key"])).__len__(), "economies")
if FOCUS in chg.index:
    print(f"{focus['country']} change: {chg[FOCUS]:+.4f} pp   (2013 {wide.loc[FOCUS, 2013]:.4f} -> 2023 {wide.loc[FOCUS, 2023]:.4f})")
else:
    print("no change can be computed")
print(f"symmetric limit used: ±{LIM}  (max |change| on map = {on_map['chg'].abs().max():.2f})")

hr("Q3.2  Diverging change map")
we = world_nA.to_crs(EE)
fig, ax = plt.subplots(figsize=(11, 6))
paint(ax, we, "chg", DIV_EDGES, DIV_COLORS, edge="#7a7a7a", lw=0.25)
ax.set_title("Change in personal remittances received, 2013 to 2023 (percentage points of GDP)\nSource: " + SOURCE,
             fontsize=11)
legend(ax, DIV_COLORS, DIV_LABELS, "2023 minus 2013, pp of GDP", loc="lower left", bbox_to_anchor=(0.02, 0.0))
footer(ax, "Projection: Equal Earth (EPSG:8857). Midpoint = 0; scale runs −17 to +17 (equal length each side). "
          "Gray = no change computable (no value in 2013 or 2023).")
fig.savefig(FIG / "fig3_remittance_change_2013_2023.svg", bbox_inches="tight")
plt.close(fig)
print("saved fig3_remittance_change_2013_2023.svg")

# --------------------------------------------------------------------------- Bonus
hr("BONUS  Dorling cartogram")
wdi = pd.read_csv(URL_WDI)
pop = wdi.loc[wdi["year"] == 2023, ["iso3", "pop"]].dropna().rename(columns={"iso3": "key", "pop": "pop23"})
dw = world_nA.to_crs(EE).merge(pop, on="key", how="left")
print("map units without 2023 population (no circle drawn):", ", ".join(dw.loc[dw["pop23"].isna(), "ADMIN"]))
dw = dw[dw["pop23"].notna()].copy().reset_index(drop=True)


def anchor(geom):                              # centroid of the largest polygon of each unit
    part = max(geom.geoms, key=lambda g: g.area) if geom.geom_type == "MultiPolygon" else geom
    return part.centroid.x, part.centroid.y


xy0 = np.array([anchor(g) for g in dw.geometry])
rad = np.sqrt(dw["pop23"].to_numpy()) * 23.8            # circle AREA proportional to population
pos = xy0.copy()
rng = np.random.default_rng(14)
pos += rng.normal(scale=1.0, size=pos.shape)            # tiny jitter so identical points can separate
for it in range(2500):                                  # Dorling-style relaxation: push overlapping circles apart,
    d = pos[:, None, :] - pos[None, :, :]               # pull each gently back toward its true location
    dist = np.sqrt((d ** 2).sum(-1)) + np.eye(len(rad)) * 1e12
    over = rad[:, None] + rad[None, :] - dist
    w = np.where(over > 0, over * rad[None, :] / (rad[:, None] + rad[None, :]), 0.0)
    push = (w[:, :, None] * d / dist[:, :, None]).sum(1)
    pos += 0.5 * push + 0.02 * (xy0 - pos) * (np.abs(push).sum(1, keepdims=True) == 0)
d = pos[:, None, :] - pos[None, :, :]
dist = np.sqrt((d ** 2).sum(-1)) + np.eye(len(rad)) * 1e12
print(f"largest remaining overlap: {max(0, (rad[:, None] + rad[None, :] - dist).max()) / 1000:.1f} km")

fig, ax = plt.subplots(figsize=(12, 6.4))
world_nA.to_crs(EE).plot(ax=ax, color="#f0f0f0", edgecolor="white", linewidth=0.3, zorder=0)
cls = classify(dw["remit23"], SEQ_EDGES)
for (x, y), r, c in zip(pos, rad, cls):
    ax.add_patch(plt.Circle((x, y), r, facecolor=GRAY if pd.isna(c) else to_hex(SEQ_COLORS[int(c)]),
                            edgecolor="white", linewidth=0.5, zorder=2))
short = {"United States of America": "USA", "Democratic Republic of the Congo": "DR Congo",
         "United Republic of Tanzania": "Tanzania", "United Kingdom": "UK"}
off = {"Bangladesh": (2.6e6, -1.7e6), "Vietnam": (1.8e6, 3.4e6), "Philippines": (2.9e6, 0.3e6),
       "Democratic Republic of the Congo": (-2.8e6, -1.8e6), "Egypt": (-1.8e6, 1.5e6), "Ethiopia": (2.5e6, 0.9e6),
       "Pakistan": (-3.0e6, 1.2e6), "Japan": (1.7e6, 1.0e6)}
for (x, y), r, nm in zip(pos, rad, dw["ADMIN"]):
    if r < 2.3e5:
        continue                                       # label only the big circles (population > ~93 million)
    lab = short.get(nm, nm)
    if nm in off:
        ax.annotate(lab, (x, y), xytext=(x + off[nm][0], y + off[nm][1]), fontsize=7, ha="center",
                    arrowprops=dict(arrowstyle="-", lw=0.5), zorder=4)
    else:
        ax.text(x, y, lab, ha="center", va="center", fontsize=7, zorder=3)
fb = (dw["key"] == FOCUS).to_numpy()
for (x, y), r, nm in zip(pos[fb], rad[fb], dw.loc[fb, "ADMIN"]):
    ax.add_patch(plt.Circle((x, y), r, facecolor="none", edgecolor="black", linewidth=1.3, zorder=5))
    ax.annotate(nm + " (focus country)", (x, y), xytext=(x + 3.0e6, y - 2.6e6), fontsize=8, fontweight="bold",
                arrowprops=dict(arrowstyle="-", lw=0.9), zorder=6)
ax.set_axis_off()
ax.set_aspect("equal")
ax.autoscale_view()
ax.set_title("Personal remittances received, 2023 (% of GDP), circle area = population 2023\n"
             "Source: " + SOURCE + "; population: WDI (wdi_multi.csv)", fontsize=10.5)
legend(ax, SEQ_COLORS, SEQ_LABELS, "% of GDP (colour)", loc="lower left", bbox_to_anchor=(0.02, 0.0))
footer(ax, "Dorling cartogram computed on Equal Earth (EPSG:8857) coordinates. Circle area ∝ population. "
          "Gray circle = no remittance data. Units without population omitted.")
fig.savefig(FIG / "fig4_bonus_dorling_cartogram_2023.svg", bbox_inches="tight")
plt.close(fig)
print("saved fig4_bonus_dorling_cartogram_2023.svg")

# numbers to support the bonus explanation
dw["area_ee"] = dw.geometry.area
has = dw[dw["remit23"].notna()]
for thr in (5, 10):
    hi_grp = has[has["remit23"] >= thr]
    print(f"countries with remit >= {thr}% of GDP: {len(hi_grp)} units = "
          f"{hi_grp['pop23'].sum() / has['pop23'].sum() * 100:.1f}% of population but "
          f"{hi_grp['area_ee'].sum() / has['area_ee'].sum() * 100:.1f}% of area (among units with data)")
tot_pop = dw["pop23"].sum()
print(f"units with NO remittance data: {dw['remit23'].isna().sum()} = {dw.loc[dw['remit23'].isna(), 'pop23'].sum() / tot_pop * 100:.1f}% "
      f"of population but {dw.loc[dw['remit23'].isna(), 'area_ee'].sum() / dw['area_ee'].sum() * 100:.1f}% of area")
print("10 most populous units:",
      [(r.ADMIN, round(r.pop23 / 1e6), None if pd.isna(r.remit23) else round(r.remit23, 1))
       for r in dw.nlargest(10, "pop23").itertuples()])
print("\nDONE")
