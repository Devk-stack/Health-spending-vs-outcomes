# The machine-learning part, in plain English

## What is the model?
A **linear regression**: it draws the best-fitting straight-line relationship between *life expectancy* and two inputs, the **log of health spending** and the **year**. Log spending is used because the next $1,000 of spending buys fewer extra years at high spending levels (diminishing returns). The year term captures medical progress over time.

## Why train on peers only?
We want to answer "what would life expectancy be if the US performed like its peers at this spending level?" Training on the US itself would hide the gap.

## How do we test it?
**Leave-one-country-out:** fit the model on four peers, predict the fifth, repeat for each. The average error (RMSE) shows how well the model predicts a country it has not seen.

## What the result means, and does not mean
- The US gap is the difference between the model's expectation and what actually happened.
- The US spends **more than any peer**, so the model is **extrapolating** beyond the data it saw. Treat the number as indicative, not exact.
- Life expectancy depends on much more than health spending, so this is a benchmark, not proof that the health system alone is to blame.

## Questions and limits
**Why not a more complex model?** With six countries and 50 years, a simple, explainable model is more honest. A complex one would overfit.
**What is overfitting?** Learning the quirks of the training data so well that predictions on new data get worse.
**Why use RMSE?** It is the typical size of the prediction error in the same units as the data, years of life.
**What would make it stronger?** More countries, controls for income and lifestyle, and uncertainty ranges.
