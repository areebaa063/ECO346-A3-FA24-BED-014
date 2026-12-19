# ECO346-A3-FA24-BED-014

ECO346 Data Visualization Techniques for Economists, Assignment 3 (Fall 2026), Section B.
Registration number: 014. Language: Python.

**Focus country:** N = 14, so k = ((14 − 1) mod 217) + 1 = 14. Row 14 of `countries.csv` is **Burundi (BDI)**.

**Reproduce:** `python code/analysis.py` reads every file straight from the course repository
(`raw.githubusercontent.com/rafi-amiruddin/DVTE/main/data/...`), prints every number below and writes the four SVGs to `figures/`.
The printed output is saved in `code/results_log.txt`.

---

## Question 1. From a raw World Bank file to a world map

### 1.1 Reading, reshaping, removing aggregates

The remittance file has 4 note lines above the header, one column per year (1960–2025) and 266 codes. I skipped the notes, melted the year columns into one row per country-year (17,556 rows), and joined the metadata on `Country Code`.

- Join check: 265 of 266 codes matched. The one code without a match is `INX` (not a country). Aggregates have an empty `Region`, so keeping rows with a `Region` removes 49 codes (48 blank-region aggregates plus `INX`).
- **Economies remaining: 217** (this equals the number of rows in `countries.csv`, a useful cross-check).
- **Economies with a 2023 value: 174.**

### 1.2 Joining to the map on three keys

| Key | Map units that receive a 2023 value (of 177) |
|---|---|
| `ISO_A3` | **141** |
| `ISO_A3_EH` | **143** (best key) |
| `ADM0_A3` | **142** |

### 1.3 Anti-joins, recoding, final count

Using `ISO_A3_EH`:

- Anti-join A, map units with no value: 34 (8 are not World Bank economies; 26 are World Bank economies whose 2023 value is blank).
- Anti-join B, 2023 values with no map unit: 31 (mostly microstates and small islands).
- The unit recovered by recoding is **Kosovo**: the map codes it `-99` (`ADM0_A3` = `KOS`), the World Bank uses `XKX`. I recoded the map key to `XKX`.
- **Final map units with a value: 144 of 177.** (33 map units remain without a value, 30 values remain without a map unit.)

**Explanation (≤ 80 words):**
ISO_A3 misses France and Norway because Natural Earth stores the placeholder -99 in that field for both, a known quirk for states with overseas territories. ISO_A3_EH, the harmonised code, fills them in. Many units still lack a value: the World Bank has no 2023 figure for 26 economies (Chad, Cuba, Iran); seven units are not World Bank economies (Taiwan, Western Sahara); and 30 small states have no polygon at 110m scale.

### 1.4 Focus country

Burundi (BDI): **2023 value = 5.72 % of GDP** (5.7225). It **has a map unit** after the join and is one of the 144 coloured units.

### 1.5 Map (Equal Earth, Antarctica omitted)

![Remittances 2023, Equal Earth](figures/fig1_remittances_2023_equal_earth.svg)

Sequential palette (YlGnBu), six classes with breaks at 1, 2, 5, 10 and 20 % of GDP because the data are strongly right-skewed (median 2.2, maximum 37.8). Gray = no data.

---

## Question 2. Projections change what a map says

### 2.1 Share of total area by continent (Antarctica excluded), %

| Continent | Web Mercator (EPSG:3857) | Equal Earth (EPSG:8857) |
|---|---:|---:|
| Africa | 10.2 | 22.2 |
| Asia | 14.4 | 23.1 |
| Europe | 31.1 | 17.1 |
| North America | 34.6 | 18.1 |
| Oceania | 3.3 | 6.3 |
| South America | 6.4 | 13.2 |
| Seven seas (open ocean) | 0.0 | 0.0 |
| **Total** | **100.0** | **100.0** |

(In this map file Russia is classified as Europe.)

### 2.2 Web Mercator beside Equal Earth

