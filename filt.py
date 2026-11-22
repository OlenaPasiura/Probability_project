"""
Фільтрація місячної бази партій Lichess (.pgn.zst) у компактні CSV для аналізу в R.

Читає файл потоково (нічого не розпаковує на диск і не тримає весь файл у пам'яті),
бере лише заголовки партій і кількість ходів, застосовує фільтри і зберігає:
  1) <out>_full.csv   - усі партії, що пройшли фільтри (для logit / частини 3)
  2) <out>_sample.csv - випадкова вибірка з них (для аналітиків, легкий файл)

Без встановлення Python-бібліотек (Ubuntu): розпакування робить системна утиліта zstd
    sudo apt install zstd
    zstdcat lichess_db_standard_rated_2017-01.pgn.zst | python3 lichess_filter.py - --out games

Або з бібліотекою (у віртуальному середовищі):
    pip install zstandard

Спершу перевірте на маленькому шматку:
    python lichess_filter.py lichess_db_standard_rated_2017-01.pgn.zst --out games --max-games 200000

Потім повний запуск (може тривати 1-2 години):
    python lichess_filter.py lichess_db_standard_rated_2017-01.pgn.zst --out games

Усі фільтри налаштовуються параметрами, див. python lichess_filter.py --help
"""

import argparse
import csv
import io
import os
import random
import re
import sys
import time
from collections import Counter

SPEEDS = ("UltraBullet", "Bullet", "Blitz", "Rapid", "Classical", "Correspondence")
RESULT_SCORE = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}
HEADER_RE = re.compile(r'^\[(\w+) "(.*)"\]\s*$')
MOVE_NO_RE = re.compile(r"(\d+)\.\s")

FIELDS = [
    "date", "speed", "time_control", "white", "black",
    "white_elo", "black_elo", "rating_diff", "result", "score_white",
    "eco", "opening", "termination", "n_moves", "has_eval",
]


def open_text(path):
    """Відкриває .pgn.zst (потокова розпаковка), звичайний .pgn або stdin ("-")."""
    if path == "-":  # наприклад: zstdcat файл.pgn.zst | python3 lichess_filter.py - --out games
        return io.TextIOWrapper(sys.stdin.buffer, encoding="utf-8", errors="replace")
    if path.endswith(".zst"):
        try:
            import zstandard
        except ImportError:
            sys.exit("Потрібна бібліотека zstandard: pip install zstandard")
        fh = open(path, "rb")
        reader = zstandard.ZstdDecompressor().stream_reader(fh)
        return io.TextIOWrapper(reader, encoding="utf-8", errors="replace")
    return open(path, encoding="utf-8", errors="replace")


def iter_games(f):
    """Повертає (заголовки, текст ходів) для кожної партії."""
    headers, moves = {}, []
    for line in f:
        if line.startswith("["):
            if moves:  # почалась нова партія, а попередня ще не віддана
                yield headers, " ".join(moves)
                headers, moves = {}, []
            m = HEADER_RE.match(line)
            if m:
                headers[m.group(1)] = m.group(2)
        elif line.strip():
            moves.append(line.strip())
        elif moves:  # порожній рядок після ходів = кінець партії
            yield headers, " ".join(moves)
            headers, moves = {}, []
    if headers:
        yield headers, " ".join(moves)


def speed_of(event):
    for s in SPEEDS:
        if s.lower() in event.lower():
            return s
    return ""


def parse_game(h, moves, args):
    """Повертає рядок для CSV або None, якщо партія не проходить фільтри."""
    event = h.get("Event", "")
    if args.rated_only and not event.startswith("Rated"):
        return None
    speed = speed_of(event)
    if args.speeds and speed not in args.speeds:
        return None
    if args.no_bots and "BOT" in (h.get("WhiteTitle", ""), h.get("BlackTitle", "")):
        return None
    result = h.get("Result", "*")
    if result not in RESULT_SCORE:
        return None
    termination = h.get("Termination", "")
    if termination in ("Abandoned", "Rules infraction", "Unterminated"):
        return None
    try:
        we, be = int(h["WhiteElo"]), int(h["BlackElo"])
    except (KeyError, ValueError):  # рейтинг "?" або відсутній
        return None
    nums = MOVE_NO_RE.findall(moves)
    n_moves = int(nums[-1]) if nums else 0
    if n_moves < args.min_moves:
        return None
    return {
        "date": h.get("UTCDate", h.get("Date", "")),
        "speed": speed,
        "time_control": h.get("TimeControl", ""),
        "white": h.get("White", ""),
        "black": h.get("Black", ""),
        "white_elo": we,
        "black_elo": be,
        "rating_diff": we - be,
        "result": result,
        "score_white": RESULT_SCORE[result],
        "eco": h.get("ECO", ""),
        "opening": h.get("Opening", ""),
        "termination": termination,
        "n_moves": n_moves,
        "has_eval": int("[%eval" in moves),
    }


