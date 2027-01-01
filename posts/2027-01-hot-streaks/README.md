# Is a hot streak real?

**Question.** A player is scoring far more than his chances are worth at halfway. Will he keep it up?

**Answer.** Usually not. The chances keep coming, but the extra goals stop.

- 34 players started a season hot, meaning they were two or more goals above their expected goals (xG) after 19 gameweeks.
- In the first half they scored 251 goals from chances worth 148.9. In the second half they scored 126 from chances worth 122.2.
- 4 of the 34 beat their xG by two or more again: Semenyo in 2025-26, and Wood, Salah and Iwobi in 2024-25.

xG is how often a shot like that goes in, from 0 to 1, added up over a player's shots.

![Hot finishers cool off](charts/hot-finishers-cool-off.png)

## Data

FPL gameweek data from [fpl-pipeline](https://github.com/TundeRockson/fpl-pipeline/releases/tag/data-2026-12-31), release
`data-2026-12-31`. Past seasons come from [vaastav/Fantasy-Premier-League](https://github.com/vaastav/Fantasy-Premier-League).

The seasons are 2023-24, 2024-25 and 2025-26. The sample is midfielders and forwards with 900+ minutes in gameweeks 1 to
19, which gives 323 player seasons. The second half counts for everyone, however little they played.

Minutes, goals and xG match the archive's `merged_gw.csv` files for all three seasons (commit
[`7ca01d3`](https://github.com/vaastav/Fantasy-Premier-League/tree/7ca01d3821a68ced454cd1f2195be40ed697629b/data)), apart
from the double counting noted below.

## Run it

```
python posts/2027-01-hot-streaks/analysis.py
```

It downloads the data, prints every number here, and rewrites `data/` and `charts/`.

## The attack

Every check is a row in [`data/checks.csv`](data/checks.csv). "Extra goals" means goals above xG, per player, in the second
half. Ranges are 95% ranges from resampling. The fair comparison is with the players who weren't hot, who averaged +0.15.

| Check | Result | Verdict |
| --- | --- | --- |
| Sample | Hot starters averaged +0.11 extra goals (-0.35 to 0.57), against +3.00 before halfway. With 600+ minutes it is +0.21, and with 1,200+ it is +0.42. Both ranges include zero. | Holds |
| How hot counts as hot | Setting the bar at 1, 1.5 or 3 goals gives +0.09, +0.08 and +0.12. | Holds |
| Each season alone | -0.42, +0.61 and +0.11, with 11 or 12 hot starters each. No season is clear of zero. | Holds, but each season is small |
| Where the season is cut | Cutting at gameweek 17, 18, 20, 22 or 25 makes no clear difference. Cutting at 13 or 15 leaves +0.79 and +0.65, ahead of the other players by 0.61 (-0.11 to 1.35) and 0.55 (0.01 to 1.09). | **Weakest point** |
| Survivors | 11 of the 34 played under 900 minutes after halfway. They are included, and averaged -0.32. Leaving them out gives +0.32 (-0.31 to 0.94). | Holds |
| Penalties | The data doesn't mark them. A penalty is worth [0.79 xG](https://aws.fbref.com/en/expected-goals-model-explained), so dropping every gameweek of 0.75 xG or more drops them all, along with other matches full of chances. Hot starters are then +0.49, against +0.17 for the others, a gap of 0.32 (-0.12 to 0.75). The carry-over from half to half is 0.02. | Holds, less firmly |
| Game state | Not testable here, because the data is per gameweek. Goals are compared with the player's own chances, so shooting more when behind doesn't create extra goals by itself. | Open |
| Regression | This is the finding. Cold starters show the mirror image: 49 goals from 101.1 xG, then 75 from 75.7. | Is the story |
| Simple baseline | To forecast the 34 players' second-half goals, repeating their scoring rate says 215 and repeating their xG rate says 128. They scored 126. | xG wins |
| Missing data that looks like zero | Every gameweek used has xG. The lowest total is 14.0. | Clear |
| Double counting | The archive's 2025-26 file lists Kroupi Jr twice in gameweeks 1 to 9 and Gannon-Doak twice in gameweek 1, and the release adds both copies. The script halves those rows. Neither player is among the 323. | Fixed |
| Already written | The general idea, yes. See below. | Adds the same-season test |

Across the 221 player seasons with 900+ minutes in both halves, extra goals have a correlation of -0.01 from one half to the
next (-0.14 to 0.12). xG per 90 has 0.83 (0.77 to 0.88).

## What this can't say

It doesn't show that finishing skill is a myth. In a simulation where players differ by about 10% in finishing, a result
this flat turns up around one time in five. Where they differ by 20%, it turns up one or two times in a hundred. So a large
skill gap that shows within a season is unlikely, and a small one could be hiding.

The data gives each player one club per season, so a mid-season move shows only the later club.

## Who is hot now

2026-27, through gameweek 18, one gameweek short of halfway. Seven players qualify. The red marker is the scoring rate their
chances point to, which is a guide for the group and not a promise about any one player.

![Who is hot now](charts/hot-now.png)

## Already written

Found by search on 31 December 2026. These were read as search summaries, not in full, so read them before drafting.

- [Analytics FC, "Are some players consistently good finishers?"](https://analyticsfc.co.uk/blog/2025/02/11/are-some-players-consistently-good-finishers/)
- [StatsBomb, "The Search for Confidence and the Hot Foot Theory"](https://blogarchive.statsbomb.com/articles/soccer/the-search-for-confidence-and-the-hot-foot-theory/)
- [Davis and Robberechts, "Biases in Expected Goals Models Confound Finishing Ability"](https://arxiv.org/abs/2401.09940)
- [Opta Analyst on whether a striker's scoring streak is legit](https://theanalyst.com/articles/expected-goals-is-your-strikers-scoring-streak-legit)

None of the summaries described following hot starters through the rest of the same season.

## For Tunde

- **Eye test.** Do Semenyo, Wood, Salah and Iwobi look like better finishers, or did they have a good year?
- **Fan check.** Iwobi is one of the four exceptions. Rashford is among the 34 for 2024-25, the season he joined Aston Villa on loan.
  Nobody on the current list plays for United.