![Mercator vs Equal Earth](figures/fig2_remittances_2023_mercator_vs_equal_earth.svg)

### 2.3 Which projection for a choropleth? (≤ 100 words)

A choropleth should use an equal-area projection such as Equal Earth, because readers judge how much of the map a colour covers. In Web Mercator Europe takes 31.1% of the area and Africa only 10.2%, so Europe looks three times larger. In Equal Earth the shares are 17.1% and 22.2%, and Africa is really the bigger one. Mercator inflates high latitudes, so pale northern countries dominate while tropical ones shrink. Equal Earth keeps areas true, so visual weight matches real size.

---

## Question 3. Mapping change

### 3.1 Change in remittances, 2023 minus 2013 (percentage points of GDP)

- Countries on the map with a change (value in both years): **141**
- Of these, **57 show a fall** (84 show a rise, none are exactly zero).
- **Largest rise: Nicaragua, +16.34 pp** (9.85 % in 2013 to 26.18 % in 2023).
- **Largest fall: Armenia, −13.32 pp** (19.71 % in 2013 to 6.40 % in 2023).
- **Burundi (focus country): +3.74 pp** (1.98 % in 2013 to 5.72 % in 2023).

(For reference, counting all economies without needing a map polygon, 167 have a change and 72 fall. The largest rise and fall are the same.)

### 3.2 Diverging map

![Change in remittances 2013 to 2023](figures/fig3_remittance_change_2013_2023.svg)

Palette: ColorBrewer RdBu (blue = rise, red = fall), nine classes with the neutral class centred on zero and the scale running from −17 to +17, so both sides have the same length (four classes each, same break points: 0.5, 2, 5, 10 and 17). The largest absolute change on the map is 16.3, so 17 is the smallest round limit that covers it.

### 3.3 Why the midpoint must be zero (≤ 80 words)

Zero separates a rise from a fall, so the neutral colour must sit exactly at zero; then red means fell, blue means rose, and darker shades mean larger moves. If one side of the scale were longer, the neutral colour would fall on a non-zero value. Small rises could then look like falls, or the reverse, and equal changes would get unequal colour strength, misleading the reader. Here the scale runs from minus 17 to plus 17.

---

## Bonus. Dorling cartogram

![Dorling cartogram](figures/fig4_bonus_dorling_cartogram_2023.svg)

Circle area is proportional to 2023 population (`pop` in `wdi_multi.csv`); colour is the 2023 remittance share from the World Bank file used in Question 1. Python has no `cartogram_dorling()`, so I implemented the Dorling algorithm directly: circles start at each country's centroid in Equal Earth coordinates and are pushed apart until they no longer overlap (largest remaining overlap 0.5 km), with a gentle pull back toward their true location. Six map units without a population figure (Western Sahara, Falkland Islands, French Southern and Antarctic Lands, Taiwan, Northern Cyprus, Somaliland) have no circle. Burundi is ringed in black.

**What it shows that the Question 1 map hides (≤ 80 words):**
The Question 1 map allocates space by land area, so Russia, Canada and Australia look important while Bangladesh or Burundi nearly vanish. Circles show people: India and China dominate, and Pakistan, Bangladesh and the Philippines stand out as populous, remittance-reliant countries. Countries receiving 5% or more of GDP hold 12.3% of the mapped population but only 4.6% of its land area, so an area map understates how many people depend on remittances.

---

## Notes

- Projections: Equal Earth = EPSG:8857, Web Mercator = EPSG:3857; the source map is in EPSG:4326 (longitude/latitude).
- Areas were computed on the projected geometries; Antarctica is excluded in every map and in the area shares.
- Remittance values come only from the raw World Bank file. `wdi_multi.csv` is used only for population (bonus), as the instructions say.
- Map source: Natural Earth 110m (177 units). Data source: World Bank, World Development Indicators, BX.TRF.PWKR.DT.GD.ZS (file last updated 2026-12-16).
