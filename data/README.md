# FIFA World Cup 2026 Snapshot – app-ready data

Cleaned CSVs for the FIFA 2026 Snapshot Streamlit app. All 104 matches and 48 teams, June 11 – July 19, 2026.

## Source and licence
- Original match reports: FIFA Training Centre post-match reports.
- Open CSV dataset: Worldcup26 by Alamyy, https://github.com/Alamyy/Worldcup26 (CC BY 4.0).
- These files are a cleaned and reshaped version of that dataset. Credit both sources when you publish.

## Files
| File | Rows | One row is | Use it for |
|---|---|---|---|
| matches.csv | 104 | a match | results, bracket, venues, dates |
| teams.csv | 48 | a team's whole tournament | standings, team comparison, final placings |
| players.csv | 1,042 | a player's whole tournament (players who appeared) | Golden Boot race, leaderboards, player explorer |
| player_match_stats.csv | 3,288 | one player in one match | match centre, form over the tournament |
| events.csv | 2,587 | a goal, card or substitution | match timelines |
| shots.csv | 2,571 | a shot | shot maps by body part and delivery type, shot accuracy |
| passing_network.csv | 52,072 | passes from one player to a team-mate in a match | passing-network chart |

Join keys: `match_id`, `team_id`, `player_id`, `appearance_id`.

## Cleaning applied
1. Dates converted from text ("14 July 2026") to real dates (YYYY-MM-DD).
2. Typographic ligatures fixed: "Semi-ﬁnal" became "Semi-final", and the same in player names.
3. Player names tidied: "Lionel MESSI" became "Lionel Messi".
4. Percentages converted from text ("88%") to numbers (88).
5. Source bug fixed: in match 47 (Portugal 5-0 Uzbekistan), Uzbekistan's players carried Ghana's code GHA. They now carry UZB.
6. Shot outcomes grouped: the source has 98 raw labels, some with player names mixed in. `outcome_group` holds Goal, Saved, Blocked, Off target or Other; the raw label is kept in `outcome_raw`.
7. Goals are counted from `events.csv` (294 goals plus 14 own goals = 308), not from shots.
8. Added fields: stage and stage order, winner (penalties included), result text, total goals, team W/D/L and final placing, and player totals with pass completion and distance per match.

## Notes and limits
- `goals` in players.csv excludes own goals and penalty-shootout kicks.
- Minutes played are not in the source, so per-90 stats are not included.
- `pass_completion_pct` is blank for players who attempted no passes.
- `matches.csv` has no "after extra time" flag. The final (Spain 1-0 Argentina) was won in extra time.
