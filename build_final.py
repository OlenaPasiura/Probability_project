"""
Фінальний датасет для команди: games_full.csv + players.csv (Lichess API) → data/final/.

    python3 build_final.py [--min-games 10]

Що робить:
  1. Прибирає повні дублікати рядків.
  2. Додає до кожної партії дані гравців з API (у режимі цієї партії):
       white_career_games / black_career_games — партій за весь час (стан на листопад 2026),
       white_tos / black_tos — акаунт позначено за порушення правил (читер),
       white_found / black_found — акаунт ще існує (0 = видалено/закрито й API його не повертає).
  3. Фільтр: обидва гравці знайдені, жоден не tosViolation, в обох ≥ min-games партій у режимі.
  4. Пише окремий .csv.gz на режим + звіт про те, скільки партій відкинув кожен крок.

Колонки white_games/black_games (партії у нашому файлі) лишаються, але для порогу
новачків використовуємо *_career_games. Пороги 20/30 команда може застосувати сама
до цих колонок (перевірка стійкості).
"""

import argparse
import os

import pandas as pd

SPEEDS = ["Bullet", "Blitz", "Rapid"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", default="data/games_full.csv")
    ap.add_argument("--players", default="data/players.csv")
    ap.add_argument("--out", default="data/final")
    ap.add_argument("--min-games", type=int, default=10)
    args = ap.parse_args()

    g = pd.read_csv(args.games)
    p = pd.read_csv(args.players)
    p["key"] = p["username"].str.lower()
    p = p.drop_duplicates("key").set_index("key")

    log = [("усього партій", len(g))]
    g = g.drop_duplicates()
    log.append(("після видалення дублікатів", len(g)))

    for side in ("white", "black"):
        k = g[side].str.lower()
        g[f"{side}_found"] = k.map(p["found"]).fillna(0).astype(int)
        g[f"{side}_tos"] = k.map(p["tos_violation"]).fillna(0).astype(int)
        games = pd.Series(0, index=g.index)
        for s in SPEEDS:
            m = g["speed"] == s
            games[m] = k[m].map(p[f"{s.lower()}_games"])
        g[f"{side}_career_games"] = games.fillna(0).astype(int)

    g = g[(g.white_found == 1) & (g.black_found == 1)]
    log.append(("обидва акаунти існують", len(g)))
    g = g[(g.white_tos == 0) & (g.black_tos == 0)]
    log.append(("без читерів (tosViolation)", len(g)))
    g = g[(g.white_career_games >= args.min_games) & (g.black_career_games >= args.min_games)]
    log.append((f"обидва ≥ {args.min_games} партій у режимі за весь час", len(g)))

    g = g.drop(columns=["white_found", "black_found", "white_tos", "black_tos"])
    os.makedirs(args.out, exist_ok=True)
    lines = [f"{name:<45} {n:>9,}" for name, n in log]
    for s in SPEEDS:
        part = g[g.speed == s]
        part.to_csv(f"{args.out}/games_{s}.csv.gz", index=False)
        lines.append(f"  {s:<43} {len(part):>9,}")
        for t in (20, 30):
            n = ((part.white_career_games >= t) & (part.black_career_games >= t)).sum()
            lines.append(f"    з порогом ≥ {t:<30} {n:>9,}")
    report = "\n".join(lines)
    with open(f"{args.out}/filters.txt", "w", encoding="utf-8") as f:
        f.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
