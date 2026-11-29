"""
How fast do economies that are 100 years behind the frontier grow?

"Years behind" converts GDP per capita relative to the US into the number of
years of frontier growth separating the two. The frontier rate is 2.0%/yr,
the US per capita growth rate over 1950-2023 in these data:
    years_behind = ln(US / country) / ln(1.02)
100 years behind  <=>  GDP per capita below 1/7.2 of the US (1.02^100 = 7.24).
Section 6 recomputes the headline numbers at 1.7%/yr (US, 1973-2023).

Uses Penn World Table 11.0 to
  1. show where every 20-year episode of >=7%/yr per capita growth started,
  2. describe the distribution of annual (and 10- and 20-year) growth among
     all country-years at least 100 years behind,
  3. find the shortest time any such country took to grow 8x, i.e. to
     achieve a century of frontier progress,
  4. check sensitivity to the years-behind cutoff.

Run:  python3 analysis.py
Outputs: PNGs and CSVs in output/
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.patches import Patch

os.makedirs("output", exist_ok=True)

BLUE, ORANGE, RED, GREEN = "#2c7bb6", "#e08214", "#d7191c", "#1a9641"
SLATE = "#3d3d3d"

# ── Parameters ─────────────────────────────────────────────────────────────
EPISODE_RATE = 0.07    # catch-up episode: CAGR of GDP per capita ...
EPISODE_YEARS = 20     # ... sustained over this many years
FRONTIER_G = 0.020     # frontier growth rate (US per capita, 1950-2023)
ALT_G = 0.017          # alternative: US per capita growth, 1973-2023
YEARS_BEHIND = 100     # "far from frontier": at least this many years behind
CUTOFF = (1 + FRONTIER_G) ** -YEARS_BEHIND   # = 0.138 of US GDP per capita
CENTURY = (1 + FRONTIER_G) ** YEARS_BEHIND   # = 7.24x growth
MIN_POP_2023 = 1.0     # millions; drops microstates (Aruba, BVI, Cayman...)
PCTS = [50, 75, 90, 95, 99]

# Episodes that are recoveries of output lost to war or post-Soviet collapse,
# rather than growth to levels never before reached
RECOVERY = {"ARM", "AZE", "BIH", "GEO", "LBR", "RWA"}
OIL = {"GNQ", "GAB"}

# ── Data ───────────────────────────────────────────────────────────────────
df = pd.read_excel("pwt110.xlsx", sheet_name="Data")
df = df.sort_values(["countrycode", "year"]).reset_index(drop=True)

# Growth: national-accounts real GDP (rgdpna) per person -- PWT's recommended
# series for growth over time.
df["gdppc"] = df["rgdpna"] / df["pop"]
# Level comparison across countries in a given year: output-side real GDP at
# current PPPs (cgdpo) per person, relative to the US in the same year.
df["lvl"] = df["cgdpo"] / df["pop"]
us_lvl = df[df.countrycode == "USA"].set_index("year")["lvl"]
df["rel"] = df["lvl"] / df["year"].map(us_lvl)
df["behind"] = -np.log(df["rel"]) / np.log(1 + FRONTIER_G)

grp = df.groupby("countrycode")
df["gdppc_lag"] = grp["gdppc"].shift()
df["rel_lag"] = grp["rel"].shift()
df["g"] = df["gdppc"] / df["gdppc_lag"] - 1
# Is the starting year at a new high for the country (i.e. not a rebound)?
df["prev_max"] = grp["gdppc"].transform(lambda s: s.cummax().shift())
df["new_high"] = df["gdppc_lag"] >= df["prev_max"] * 0.999

pop23 = df[df.year == 2023].set_index("countrycode")["pop"]
df = df[df.countrycode.map(pop23) >= MIN_POP_2023]
names = df.drop_duplicates("countrycode").set_index("countrycode")["country"]
names = names.replace({"Republic of Korea": "South Korea",
                       "Bosnia and Herzegovina": "Bosnia & Herz.",
                       "China, Hong Kong SAR": "Hong Kong"})


def windows(H):
    """All H-year windows: start year, CAGR of GDP per capita, rel at start."""
    out = []
    for cc, g in df.groupby("countrycode"):
        if cc == "USA":
            continue
        g = g.set_index("year")
        end = g["gdppc"].reindex(g.index + H).to_numpy()
        cagr = (end / g["gdppc"].to_numpy()) ** (1 / H) - 1
        out.append(pd.DataFrame({"cc": cc, "start": g.index, "cagr": cagr,
                                 "rel": g["rel"].to_numpy()}))
    return pd.concat(out).dropna()


# ═══════════════════════════════════════════════════════════════════════════
# 1. Catch-up episodes and where they started
# ═══════════════════════════════════════════════════════════════════════════
w20 = windows(EPISODE_YEARS)
eps = w20[w20.cagr >= EPISODE_RATE]
# For each country, the qualifying window that started furthest behind
first = (eps.sort_values("rel").groupby("cc").first()
         .assign(country=lambda x: x.index.map(names))
         .sort_values("rel"))
span = eps.groupby("cc").agg(first_start=("start", "min"),
                             last_start=("start", "max"),
                             best_cagr=("cagr", "max"),
                             max_rel_at_start=("rel", "max"))
episodes = first.join(span).rename(columns={"rel": "min_rel_at_start",
                                            "start": "start_of_min",
                                            "cagr": "cagr_of_min"})
episodes["recovery"] = episodes.index.isin(RECOVERY)
episodes.to_csv("output/catchup_episodes.csv")

print(f"\n{EPISODE_RATE:.0%}/yr for {EPISODE_YEARS} years: "
      f"{len(episodes)} countries")
print(episodes[["country", "first_start", "last_start", "best_cagr",
                "min_rel_at_start", "max_rel_at_start", "recovery"]]
      .round(3).to_string())
print(f"Share of qualifying windows starting >= {YEARS_BEHIND} years behind: "
      f"{(eps.rel < CUTOFF).mean():.1%}")
print(f"Countries with >=1 qualifying window starting below cutoff: "
      f"{(episodes.min_rel_at_start < CUTOFF).sum()} of {len(episodes)}")

episodes["behind_at_start"] = (-np.log(episodes.min_rel_at_start)
                               / np.log(1 + FRONTIER_G))
fig, ax = plt.subplots(figsize=(11, 6))
ep = episodes.sort_values("behind_at_start")
y = np.arange(len(ep))
for yi, (_, r) in zip(y, ep.iterrows()):
    c = RED if r.name in OIL else (ORANGE if r.recovery else BLUE)
    ax.plot([0, r.behind_at_start], [yi, yi], color=c, lw=1.2, alpha=0.4)
    ax.plot(r.behind_at_start, yi, "o", color=c, ms=7)
    ax.text(r.behind_at_start + 2, yi,
            f"{int(r.start_of_min)}–{int(r.start_of_min) + EPISODE_YEARS}: "
            f"{r.cagr_of_min:.1%}/yr", va="center", fontsize=8.5, color=SLATE)
ax.set_yticks(y)
ax.set_yticklabels(ep.country, fontsize=10)
ax.axvline(YEARS_BEHIND, color=RED, lw=1.6, ls="--")
ax.text(YEARS_BEHIND - 2, len(ep) - 0.5,
        f"{YEARS_BEHIND} years behind\n(1/{CENTURY:.1f} of US GDP per capita)",
        color=RED, fontsize=10, va="top", ha="right")
ax.set_xlim(0, 300)
ax.set_xlabel("Years behind the US at start of 20-year window "
              f"(at {FRONTIER_G:.1%}/yr frontier growth)", fontsize=12)
n_in = int((episodes.behind_at_start >= YEARS_BEHIND).sum())
ax.set_title(f"{n_in} of {len(episodes)} countries with a 20-year run of "
             f"≥{EPISODE_RATE:.0%}/yr growth started it ≥{YEARS_BEHIND} "
             "years behind the US", fontsize=13, fontweight="bold")
ax.plot([], [], "o", color=BLUE, label="Catch-up to new highs")
ax.plot([], [], "o", color=ORANGE,
        label="Recovery after war or post-Soviet collapse")
ax.plot([], [], "o", color=RED, label="Oil discovery")
ax.legend(fontsize=9.5, framealpha=0.9, loc="lower right")
ax.grid(axis="x", ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("output/fig1_episode_starts.png", dpi=150, bbox_inches="tight")
plt.close()

# ═══════════════════════════════════════════════════════════════════════════
# 2. Annual growth among far-from-frontier country-years
# ═══════════════════════════════════════════════════════════════════════════
obs = df[(df.countrycode != "USA") & df.g.notna() & df.rel_lag.notna()]
far = obs[obs.rel_lag < CUTOFF]
q_ann = far.g.quantile([p / 100 for p in PCTS])
q_new = far[far.new_high].g.quantile([p / 100 for p in PCTS])

us = df[df.countrycode == "USA"].dropna(subset=["g"])
us_cagr = (us.gdppc.iloc[-1] / us.gdppc_lag.iloc[0]) ** (1 / len(us)) - 1

print(f"\nFar-from-frontier sample: {len(far)} country-years, "
      f"{far.countrycode.nunique()} countries, "
      f"{int(far.year.min())}–{int(far.year.max())}")
print(f"  mean {far.g.mean():.2%}, sd {far.g.std():.2%}")
print(f"  US 1951–2023 CAGR {us_cagr:.2%}, best year {us.g.max():.2%}")

fig, ax = plt.subplots(figsize=(11, 6))
lo, hi = -0.20, 0.30
clipped = far.g.clip(lo, hi)
ax.hist(clipped, bins=np.arange(lo, hi + 0.01, 0.01), color=BLUE,
        alpha=0.85, edgecolor="white")
ymax = ax.get_ylim()[1]
for i, (p, v) in enumerate(zip(PCTS[1:], q_ann.iloc[1:])):
    ax.axvline(v, color=RED, lw=1.4, ls="--")
    ax.text(v + 0.002, ymax * (0.97 - 0.12 * (i % 2)), f"{p}th pct\n{v:.1%}", color=RED,
            fontsize=9, va="top")
ax.axvline(us_cagr, color=ORANGE, lw=2, ls="-")
ax.text(us_cagr - 0.002, ymax * 0.97, f"US average\n{us_cagr:.1%}",
        color=ORANGE, fontsize=9, va="top", ha="right")
ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, decimals=0))
ax.set_xlabel("Annual growth in real GDP per capita "
              "(tails pooled at −20% and +30%)", fontsize=12)
ax.set_ylabel("Country-years", fontsize=12)
ax.set_title(f"Annual growth in countries at least {YEARS_BEHIND} years "
             f"behind the US, 1951–2023 (n = {len(far):,})",
             fontsize=13, fontweight="bold")
ax.grid(axis="y", ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("output/fig2_annual_hist.png", dpi=150, bbox_inches="tight")
plt.close()

# ═══════════════════════════════════════════════════════════════════════════
# 3. Sustained growth: 10- and 20-year windows starting far from frontier
# ═══════════════════════════════════════════════════════════════════════════
w10 = windows(10)
far10 = w10[w10.rel < CUTOFF]
far20 = w20[w20.rel < CUTOFF]
q10 = far10.cagr.quantile([p / 100 for p in PCTS])
q20 = far20.cagr.quantile([p / 100 for p in PCTS])

fig, axes = plt.subplots(1, 2, figsize=(14, 6), sharey=False)
for ax, data, q, H in [(axes[0], far10, q10, 10), (axes[1], far20, q20, 20)]:
    ax.hist(data.cagr.clip(-0.06, 0.12), bins=np.arange(-0.06, 0.1225, 0.005),
            color=BLUE, alpha=0.85, edgecolor="white")
    ymax = ax.get_ylim()[1]
    for i, (p, v) in enumerate(zip(PCTS[1:], q.iloc[1:])):
        ax.axvline(v, color=RED, lw=1.4, ls="--")
        ax.text(v + 0.001, ymax * (0.97 - 0.12 * (i % 2)), f"{p}th\n{v:.1%}", color=RED,
                fontsize=9, va="top")
    ax.xaxis.set_major_locator(mtick.MultipleLocator(0.02))
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, decimals=0))
    ax.set_xlabel(f"{H}-year compound annual growth, GDP per capita",
                  fontsize=12)
    ax.set_ylabel("Country-windows (overlapping)", fontsize=12)
    ax.set_title(f"{H}-year windows (n = {len(data):,})", fontsize=13,
                 fontweight="bold")
    ax.grid(axis="y", ls="--", alpha=0.4)
fig.suptitle(f"Sustained growth in countries starting at least "
             f"{YEARS_BEHIND} years behind the US", fontsize=13, fontweight="bold")
plt.tight_layout()
plt.savefig("output/fig3_sustained_hist.png", dpi=150, bbox_inches="tight")
plt.close()

# ═══════════════════════════════════════════════════════════════════════════
# 4. Sensitivity of the annual percentiles to the cutoff
# ═══════════════════════════════════════════════════════════════════════════
yrs = np.arange(25, 151, 5)
cuts = (1 + FRONTIER_G) ** -yrs.astype(float)
sens = pd.DataFrame({p: [obs[obs.rel_lag < c].g.quantile(p / 100)
                         for c in cuts] for p in [75, 90, 95, 99]},
                    index=pd.Index(yrs, name="years_behind"))
sens["rel_cutoff"] = cuts
sens["n"] = [int((obs.rel_lag < c).sum()) for c in cuts]
sens.to_csv("output/sensitivity_cutoff.csv")

fig, ax = plt.subplots(figsize=(11, 6))
for p, c in zip([75, 90, 95, 99], ["#6a3d9a", BLUE, ORANGE, RED]):
    ax.plot(yrs, sens[p], color=c, lw=2.2, marker="o", ms=4,
            label=f"{p}th percentile")
ax.axvline(YEARS_BEHIND, color="grey", lw=1.4, ls="--", alpha=0.6)
ax.yaxis.set_major_locator(mtick.MultipleLocator(0.02))
ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, decimals=0))
ax.set_ylim(0, 0.21)
ax.set_xlabel("Cutoff: minimum years behind the US", fontsize=12)
ax.set_ylabel("Annual growth in GDP per capita", fontsize=12)
ax.set_title("Percentiles of annual growth barely move with the cutoff",
             fontsize=13, fontweight="bold")
ax.legend(fontsize=9.5, framealpha=0.9, loc="center right",
          bbox_to_anchor=(1, 0.70))
ax.grid(axis="y", ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("output/fig5_cutoff_sensitivity.png", dpi=150,
            bbox_inches="tight")
plt.close()

# ═══════════════════════════════════════════════════════════════════════════
# 5. How long did it take to achieve a century of frontier progress?
# ═══════════════════════════════════════════════════════════════════════════
def century_times(cutoff, century):
    """Shortest span over which each country grew `century`-fold, starting
    from a year in which it was below `cutoff` of US GDP per capita."""
    rows = []
    for cc, g in df.groupby("countrycode"):
        if cc == "USA":
            continue
        g = g.dropna(subset=["gdppc"]).set_index("year")
        best = None
        for y0 in g.index[g["rel"] < cutoff]:
            later = g.loc[y0:, "gdppc"]
            hit = later[later >= century * g.at[y0, "gdppc"]]
            if len(hit) and (best is None or hit.index[0] - y0 < best[0]):
                best = (hit.index[0] - y0, y0, hit.index[0])
        if best:
            rows.append({"cc": cc, "country": names[cc], "years": best[0],
                         "start": best[1], "end": best[2]})
    return pd.DataFrame(rows).sort_values("years").set_index("cc")


fast = century_times(CUTOFF, CENTURY)
fast["category"] = "catch-up"
fast.loc[fast.index.isin(RECOVERY), "category"] = "recovery"
fast.loc[fast.index.isin(OIL), "category"] = "oil"
fast.to_csv("output/century_of_growth.csv")
n_starting = obs[obs.rel_lag < CUTOFF].countrycode.nunique()
print(f"\nCountries that grew {CENTURY:.1f}x after starting "
      f">= {YEARS_BEHIND} years behind: {len(fast)} of {n_starting}")
print(fast.to_string())

fig, ax = plt.subplots(figsize=(11, 6))
fy = np.arange(len(fast))[::-1]
cmap = {"catch-up": BLUE, "recovery": ORANGE, "oil": RED}
ax.barh(fy, fast.years, color=[cmap[c] for c in fast.category], alpha=0.85,
        height=0.65)
for yi, (_, r) in zip(fy, fast.iterrows()):
    ax.text(r.years + 0.8, yi, f"{int(r.years)} yrs ({int(r.start)}–{int(r.end)})",
            va="center", fontsize=8.5, color=SLATE)
ax.set_yticks(fy)
ax.set_yticklabels(fast.country, fontsize=10)
ax.axvline(10, color=SLATE, lw=1.4, ls="--", alpha=0.7)
ax.text(10.6, fy.max() + 0.75, "10 years", fontsize=9.5, color=SLATE,
        va="center")
ax.set_xlim(0, 85)
ax.set_ylim(-0.6, fy.max() + 1.1)
ax.set_xlabel(f"Years taken to grow GDP per capita {CENTURY:.1f}x "
              f"(a century of growth at {FRONTIER_G:.1%}/yr)", fontsize=12)
ax.set_title(f"Fastest {CENTURY:.1f}x growth by countries starting at least "
             f"{YEARS_BEHIND} years behind the US", fontsize=13,
             fontweight="bold")
ax.legend(handles=[Patch(color=cmap[k], alpha=0.85, label=lab) for k, lab in
                   [("catch-up", "Catch-up to new highs"),
                    ("recovery", "Recovery after war"),
                    ("oil", "Oil discovery")]],
          fontsize=9.5, framealpha=0.9, loc="center right")
ax.grid(axis="x", ls="--", alpha=0.4)
plt.tight_layout()
plt.savefig("output/fig4_century_of_growth.png", dpi=150, bbox_inches="tight")
plt.close()

# ═══════════════════════════════════════════════════════════════════════════
# Summary table: "if the US performed at the Xth percentile..."
# ═══════════════════════════════════════════════════════════════════════════
def yrs_per_decade(g, frontier=FRONTIER_G):
    """Years of frontier progress achieved in 10 years at growth rate g."""
    return 10 * np.log(1 + g) / np.log(1 + frontier)


no_outl = far[far.i_outlier != "Outlier"].g.quantile([p / 100 for p in PCTS])
summary = pd.DataFrame({
    "top_share": [f"top {100 - p}%" for p in PCTS],
    "annual": q_ann.values,
    "annual_new_highs_only": q_new.values,
    "annual_excl_price_outliers": no_outl.values,
    "10yr_cagr": q10.values,
    "20yr_cagr": q20.values,
    "frontier_years_per_decade_10yr": yrs_per_decade(q10.values),
}, index=pd.Index(PCTS, name="percentile"))
summary.to_csv("output/percentile_table.csv", float_format="%.4f")
print("\nGrowth at each percentile, far-from-frontier group:")
out = summary.set_index("top_share").copy()
out.iloc[:, :-1] *= 100
print(out.round(1).to_string())
print(f"\nNew-highs-only annual sample: {int(far.new_high.sum())} obs")
print(f"10-yr windows: {len(far10)} ({far10.cc.nunique()} countries); "
      f"20-yr windows: {len(far20)} ({far20.cc.nunique()} countries)")

# Where did the famous catch-up cases sit in the annual distribution?
for cc, y0, y1 in [("KOR", 1963, 1983), ("TWN", 1957, 1977),
                   ("CHN", 1990, 2010), ("JPN", 1950, 1970)]:
    s = df[(df.countrycode == cc) & df.year.between(y0 + 1, y1)].g
    pct = [(far.g < v).mean() for v in s]
    print(f"{names[cc]} {y0}–{y1}: median annual growth {s.median():.1%}, "
          f"median percentile in far group {np.median(pct):.0%}, "
          f"years above 90th pct {np.mean(np.array(pct) >= .9):.0%}")

# ═══════════════════════════════════════════════════════════════════════════
# 6. Sensitivity to the frontier growth rate: headline numbers at ALT_G
# ═══════════════════════════════════════════════════════════════════════════
rows = []
for fg in [FRONTIER_G, ALT_G]:
    cut = (1 + fg) ** -YEARS_BEHIND
    cen = (1 + fg) ** YEARS_BEHIND
    need = cen ** 0.1 - 1                      # CAGR for a century in a decade
    fa = obs[obs.rel_lag < cut]
    f10 = w10[w10.rel < cut]
    ct = century_times(cut, cen)
    ct_non_oil = ct[~ct.index.isin(OIL)]
    q1 = fa.g.quantile([.75, .9, .95, .99]).values
    q10a = f10.cagr.quantile([.75, .9, .95, .99]).values
    rows.append({
        "frontier_growth": fg, "century_multiple": cen, "rel_cutoff": cut,
        "growth_needed_century_in_decade": need,
        "n_country_years": len(fa), "n_countries": fa.countrycode.nunique(),
        "annual_p75": q1[0], "annual_p90": q1[1], "annual_p95": q1[2],
        "annual_p99": q1[3],
        "share_years_above_needed": (fa.g >= need).mean(),
        "10yr_p90": q10a[1], "10yr_p99": q10a[3],
        "frontier_yrs_per_decade_p90": yrs_per_decade(q10a[1], fg),
        "frontier_yrs_per_decade_p99": yrs_per_decade(q10a[3], fg),
        "n_10yr_windows_above_needed": int((f10.cagr >= need).sum()),
        "countries_10yr_above_needed": ", ".join(
            sorted(names[c] for c in f10[f10.cagr >= need].cc.unique())),
        "n_countries_reaching_century": len(ct),
        "fastest_century_non_oil": ", ".join(
            f"{r.country} {int(r.years)}y ({int(r.start)}-{int(r.end)})"
            for _, r in ct_non_oil.head(4).iterrows()),
    })
alt = pd.DataFrame(rows).set_index("frontier_growth")
alt.to_csv("output/alt_frontier_rate.csv", float_format="%.4f")
print("\nHeadline numbers by frontier growth rate:")
print(alt.T.to_string())
