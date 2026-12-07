---
title: "Player Strength, Game Length and the Accuracy of Elo Forecasts in Online Chess"
subtitle: "Mini-research project, Probability and Statistics, UCU, Autumn 2026"
author: "Olena Pasiura, Olha Repeta, Vladyslav Tkachuk"
---

# 1. Research topic and objective

Online chess servers record every game together with both players' ratings, so they give a large, clean dataset for two questions about player strength:

1. **Does a game between stronger players last longer?** Strong players make fewer early blunders, so we expect their games to reach the middlegame and endgame more often.
2. **Does the rating system forecast results correctly?** The classical Elo formula turns a rating difference into an expected result. We check whether that forecast matches what actually happens on Lichess.

Every analysis is done separately for three time controls (Bullet, Blitz, Rapid), because each has its own rating pool and its own playing conditions.

# 2. Data and exploratory analysis

**Source.** Lichess open database, standard rated games, September 2026 (`lichess_db_standard_rated_2026-09.pgn.zst`, database.lichess.org), plus the public Lichess API for player information. The 29 GB file was streamed and parsed with our own script. We kept rated Bullet, Blitz and Rapid games without bots and without the terminations *Abandoned* or *Rules infraction*, with at least 3 moves, and stopped after the first 1,000,000 such games. Classical games were excluded.

**Cleaning.** Using the Lichess API, we removed duplicates, games where an account no longer exists, games where a player is flagged for a terms-of-service violation (cheating), and games where a player had fewer than 10 career games in that time control (newcomers with unreliable ratings). 948,844 games remain (Table 1). Each row is one game. The main variables are `white_elo`, `black_elo`, `rating_diff` = white − black, `score_white` (1 / 0.5 / 0), `n_moves` (full moves), `termination` and `speed`.

*Table 1. Cleaning steps.*

| Step | Games left |
|---|---:|
| Parsed games | 1,000,000 |
| Without duplicates | 999,986 |
| Both accounts exist | 999,434 |
| No player flagged for cheating | 984,336 |
| Both players ≥ 10 career games in the mode | **948,844** |
| of which Bullet / Blitz / Rapid | 348,422 / 447,509 / 152,913 |

*Table 2. Descriptive statistics by time control.*

| | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Games | 348,422 | 447,509 | 152,913 |
| Moves: mean (SD) | 32.4 (12.8) | 34.5 (15.7) | 32.8 (17.0) |
| Moves: median | 31 | 32 | 30 |
| Moves: skewness | 0.59 | 0.70 | 0.86 |
| Moves: excess kurtosis | 1.07 | 0.57 | 0.86 |
| Average rating: mean (SD) | 1766 (396) | 1612 (355) | 1477 (355) |
| Rating gap: median | 31 | 29 | 35 |
| Draws | 2.6% | 4.0% | 4.5% |
| Lost on time | 54.0% | 24.3% | 11.3% |
| White's mean score | 0.515 | 0.519 | 0.519 |

**What the exploration showed** (Figure 1, Table 2, notebook Section 2):

- Game length is right-skewed (skewness 0.6–0.9: a long tail of 60–100-move games, mean above median) and has somewhat heavier tails than a normal distribution (positive excess kurtosis), so it is not normally distributed. With more than 150,000 games per mode, the sample means and regression slopes are still approximately normal. A simulation in the notebook (2,000 samples of only 100 games) already gives a standardised mean that a Kolmogorov–Smirnov test cannot tell apart from N(0, 1).
- Average rating and game length are positively correlated (r = 0.29, 0.17, 0.17). This motivated Hypothesis 1.
- White scores above 0.5 in every mode, while the Elo formula with equal ratings predicts exactly 0.5. Most games are between nearly equal players (median gap of about 30 points), because Lichess pairs players by rating. This motivated Hypothesis 2.
- The modes differ a lot: half of Bullet games end on time, compared with one Rapid game in nine. This is why every test is run per mode.

![Figure 1. Distribution of average rating (left) and game length (right) by time control.](../figures/fig1_eda_distributions.png){width=100%}

