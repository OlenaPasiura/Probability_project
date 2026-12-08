Intermediate Report

1. Team members
Olena Pasiura, Vladyslav Tkachuk, Olha Repeta.

2. Topic
Rated online chess games on Lichess: how the strength of the players affects the length of a game, and how well the rating system predicts who wins.

3. Goal
To find out whether games between stronger players last longer, and whether the ratings of two players give a correct forecast of the game result.

4. Data
Rated Bullet, Blitz and Rapid games from the Lichess open database, September 2026.
Source: https://database.lichess.org/standard/lichess_db_standard_rated_2026-09.pgn.zst
Cleaning: we took 1,000,000 games and removed bot games, abandoned games, duplicates, games with players flagged for cheating, and games with players who had fewer than 10 career games in that time control (data from the Lichess API). 948,844 games remain.
Cleaned dataset: https://drive.google.com/drive/folders/1k_ge0YYPN94b9z98fgSsfpDB5pUDy9zA
Each row is one game. Variables: white_elo, black_elo, n_moves for Hypothesis 1; rating_diff, score_white (1 / 0.5 / 0) for Hypothesis 2; speed, time_control, termination, opening and the players' number of games for filtering and grouping.

5. Hypotheses
Hypothesis 1. Games between higher-rated players are longer (have more moves) than games between lower-rated players.
Why this is reasonable: strong players make fewer early mistakes, so their games more often reach a long endgame.
How we will test it: split the games into a higher-rated and a lower-rated group and compare the average number of moves in the two groups.

Hypothesis 2. The Elo rating system predicts results correctly: the higher-rated player wins about as often as the Elo ratings suggest.
Why this is reasonable: the Elo system was created exactly for this purpose, to estimate each player's chances from the rating difference, so over many games the forecast and the real results should match.
How we will test it: for every game, compare the real result with the result expected from the Elo ratings, and check whether the difference is close to zero on average.
