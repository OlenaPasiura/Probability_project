"""
Перевірка якості відфільтрованих даних Lichess (етап 3 у плані проєкту).

    python3 check_data.py data/games_full.csv

Друкує: пропуски, дублікати, дивні значення, розподіли рейтингів і результатів
за режимами часу, частку нічиїх, перевагу білих, ознаки новачків
і грубе порівняння фактичних очок з формулою Ело.
"""

import sys

import numpy as np
import pandas as pd

path = sys.argv[1] if len(sys.argv) > 1 else "data/games_full.csv"
d = pd.read_csv(path)
pd.set_option("display.width", 140)


def section(title):
    print(f"\n===== {title} =====")


section("Обсяг і пропуски")
print(f"Рядків: {len(d):,}, колонок: {d.shape[1]}")
print("Пропуски:", d.isna().sum().sum())
print("Дати:", d.date.min(), "-", d.date.max())

section("Дублікати")
key = ["white", "black", "time_control", "white_elo", "black_elo", "result", "n_moves", "opening"]
print("Повних дублікатів рядків:", d.duplicated().sum())
print("Дублікатів за ключем партії:", d.duplicated(key).sum())
print("Партій, де гравець грає сам із собою:", (d.white == d.black).sum())

section("Логічні перевірки")
print("rating_diff != white_elo - black_elo:", (d.rating_diff != d.white_elo - d.black_elo).sum())
bad = ~d.result.map({"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}).eq(d.score_white)
print("score_white не відповідає result:", bad.sum())
print("Рейтинги поза [400, 3500]:", ((d[["white_elo", "black_elo"]] < 400) | (d[["white_elo", "black_elo"]] > 3500)).any(axis=1).sum())
print("Ходів > 300:", (d.n_moves > 300).sum())

section("Режими часу")
print(d.speed.value_counts())
print("\nНайчастіші контролі часу:")
print(d.time_control.value_counts().head(10))

section("Як закінчились партії (%)")
print(pd.crosstab(d.termination, d.speed, normalize="columns").mul(100).round(2))

section("Результати за режимами (%)")
print(pd.crosstab(d.speed, d.result, normalize="index").mul(100).round(2))

section("Перевага білих: середнє score_white (нічия = 0.5)")
g = d.groupby("speed").score_white
summ = pd.DataFrame({"n": g.size(), "mean": g.mean(), "sd": g.std()})
summ["se"] = summ.sd / np.sqrt(summ.n)
summ["ci_low"] = summ["mean"] - 1.96 * summ.se
summ["ci_high"] = summ["mean"] + 1.96 * summ.se
print(summ.round(4))

section("Рейтинги (обидва кольори разом)")
elo = pd.concat([d[["speed", "white_elo"]].rename(columns={"white_elo": "elo"}),
                 d[["speed", "black_elo"]].rename(columns={"black_elo": "elo"})])
desc = elo.groupby("speed").elo.agg(["mean", "std", "min", "median", "max", "skew"])
desc["kurt_excess"] = elo.groupby("speed").elo.apply(lambda x: x.kurt())
print(desc.round(2))

section("Різниця рейтингів")
print(d.groupby("speed").rating_diff.describe(percentiles=[.01, .05, .5, .95, .99]).round(1))
for t in (200, 400):
    print(f"|rating_diff| > {t}: {(d.rating_diff.abs() > t).mean():.2%}")

section("Кількість ходів")
print(d.groupby("speed").n_moves.describe().round(1))

section("Ознаки новачків")
print("Партій за файл на гравця (white_games), квантилі:")
print(d.white_games.quantile([.1, .25, .5, .75, .9, .99]))
r1500 = (d.white_elo == 1500) | (d.black_elo == 1500)
print(f"Партій, де хтось має рейтинг рівно 1500 (стартовий): {r1500.sum():,} ({r1500.mean():.2%})")
near = elo.elo.between(1480, 1520)
print("Рейтинги 1495..1505 по одиницях (пік на 1500 = нові акаунти):")
print(elo.elo[elo.elo.between(1495, 1505)].value_counts().sort_index())

section("Наявність оцінок Stockfish")
print(f"has_eval = 1: {d.has_eval.mean():.2%}")

section("Фактичні очки білих vs формула Ело (по бінах rating_diff)")
bins = [-2000, -400, -300, -200, -100, -50, 0, 50, 100, 200, 300, 400, 2000]
d["bin"] = pd.cut(d.rating_diff, bins)
tab = d.groupby(["speed", "bin"], observed=True).agg(
    n=("score_white", "size"),
    actual=("score_white", "mean"),
    mean_diff=("rating_diff", "mean"))
tab["elo_pred"] = 1 / (1 + 10 ** (-tab.mean_diff / 400))
tab["actual-pred"] = tab.actual - tab.elo_pred
print(tab.round(3))