# 3. Hypotheses

**Hypothesis 1 (game length).**
*In words:* games between stronger players are longer.
*Statistically:* in the linear model
$$\text{n\_moves}_i = \beta_0 + \beta_1\,\text{avg\_elo}_i + \varepsilon_i,\qquad \text{avg\_elo} = (\text{white\_elo}+\text{black\_elo})/2,$$
we test $H_0: \beta_1 = 0$ against $H_1: \beta_1 > 0$ in each mode. As a simpler secondary check, we split each mode at the median `avg_elo` and test $H_0: \mu_{\text{high}} = \mu_{\text{low}}$ against $H_1: \mu_{\text{high}} \neq \mu_{\text{low}}$ for the mean number of moves.

**Hypothesis 2 (Elo forecast).**
*In words:* the Elo formula predicts results correctly, so a higher-rated player wins as often as Elo says.
*Statistically:* for decisive games we fit the logistic model
$$P(\text{White wins}\mid d) = \frac{1}{1+e^{-(\beta_0+\beta_1 d)}},\qquad d = \text{white\_elo}-\text{black\_elo}.$$
The Elo formula $E = 1/(1+10^{-d/400})$ is exactly this model with $\beta_0 = 0$ and $\beta_1 = \ln(10)/400 \approx 0.00576$. Hypothesis 2 therefore becomes two tests in each mode: $H_0: \beta_1 = 0.00576$ against $H_1: \beta_1 \neq 0.00576$, and $H_0: \beta_0 = 0$ against $H_1: \beta_0 \neq 0$. As a secondary check, a one-sample z-test compares the mean of (actual score − Elo expected score) with 0.

The main analysis has 9 tests at α = 0.05: one for Hypothesis 1 and two for Hypothesis 2 in each of the three modes. A Bonferroni correction (α = 0.05/9 ≈ 0.0056) changes none of the decisions below, because every p-value is below 10^−50^.

# 4. Methods and why they fit our data

**t-test for the OLS slope (Hypothesis 1).** The slope is estimated by ordinary least squares, and its significance is tested with $T = \hat\beta_1/\text{SE}(\hat\beta_1)$, which is approximately $t_{N-2}$ under $H_0$. The distribution is not exact, because the residuals are not normal and we use robust standard errors (see below); it holds by the CLT, and with N > 150,000 $t_{N-2}$ is the same as N(0, 1). We reject $H_0$ if $T > t_{0.95,N-2} \approx 1.645$. The alternative is one-sided because the hypothesis states the direction (longer games) before seeing the data.

Linear regression fits Hypothesis 1 better than comparing two groups, for three reasons. It uses the whole rating scale instead of two halves. It gives an interpretable rate (moves per 100 rating points). It can include control variables.

Conditions, and how we checked them:

- *Linearity:* the residuals-versus-fitted plot of the model with controls shows no curve (Appendix, Figure A1).
- *Constant variance:* the spread of the residuals is not the same at all rating levels (heteroskedasticity). We therefore use HC3 robust standard errors, which remain valid without this assumption (MacKinnon and White, 1985).
- *Normal residuals:* not true (right tail in the Q-Q plot), but with N > 150,000 the slope estimator is approximately normal by the CLT.
- *Independent games:* discussed in Section 5.

A second model adds the absolute rating difference and a time-forfeit indicator, to check that the rating effect is not caused by these factors.

**Two-sample t-test (secondary check of Hypothesis 1).** Before choosing regression, our first plan was simply to compare two groups, and we keep this test as an independent check of the regression result. It splits each mode into a stronger and a weaker half at the median rating and compares their mean game lengths with a pooled-variance t-test: $T = (\overline{X}_{\text{high}}-\overline{X}_{\text{low}})/\big(s_p\sqrt{1/n_1+1/n_2}\big)$, which has a $t_{n_1+n_2-2}$ distribution under $H_0$. We reject $H_0$ if $|T| > 1.96$. Here we use a two-sided alternative, which is stricter: it does not assume the direction, so it is an independent check of the one-sided regression result. The groups are almost equal in size and very large, so the test is robust to the non-normality and the moderate differences in variance.

