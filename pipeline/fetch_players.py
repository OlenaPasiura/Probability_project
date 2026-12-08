"""
Дані про гравців з публічного API Lichess: кількість партій за весь час у кожному режимі,
рейтинг і його невизначеність (RD) на сьогодні, дата створення акаунта, чи акаунт закрито
або позначено за порушення правил (tosViolation).

    python3 fetch_players.py data/games_full.csv data/players.csv [--limit N]

POST https://lichess.org/api/users приймає до 300 ніків за запит. Запити йдуть по одному;
між запитами пауза 5 с; на 429 (забагато запитів) чекаємо 10 хв, далі по 5 хв. Можна перервати й перезапустити:
вже отримані ніки пропускаються.

Важливо: це стан акаунтів на момент запиту (листопад 2026), а не на 1 вересня 2026.
"""

import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request

URL = "https://lichess.org/api/users"
BATCH = 300
PAUSE = 5                                  # с між запитами, щоб не впиратися в ліміт
BACKOFF = [600, 300]                       # с: після 429 спершу 10 хв, далі по 5 хв (блок Lichess ~7–22 хв)
SPEEDS = ["bullet", "blitz", "rapid"]
FIELDS = (["username", "found", "created_at", "disabled", "tos_violation"]
          + [f"{s}_{k}" for s in SPEEDS for k in ("games", "rating", "rd", "prov")])


def players_from_csv(path):
    names = set()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            names.add(row["white"])
            names.add(row["black"])
    return sorted(names)


def fetch(batch):
    req = urllib.request.Request(URL, data=",".join(batch).encode(), method="POST",
                                 headers={"Content-Type": "text/plain", "Accept": "application/json",
                                          "User-Agent": "student-stats-project"})
    waits = iter(BACKOFF)
    while True:
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Повтори щохвилини продовжували блокування на всю ніч → чекаємо щоразу довше.
                wait = next(waits, BACKOFF[-1])
                print(f"429: чекаю {wait // 60} хв", file=sys.stderr, flush=True)
                time.sleep(wait)
                continue
            raise
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"мережа: {e}; повтор через 10 с", file=sys.stderr)
            time.sleep(10)


def to_row(u):
    row = {"username": u["username"], "found": 1,
           "created_at": time.strftime("%Y-%m-%d", time.gmtime(u.get("createdAt", 0) / 1000)) if u.get("createdAt") else "",
           "disabled": int(bool(u.get("disabled"))), "tos_violation": int(bool(u.get("tosViolation")))}
    perfs = u.get("perfs", {})
    for s in SPEEDS:
        p = perfs.get(s, {})
        row[f"{s}_games"] = p.get("games", 0)
        row[f"{s}_rating"] = p.get("rating", "")
        row[f"{s}_rd"] = p.get("rd", "")
        row[f"{s}_prov"] = int(bool(p.get("prov")))
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("games_csv")
    ap.add_argument("out_csv")
    ap.add_argument("--limit", type=int, default=0, help="лише перші N ніків (для тесту)")
    args = ap.parse_args()

    names = players_from_csv(args.games_csv)
    if args.limit:
        names = names[:args.limit]
    done = set()
    if os.path.exists(args.out_csv):
        with open(args.out_csv, newline="", encoding="utf-8") as f:
            done = {r["username"].lower() for r in csv.DictReader(f)}
    todo = [n for n in names if n.lower() not in done]
    print(f"Гравців: {len(names):,}, вже є: {len(done):,}, залишилось: {len(todo):,}", file=sys.stderr)

    new_file = not os.path.exists(args.out_csv)
    t0 = time.time()
    with open(args.out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            w.writeheader()
        for i in range(0, len(todo), BATCH):
            batch = todo[i:i + BATCH]
            got = {u["id"]: u for u in fetch(batch)}
            for n in batch:
                u = got.get(n.lower())
                w.writerow(to_row(u) if u else {"username": n, "found": 0})
            f.flush()
            k = i + len(batch)
            print(f"{k:,}/{len(todo):,}  ({time.time() - t0:,.0f} с)", file=sys.stderr, flush=True)
            time.sleep(PAUSE)


if __name__ == "__main__":
    main()
