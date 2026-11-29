# How fast do economies 100 years behind the frontier grow?

Analysis and charts for the blog post [How fast do economies 100 years behind the frontier grow?](https://mattsclancy.github.io/2026/11/29/catch-up-growth-rates.html)

AI forecasts are often framed as "a century of progress in a decade." This project uses the Penn World Table 11.0 to measure how fast countries that were a century behind the US have actually grown.

The frontier growth rate is 2.0%/yr, the US per capita rate over 1950–2023 in these data. At that rate a century of growth is a 7.2-fold increase (1.02^100 ≈ 7.24). So a country is "100 years behind" when its GDP per capita is below 1/7.2 (13.8%) of the US level in the same year. Years behind = ln(US / country) / ln(1.02). The script also recomputes the headline numbers at 1.7%/yr, the US rate over 1973–2023.

## Data

| File | Source |
|------|--------|
| `pwt110.xlsx` | [Penn World Table 11.0](https://www.rug.nl/ggdc/productivity/pwt/), sheet "Data" |

Growth uses `rgdpna / pop`. Distance from the frontier uses `cgdpo / pop` relative to the US in the same year. Countries with under 1 million people in 2023 are excluded.

Please cite the data as: Feenstra, Robert C., Robert Inklaar and Marcel P. Timmer (2015), "The Next Generation of the Penn World Table," *American Economic Review*, 105(10), 3150–3182.

## Reproducing the analysis

```
pip install pandas numpy matplotlib openpyxl
python3 analysis.py
```

Requires Python 3.9+. Outputs are saved to `output/`. Parameters are set at the top of `analysis.py`: the frontier growth rate, the years-behind cutoff, the episode rate and length, and the population floor.

## Outputs

| File | Description |
|------|-------------|
| `output/fig1_episode_starts.png` | Years behind the US at the start of each country's 20-year, 7%+ growth window |
| `output/fig2_annual_hist.png` | Annual growth distribution, country-years ≥100 years behind |
| `output/fig3_sustained_hist.png` | 10- and 20-year compound growth, windows starting ≥100 years behind |
| `output/fig4_century_of_growth.png` | Shortest time each country took to grow 7.2x (a century at 2.0%), starting ≥100 years behind |
| `output/fig5_cutoff_sensitivity.png` | Annual growth percentiles for cutoffs of 25–150 years behind |
| `output/catchup_episodes.csv` | The 16 countries with a 7%/20-year episode |
| `output/century_of_growth.csv` | Fastest century of growth by country |
| `output/alt_frontier_rate.csv` | Headline numbers at 2.0% and 1.7% frontier growth |
| `output/percentile_table.csv` | Growth at each percentile, all horizons |
| `output/sensitivity_cutoff.csv` | Percentiles by cutoff |

## Key findings

- 4,329 country-years (99 countries, 1951–2023) were at least 100 years behind the US. Their annual per capita growth at the 75th, 90th, 95th and 99th percentiles was **4.8%, 8.0%, 10.7% and 19.3%**.
- Over 10-year windows the same percentiles are 3.8%, 6.0%, 7.4% and 10.5%. That equals about 19, 29, 36 and 50 years of frontier growth per decade.
- A century of growth in a decade needs 21.9%/yr for 10 years. Only Equatorial Guinea did it, during its oil boom (1995–2004). The fastest non-oil century of growth took 22 years in China (1990–2012) and 23 in Botswana (1966–1989).
- 15 of the 16 countries with a 20-year run of ≥7%/yr per capita growth started it at least 100 years behind. The exception is Japan (88 years behind in 1950).
- At 1.7% frontier growth, annual percentiles are essentially unchanged. The top 10% of decades deliver about 34 frontier-years instead of 29, and the fastest non-oil, non-recovery century of growth took 19 years (Botswana, China).
- The 90th percentile of annual growth stays between 8.0% and 8.2% for any cutoff from 25 to 150 years behind.

## Citation

Clancy, Matt. 2026. "How fast do economies 100 years behind the frontier grow?" https://mattsclancy.github.io/2026/11/29/catch-up-growth-rates.html