**Logistic regression with the Wald test (Hypothesis 2).** The outcome (White wins or loses) is binary, and its probability must stay between 0 and 1. A straight line cannot do that; the logistic S-curve can. Because the Elo formula is itself a logistic curve, Elo becomes one specific value of the model's parameters, and we can test it directly. The coefficients are estimated by maximum likelihood.

For large samples, the maximum-likelihood estimate is approximately normal, so the Wald statistic $z = (\hat\beta_1 - 0.00576)/\text{SE}(\hat\beta_1)$ follows N(0, 1) under $H_0$. We reject if $|z| > 1.96$. Equivalently, we reject if 0.00576 lies outside the 95% confidence interval $\hat\beta_1 \pm 1.96\,\text{SE}$.

Conditions: the outcome is binary (draws, 2.6–4.5% of games, are dropped in the main model and kept as 0.5 in a check), the observations are independent (Section 5), and the log-odds are linear in $d$. The binned win rates in Figure 3 follow the fitted curve closely, which supports the last condition.

**One-sample z-test (secondary check of Hypothesis 2).** This was our first plan in the intermediate report: compare each game's real result with the Elo expected score and check that the difference is zero on average. For the differences $D_i$ = actual score − Elo expected score, $H_0: \mu_D = 0$ against $H_1: \mu_D \neq 0$, with $Z = \overline{D}/(s_D/\sqrt{n})$, which is approximately N(0, 1) under $H_0$ by the central limit theorem (n > 140,000 in every mode). We reject $H_0$ if $|Z| > 1.96$. This is the statistic of the usual one-sample t-test. As for the OLS slope, its distribution comes from the CLT, not from normal data ($D_i$ is bounded and far from normal), and at this n the t and N(0, 1) critical values are both 1.960. We write it as a z-test to match the Wald z-tests of Hypothesis 2. We run it twice: from White's side and from the higher-rated player's side. We keep it only as a check because one average mixes two different errors: White's advantage and a wrong slope can partly cancel each other. The logistic model separates them into $\beta_0$ and $\beta_1$.

**Out-of-sample comparison.** With almost a million games, the Wald test would reject Elo even for a tiny, useless deviation. So we also ask a practical question: does the fitted curve forecast *new* games better than Elo? Evaluating on games the model has not seen prevents it from winning only by fitting noise. Each mode is split at random into 70% training and 30% test games (seed 42). On the test games we compare the fitted model with the fixed Elo formula using three measures:

- **log-loss**, the average of −ln(probability given to the actual result), which strongly penalises confident wrong forecasts;
- **Brier score**, the mean squared error of the probability;
- **ROC-AUC**, how well the forecast ranks wins above losses.

# 5. Results and conclusions

## Hypothesis 1: stronger players play longer games

*Table 3. OLS slope tests (HC3 standard errors) and the median-split t-test.*

| | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| $\hat\beta_1$ (moves per rating point) | 0.00927 | 0.00769 | 0.00836 |
| 95% CI for $\beta_1$ | [0.00917, 0.00938] | [0.00757, 0.00782] | [0.00812, 0.00860] |
| Extra moves per +100 rating | +0.93 | +0.77 | +0.84 |
| T (one-sided p) | 172.6 (< 10^−300^) | 118.0 (< 10^−300^) | 68.1 (< 10^−300^) |
| $R^2$ | 0.082 | 0.030 | 0.030 |
| $\hat\beta_1$ with controls (model 2) | 0.01014 | 0.00764 | 0.00837 |
| Stronger − weaker half, mean moves | +5.7 | +4.3 | +5.0 |
| Two-sample t (Cohen's d) | 135.6 (0.46) | 93.5 (0.28) | 57.7 (0.30) |

We **reject $H_0: \beta_1 = 0$** in all three modes: the test statistics are far beyond 1.645, and the two-sample t-test agrees. Adding the rating gap and time forfeits barely changes the slope. The rating gap itself shortens games (−0.26 to −0.37 moves per 100 points of difference), as expected when one player clearly outclasses the other.

The effect is real but modest. A pair rated 1000 points higher plays about 8–9 more moves, which is roughly a quarter of an average game. Rating explains only 3–8% of the variation in game length ($R^2$), so the opening, mistakes and the clock decide most of it (Figure 2). A small $R^2$ does not contradict the hypothesis: the hypothesis asks whether rating affects length, not whether rating alone predicts it.

![Figure 2. Game length against average rating (1,000 sampled games per panel) with the fitted OLS line.](../figures/fig4_h1_regression_lines.png){width=100%}

## Hypothesis 2: the Elo formula is not calibrated on Lichess

*Table 4. Logistic regression on decisive games (full sample) and test-set comparison with the Elo formula.*

| | Bullet | Blitz | Rapid |
|---|---:|---:|---:|
| Decisive games | 339,333 | 429,528 | 146,080 |
| $\hat\beta_0$ [95% CI] | 0.061 [0.054, 0.068] | 0.080 [0.074, 0.086] | 0.080 [0.069, 0.090] |
| $\hat\beta_1$ [95% CI] | 0.00378 [0.00369, 0.00387] | 0.00394 [0.00386, 0.00402] | 0.00393 [0.00380, 0.00407] |
| $\hat\beta_1$ as a share of Elo's 0.00576 | 66% | 68% | 68% |
| Wald z for $\beta_1 = 0.00576$ | −44.1 | −43.7 | −26.1 |
| Wald z for $\beta_0 = 0$ | 17.6 | 25.8 | 15.0 |
| Test log-loss: model / Elo | 0.6793 / 0.6823 | 0.6792 / 0.6819 | 0.6790 / 0.6820 |
| Test Brier: model / Elo | 0.2435 / 0.2445 | 0.2435 / 0.2446 | 0.2433 / 0.2445 |
| Test ROC-AUC (both) | 0.577 | 0.572 | 0.578 |

We **reject both $H_0: \beta_1 = 0.00576$ and $H_0: \beta_0 = 0$** in every mode: |z| ≥ 15, p < 10^−50^, and the Elo values lie far outside the confidence intervals. Keeping draws as 0.5 gives slightly smaller slopes (0.0037–0.0038), and the conclusion is the same. The one-sample z-test agrees: White scores 0.014–0.019 more than Elo predicts (Z = 15.1 to 25.8), and the higher-rated player scores 0.022–0.026 less (Z = −21.3 to −29.9); $H_0: \mu_D = 0$ is rejected in every mode.

With almost a million games, even tiny deviations would be significant, so the size of the deviation matters more than the p-value. Here the deviation is large enough to matter in practice:

- **The slope is about one third flatter than Elo's.** A rating gap is "worth" only about two thirds of what the formula assumes. A 200-point favourite in Blitz wins about 69% of decisive games (70% with White, 67% with Black), while Elo promises 76%. The underdog therefore wins about 31% instead of 24%. The largest errors, about 7–10 percentage points, occur at gaps of about ±300 (Figure 4, right).
- **White has an advantage that Elo ignores.** With equal ratings, White wins 51.5% (Bullet) to 52% (Blitz, Rapid) of decisive games. This is worth about $\hat\beta_0/\hat\beta_1 \approx$ 16–20 rating points.
- **The fitted curve forecasts unseen games better**, with lower test log-loss and Brier score in all modes. ROC-AUC is identical for both, because both curves increase with $d$ and therefore rank games in the same order. Elo identifies the favourite correctly but overstates how likely the favourite is to win.

![Figure 3. Binned win rate of White (points with 95% CIs), fitted logistic curve and the Elo curve.](../figures/fig7_h2_sigmoid_comparison.png){width=100%}

![Figure 4. Left: estimated slopes with 95% CIs against the Elo value (dashed). Right: fitted model minus Elo, in percentage points.](../figures/fig8_h2_slopes_and_calibration.png){width=100%}

## Robustness and limitations

*Table 5. Main slopes after stricter filters.*

| Subsample | OLS $\hat\beta_1$ Bullet / Blitz / Rapid | Logit $\hat\beta_1$ Bullet / Blitz / Rapid |
|---|---|---|
| Main (≥ 10 career games) | 0.00927 / 0.00769 / 0.00836 | 0.00378 / 0.00394 / 0.00393 |
| Both players ≥ 30 career games | 0.00924 / 0.00765 / 0.00830 | 0.00378 / 0.00396 / 0.00400 |
| No player rated exactly 1500 (new account) | 0.00927 / 0.00769 / 0.00836 | 0.00379 / 0.00396 / 0.00398 |

Excluding inexperienced players or fresh accounts leaves both results essentially unchanged. Newcomers and cheaters therefore do not explain the flat logistic slope.

The study has several limitations:

- *The games are not independent.* The same player appears in many games, so the standard errors may be somewhat too small. Even if the true standard errors were twice as large, every test statistic would stay far beyond the critical value (T ≥ 34 for Hypothesis 1, |z| ≥ 7.5 for Hypothesis 2), so the decisions would not change. Standard errors clustered by player are the natural next step.
- *Time window.* The games come from the first hours of 1 September 2026, not from the whole month.
- *Timing of the career counts.* The career game counts were taken from the API in November 2026, not on the day of play.
- *Lichess does not use Elo.* Lichess uses Glicko-2, which also tracks each rating's uncertainty. Its expected-score formula is flatter when ratings are uncertain. Here the Elo formula serves as a benchmark, not as the system Lichess actually runs.

## Final conclusions

1. **Hypothesis 1: we reject $H_0: \beta_1 = 0$, and the data support the hypothesis.** In all three time controls, games between stronger players are longer: about +0.8–0.9 moves per 100 rating points, robust to controls and to stricter filters. Rating is a real but small factor in game length.
2. **Hypothesis 2: we reject $H_0$ (the Elo values of $\beta_0$ and $\beta_1$), so the data do not support the hypothesis.** The rating difference clearly predicts who is more likely to win, but the textbook Elo formula overstates the favourite's chances by up to 7–10 percentage points and ignores White's first-move advantage. A logistic model fitted to the data gives better forecasts on unseen games.

Possible reasons for the flatter curve are the rating uncertainty that Glicko-2 tracks, ratings lagging behind players' current form, losses on time in fast games (Bullet has the flattest slope), and tournament "berserk", where the favourite voluntarily halves their own clock. Testing these explanations is left for future work.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Appendix

All numbers and figures are reproduced in the accompanying notebook `analysis.ipynb` (cell outputs saved).

![Figure A1. Residual diagnostics for the controlled OLS model: residuals against fitted values, histogram and normal Q-Q plot.](../figures/fig5_h1_residuals_3panel.png){width=85%}

![Figure A2. Wald test for $H_0: \beta_1 = 0.00576$: null distribution, two-sided rejection region and observed z.](../figures/fig9_h2_wald_rejection_region.png){width=70%}

# References

1. Lichess open database: standard rated games, September 2026. https://database.lichess.org/
2. Lichess API documentation. https://lichess.org/api
3. Elo, A. E. (1978). *The Rating of Chessplayers, Past and Present.* Arco.
4. Glickman, M. E. (2012). *Example of the Glicko-2 system.* http://www.glicko.net/glicko/glicko2.pdf
5. MacKinnon, J. G., & White, H. (1985). Some heteroskedasticity-consistent covariance matrix estimators with improved finite sample properties. *Journal of Econometrics*, 29(3), 305–325.
6. Hosmer, D. W., Lemeshow, S., & Sturdivant, R. X. (2013). *Applied Logistic Regression* (3rd ed.). Wiley.
7. Seabold, S., & Perktold, J. (2010). statsmodels: Econometric and statistical modeling with Python. *Proceedings of the 9th Python in Science Conference.*