def main():
    p = argparse.ArgumentParser(description="Фільтр бази партій Lichess у CSV")
    p.add_argument("input", help="файл .pgn.zst або .pgn")
    p.add_argument("--out", default="games", help="префікс вихідних файлів")
    p.add_argument("--max-games", type=int, default=0,
                   help="прочитати лише перші N партій (для тесту); 0 = усі")
    p.add_argument("--limit", type=int, default=0,
                   help="зупинитись, коли після фільтрів набереться N партій; 0 = без ліміту")
    p.add_argument("--split-speeds", action=argparse.BooleanOptionalAction, default=True,
                   help="додатково зберегти окремий файл на кожен режим: <out>_Blitz.csv тощо")
    p.add_argument("--speeds", nargs="*", default=["Bullet", "Blitz", "Rapid", "Classical"],
                   help="які контролі часу лишити (за замовчуванням без UltraBullet і Correspondence)")
    p.add_argument("--rated-only", action=argparse.BooleanOptionalAction, default=True,
                   help="лише рейтингові партії (вимкнути: --no-rated-only)")
    p.add_argument("--no-bots", action=argparse.BooleanOptionalAction, default=True,
                   help="прибрати партії з ботами")
    p.add_argument("--min-moves", type=int, default=3,
                   help="мінімум ходів (відсікає покинуті на старті партії)")
    p.add_argument("--min-games", type=int, default=0,
                   help="лишити партії, де ОБИДВА гравці зіграли щонайменше N партій у файлі; "
                        "0 = не фільтрувати, лише додати колонки з кількістю")
    p.add_argument("--sample-frac", type=float, default=0.05,
                   help="частка партій у випадковій вибірці (0.05 = 5%%)")
    p.add_argument("--seed", type=int, default=42, help="seed для відтворюваної вибірки")
    args = p.parse_args()

    tmp_path = f"{args.out}_pass1.tmp.csv"
    full_path = f"{args.out}_full.csv"
    sample_path = f"{args.out}_sample.csv"

    # ---------- Прохід 1: потокове читання і фільтри
    t0 = time.time()
    games_per_player = Counter()
    read = kept = 0
    with open_text(args.input) as f, open(tmp_path, "w", newline="", encoding="utf-8") as out:
        w = csv.DictWriter(out, fieldnames=FIELDS)
        w.writeheader()
        for h, moves in iter_games(f):
            read += 1
            row = parse_game(h, moves, args)
            if row:
                w.writerow(row)
                kept += 1
                games_per_player[row["white"]] += 1
                games_per_player[row["black"]] += 1
            if read % 1_000_000 == 0:
                print(f"  прочитано {read:,}, лишилось {kept:,}, {time.time() - t0:,.0f} с", flush=True)
            if args.max_games and read >= args.max_games:
                break
            if args.limit and kept >= args.limit:
                break
    print(f"Прохід 1: прочитано {read:,} партій, після фільтрів {kept:,} "
          f"({time.time() - t0:,.0f} с). Гравців: {len(games_per_player):,}")

    # ---------- Прохід 2: кількість партій на гравця, фільтр новачків, вибірка
    rng = random.Random(args.seed)
    n_full = n_sample = 0
    out_fields = FIELDS + ["white_games", "black_games"]
    with open(tmp_path, newline="", encoding="utf-8") as src, \
         open(full_path, "w", newline="", encoding="utf-8") as full, \
         open(sample_path, "w", newline="", encoding="utf-8") as samp:
        r = csv.DictReader(src)
        wf = csv.DictWriter(full, fieldnames=out_fields)
        ws = csv.DictWriter(samp, fieldnames=out_fields)
        wf.writeheader()
        ws.writeheader()
        speed_files, speed_writers = {}, {}
        n_speed = Counter()
        for row in r:
            row["white_games"] = games_per_player[row["white"]]
            row["black_games"] = games_per_player[row["black"]]
            if args.min_games and min(row["white_games"], row["black_games"]) < args.min_games:
                continue
            wf.writerow(row)
            n_full += 1
            if args.split_speeds:
                sp = row["speed"]
                if sp not in speed_writers:
                    speed_files[sp] = open(f"{args.out}_{sp}.csv", "w", newline="", encoding="utf-8")
                    speed_writers[sp] = csv.DictWriter(speed_files[sp], fieldnames=out_fields)
                    speed_writers[sp].writeheader()
                speed_writers[sp].writerow(row)
                n_speed[sp] += 1
            if rng.random() < args.sample_frac:
                ws.writerow(row)
                n_sample += 1
        for fh in speed_files.values():
            fh.close()
    os.remove(tmp_path)

    print(f"Готово за {time.time() - t0:,.0f} с")
    print(f"  {full_path}: {n_full:,} партій")
    print(f"  {sample_path}: {n_sample:,} партій ({args.sample_frac:.0%} випадкова вибірка)")
    for sp, n in n_speed.most_common():
        print(f"  {args.out}_{sp}.csv: {n:,} партій")


if __name__ == "__main__":
    main()
