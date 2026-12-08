# Player Strength, Game Length and the Accuracy of Elo Forecasts in Online Chess

Mini-research project for the course *Probability and Statistics*, Ukrainian Catholic University, autumn 2026.

**Team:** Olena Pasiura, Olha Repeta, Vladyslav Tkachuk

We analyse **948,844 rated games** from the Lichess open database (September 2026) to answer two questions:

1. **Do games between stronger players last longer?**
2. **Does the Elo formula forecast game results correctly?**

Every test is run separately for Bullet, Blitz and Rapid, because each time control has its own rating pool.

📄 **[Final report (PDF)](report/report.pdf)** · 📓 **[Notebook with all outputs](analysis.ipynb)**

## Key findings

**Hypothesis 1: stronger players play longer games.** In an OLS regression of the number of moves on the average rating (HC3 robust standard errors), the slope is positive in every mode: about **+0.8 to +0.9 moves per 100 rating points** (T = 68 to 173). A median-split two-sample t-test agrees. The effect is real but small: rating explains only 3–8% of the variation in game length.

**Hypothesis 2: the Elo formula is not calibrated on Lichess.** Elo's expected score is exactly a logistic model with β₀ = 0 and β₁ = ln(10)/400 ≈ 0.00576. Logistic regression on decisive games rejects both values in every mode (Wald |z| ≥ 15):

| | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Fitted slope β₁ (Elo: 0.00576) | 0.00378 | 0.00394 | 0.00393 |
| Slope as a share of Elo's | 66% | 68% | 68% |
| White's advantage, in rating points | ≈ 16 | ≈ 20 | ≈ 20 |
| Test log-loss: fitted model / Elo | 0.6793 / 0.6823 | 0.6792 / 0.6819 | 0.6790 / 0.6820 |

A rating gap is worth only about two thirds of what Elo assumes. For example, a 200-point favourite in Blitz wins about **69%** of decisive games, while Elo predicts **76%**. Elo also ignores White's first-move advantage. The fitted curve forecasts unseen games better (70/30 train/test split). The results hold under stricter filters (both players with ≥ 30 career games; no fresh accounts rated 1500).

<p align="center">
  <img src="figures/fig7_h2_sigmoid_comparison.png" width="90%" alt="Binned win rate of White, fitted logistic curve and the Elo curve">
</p>

## Repository structure

```
├── analysis.ipynb          Full analysis: EDA, Hypothesis 1, Hypothesis 2, robustness (outputs saved)
├── figures/                Figures produced by the notebook
├── pipeline/               Data collection and cleaning
│   ├── filt.py             Streams the Lichess PGN dump and writes one CSV row per game
│   ├── fetch_players.py    Gets career game counts and cheating flags from the Lichess API
│   ├── build_final.py      Applies the filters and writes the final dataset per time control
│   └── check_data.py       Data-quality checks and quick descriptive statistics
└── report/
    ├── report.pdf          Final report
    ├── report.md           Report source (Markdown)
    ├── build.sh            Builds report.pdf (pandoc → DOCX → LibreOffice)
    └── intermediate_report.md
```

## Data

- **Source:** [Lichess open database](https://database.lichess.org/), file `lichess_db_standard_rated_2026-09.pgn.zst` (29 GB), plus the public [Lichess API](https://lichess.org/api) for player information.
- **Sample:** the first 1,000,000 rated Bullet, Blitz and Rapid games of the month, excluding bot games, games ended as *Abandoned* or *Rules infraction*, and games with fewer than 3 moves.
- **Cleaning:** we removed duplicates, games where an account no longer exists, games with a player flagged for a terms-of-service violation, and games where either player had fewer than 10 career games in that time control.

| Time control | Games |
|---|---:|
| Bullet | 348,422 |
| Blitz | 447,509 |
| Rapid | 152,913 |

The cleaned dataset (`games_{Bullet,Blitz,Rapid}.csv.gz`, about 40 MB) is not stored in git. Download it from **[Google Drive](https://drive.google.com/drive/folders/1k_ge0YYPN94b9z98fgSsfpDB5pUDy9zA)** or rebuild it as shown below.

## How to reproduce

Requirements: Python 3 with `pandas`, `numpy`, `scipy`, `statsmodels` and `matplotlib`.

**Run the analysis.** Put the three `.csv.gz` files into `data/` next to the notebook, then run all cells of `analysis.ipynb` (about one minute).

**Rebuild the dataset from scratch (optional, takes several hours).** The dump is streamed, so it never has to be stored on disk.

```sh
mkdir -p data && cd data
curl -sL https://database.lichess.org/standard/lichess_db_standard_rated_2026-09.pgn.zst \
  | zstdcat | python3 ../pipeline/filt.py - --out games --speeds Bullet Blitz Rapid --limit 1000000
cd ..
python3 pipeline/fetch_players.py data/games_full.csv data/players.csv   # Lichess API, rate-limited
python3 pipeline/build_final.py                                          # writes data/final/
mv data/final/games_*.csv.gz data/
```

**Rebuild the report** (requires `pandoc` and LibreOffice): `sh report/build.sh`

## Team

| Member | Contribution |
|---|---|
| Olena Pasiura | Data loading, exploratory analysis, Hypothesis 1 (OLS regression, two-sample t-test) |
| Olha Repeta | Hypothesis 2 (logistic regression, Wald tests, out-of-sample calibration) |
| Vladyslav Tkachuk | Data pipeline and cleaning, robustness checks, final report |
