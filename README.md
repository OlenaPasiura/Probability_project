# Player Strength, Game Length and the Accuracy of Elo Forecasts in Online Chess

Mini-research project, Probability and Statistics, UCU, Autumn 2026.
Team: Olena Pasiura, Olha Repeta, Vladyslav Tkachuk.

## Contents

| Path | What it is |
|---|---|
| `analysis.ipynb` | Full analysis with all cell outputs saved: EDA, Hypothesis 1 (OLS), Hypothesis 2 (logistic regression, Wald tests), robustness checks |
| `figures/` | All figures produced by the notebook |
| `data/games_{Bullet,Blitz,Rapid}.csv.gz` | Cleaned dataset (948,844 games), one row per game |

## Data

Source: Lichess open database, standard rated games, September 2026
(https://database.lichess.org/), plus the public Lichess API for player information.
The first 1,000,000 rated Bullet/Blitz/Rapid games (no bots, no abandoned games, at least 3 moves) were
cleaned by removing duplicates, closed accounts, players flagged for cheating, and players with fewer than
10 career games in the time control.

## How to run

Requires Python 3 with `pandas`, `numpy`, `scipy`, `statsmodels`, `matplotlib`.
Keep `data/` next to the notebook and run all cells (about one minute).
