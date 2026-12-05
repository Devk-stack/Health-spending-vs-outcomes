# Is the US getting value for its health spending?

> **[Open the live dashboard](https://devk-stack.github.io/Health-spending-vs-outcomes/dashboard.html)** · [Excel models](excel/) · [Charts](charts/)

![Key chart](charts/01_spending_trend.png)


## The answer
**No. The US spent 2.1x the peer average per person in 2019 ($10,856 vs $5,152) yet had 3.6 fewer years of life expectancy.** Peers reached the US 2019 level around 2000.

## What we found
1. **US spending pulled ahead and stayed about 2x peers since 1990.** US spending per person grew from $327 (1970) to $10,856 (2019).
2. **The outcome gap widened.** US life expectancy was already below the peer average in 1970 (-0.8 years) and the shortfall grew to 5.0 years in 2020 (partly COVID-19).
3. **Spending bought less.** A regression trained only on peer countries expects roughly 83 years for the US in 2019 given its spending; the actual figure was 78.8. Out-of-sample error for peers (leave-one-country-out) was 1.5 years.
4. **Cost per year gained.** Since 1970 the US added about $1,891 of annual spending per life-year gained vs $576 for the median peer (crude, ignores inflation).

## What we recommend
- Benchmark health spending against outcomes, not against last year's budget.
- Focus reform on the drivers of poor value: prices, administration and access.
- Track a standing peer scorecard.
- Treat the model result as indicative: six countries, and US spending lies outside the peers' range.

> **Data note:** Six wealthy countries only. Life expectancy depends on many things beyond health spending (diet, income inequality, violence, drug deaths), so the gap is not attributable to the health system alone. 2020 includes COVID-19.


## How we got there
1. Load 274 country-years and compute peer averages with SQL window functions (`queries.sql`).
2. Measure the US spend ratio and life-expectancy gap by year; find when the gap opened.
3. Fit a regression of life expectancy on log spending and year using peers only, validate it leaving one country out at a time, then compare the US with its expected value (see `ML_EXPLAINED.md`).

**Data:** OECD health expenditure and life expectancy, 6 countries 1970-2020 (seaborn-data 'healthexp'); 274 country-years

## What is in this folder
| File | Purpose |
|---|---|
| `analysis.py` | Pipeline: SQL + regression |
| `queries.sql` | Three SQL queries |
| `ML_EXPLAINED.md` | Plain-English ML guide + interview Q&A |
| `dashboard.html` | Interactive dashboard |
| `charts/` | Four consulting-style charts |
| `excel/` | Formula dashboard + native PivotTables |
| `data/` | Query outputs |

## Reproduce
```bash
pip install pandas matplotlib plotly xlsxwriter duckdb scikit-learn
python analysis.py
```
