-- name: yearly
-- Each country vs the average of its peers (all other countries), per year
WITH base AS (SELECT Year AS year, replace(Country,'Great Britain','UK') AS country, Spending_USD AS spend, Life_Expectancy AS life_exp
              FROM read_csv('{raw}', sample_size=-1))
SELECT year, country, spend, life_exp, (year // 10) * 10 AS decade,
       round(avg(spend) FILTER (WHERE country <> 'USA') OVER (PARTITION BY year), 0) AS peer_spend,
       round(avg(life_exp)    FILTER (WHERE country <> 'USA') OVER (PARTITION BY year), 2) AS peer_le
FROM base ORDER BY year, country;

-- name: us_gap
-- US spending ratio and life-expectancy gap vs the peer average, by year
WITH y AS (SELECT * FROM yearly_t)
SELECT year, round(spend / peer_spend, 2) AS spend_ratio, round(life_exp - peer_le, 2) AS le_gap_years
FROM y WHERE country = 'USA' ORDER BY year;

-- name: cost_per_year
-- Spending growth vs life-expectancy gain, first vs last year of data, per country
WITH f AS (SELECT country, arg_min(spend, year) s0, arg_max(spend, year) s1, arg_min(life_exp, year) l0, arg_max(life_exp, year) l1 FROM yearly_t GROUP BY country)
SELECT country, round(s0) AS spend_first, round(s1) AS spend_last, round(l1 - l0, 1) AS le_gain_years,
       round((s1 - s0) / (l1 - l0), 0) AS extra_dollars_per_year_gained
FROM f ORDER BY extra_dollars_per_year_gained;
