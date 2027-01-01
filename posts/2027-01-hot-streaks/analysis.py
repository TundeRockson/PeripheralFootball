"""Do players who finish brilliantly before halfway keep it up? Rebuilds every number and chart."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from shared import sources, style

TAG = "data-2026-12-31"
SEASONS = ["2023-24", "2024-25", "2025-26"]
NOW = "2026-27"
HALF = 19
MINUTES = 900
HOT = 2.0
SOURCE = "FPL via fpl-pipeline"
KEYS = ["season", "player_code", "web_name", "position_id"]

rng = np.random.default_rng(2027)


def halves(rows, split=HALF):
    """One row per player season: minutes, goals, xG and goals above xG (over) in each half."""
    half = np.where(rows.gameweek <= split, 1, 2)
    table = rows.groupby(KEYS + [pd.Series(half, rows.index, name="half")])[
        ["minutes", "goals", "expected_goals"]].sum().unstack("half")
    table.columns = [f"{'xg' if a == 'expected_goals' else a}{h}" for a, h in table.columns]
    # A season that hasn't reached its second half still gets the columns.
    table = table.reindex(columns=[f"{c}{h}" for c in ("minutes", "goals", "xg") for h in (1, 2)])
    table = table.fillna(0).reset_index()
    for h in (1, 2):
        table[f"over{h}"] = table[f"goals{h}"] - table[f"xg{h}"]
        played = table[f"minutes{h}"].where(table[f"minutes{h}"] > 0)
        table[f"xg90_{h}"] = table[f"xg{h}"] / played * 90
        table[f"goals90_{h}"] = table[f"goals{h}"] / played * 90
    return table


def hot(table, minutes=MINUTES, over=HOT):
    return table[(table.minutes1 >= minutes) & (table.over1 >= over)]


def interval(values, n=10000):
    """95% range for an average, by resampling."""
    draws = rng.choice(np.asarray(values), (n, len(values))).mean(axis=1)
    return np.percentile(draws, [2.5, 97.5])


def corr_interval(t, a, b, n=2000):
    """Resamples whole players, because one player can appear in three seasons."""
    groups = [np.flatnonzero(t.player_code == p) for p in t.player_code.unique()]
    x, y, out = t[a].to_numpy(), t[b].to_numpy(), []
    for _ in range(n):
        i = np.concatenate([groups[j] for j in rng.integers(len(groups), size=len(groups))])
        out.append(np.corrcoef(x[i], y[i])[0, 1])
    return np.percentile(out, [2.5, 97.5])


def describe(name, t, others=None):
    """One line per check. others = everyone who met the same rules but wasn't in the group."""
    low, high = interval(t.over2)
    gap = {}
    if others is not None:
        a, b = t.over2.to_numpy(), others.over2.to_numpy()
        draws = (rng.choice(a, (10000, len(a))).mean(axis=1) - rng.choice(b, (10000, len(b))).mean(axis=1))
        gap = {"others_second": round(b.mean(), 2), "gap": round(a.mean() - b.mean(), 2),
               "gap_low": round(np.percentile(draws, 2.5), 2), "gap_high": round(np.percentile(draws, 97.5), 2)}
    return {
        "check": name, "hot_starts": len(t),
        "goals_first": int(t.goals1.sum()), "xg_first": round(t.xg1.sum(), 1),
        "goals_second": int(t.goals2.sum()), "xg_second": round(t.xg2.sum(), 1),
        "avg_over_first": round(t.over1.mean(), 2), "avg_over_second": round(t.over2.mean(), 2),
        "low": round(low, 2), "high": round(high, 2), **gap,
    }


def check(name, t, minutes=MINUTES, over=HOT):
    """Compare hot starters in t with the players in t who weren't hot."""
    pool = t[t.minutes1 >= minutes]
    return describe(name, pool[pool.over1 >= over], pool[pool.over1 < over])


raw = sources.player_gameweeks(TAG)
# The archive lists two players twice in some early 2025-26 gameweeks, so the release counts those
# matches double. Real double gameweeks involve whole teams, so a lone player with two is the error.
twice = raw.fixtures == 2
lone = twice & (twice.groupby([raw.season, raw.gameweek]).transform("sum") < 10) & raw.season.isin(SEASONS)
for c in ("minutes", "goals", "expected_goals"):
    raw[c] = raw[c].astype(float).mask(lone, raw[c] / 2).astype(raw[c].dtype)
print("double-counted rows halved:", raw[lone].groupby("web_name").size().to_dict())
everyone = raw[raw.season.isin(SEASONS + [NOW])]
past = everyone[everyone.season.isin(SEASONS) & everyone.position_id.isin([3, 4])]
now = everyone[(everyone.season == NOW) & everyone.position_id.isin([3, 4])]

# Missing xG reads as zero in this source, so every gameweek has to have some.
weekly = everyone.groupby(["season", "gameweek"]).expected_goals.sum()
assert (weekly > 5).all(), "a gameweek has no xG"
assert not everyone.duplicated(["season", "gameweek", "player_code"]).any()
print("xG present in all", len(weekly), "gameweeks; lowest total", round(weekly.min(), 1))

table = halves(past)
start = table[table.minutes1 >= MINUTES]
group = hot(table)
both = table[(table.minutes1 >= MINUTES) & (table.minutes2 >= MINUTES)]

print("\nMAIN RESULT")
print(f"{len(start)} player seasons with {MINUTES}+ first-half minutes, {len(group)} hot starts, "
      f"{group.player_code.nunique()} players")
print(pd.Series(describe("main", group)).to_string())
print("per 90, first then second half: goals %.3f %.3f, xG %.3f %.3f" % tuple(
    group[f"{k}{h}"].sum() / group[f"minutes{h}"].sum() * 90 for k in ("goals", "xg") for h in (1, 2)))
rest = start[start.over1 < HOT]
print(f"beat xG by 2+ in the second half: {(group.over2 >= HOT).sum()} of {len(group)} hot starters, "
      f"{(rest.over2 >= HOT).sum()} of {len(rest)} others")
print("the hot starters who did:", ", ".join(
    f"{r.web_name} {r.season}" for r in group[group.over2 >= HOT].itertuples()))
print(f"finished at or below xG in the second half: {(group.over2 <= 0).sum()} of {len(group)}")
print("average over/under, second half, everyone else:", round(rest.over2.mean(), 2))

print("\nCARRY-OVER, first half to second half")
print(f"n = {len(both)} player seasons, {both.player_code.nunique()} players")
carry = {}
for label, a, b in [("goals above xG", "over1", "over2"), ("xG per 90", "xg90_1", "xg90_2"),
                    ("goals per 90", "goals90_1", "goals90_2"), ("xG per 90 to goals per 90", "xg90_1", "goals90_2")]:
    low, high = corr_interval(both, a, b)
    carry[label] = both[a].corr(both[b])
    print(f"{label}: {carry[label]:.2f} ({low:.2f} to {high:.2f})")

print("\nATTACKS")
checks = [check("main", table)]
checks += [check(f"season {s}", table[table.season == s]) for s in SEASONS]
checks += [check(f"{m}+ first-half minutes", table, minutes=m) for m in (600, 1200)]
checks += [check(f"beat xG by {o}+", table, over=o) for o in (1, 1.5, 3)]
checks += [check(f"split after gameweek {g}", halves(past, g)) for g in (13, 15, 17, 18, 20, 22, 25)]
checks += [check("900+ minutes in both halves", both),
           describe("under 900 second-half minutes", group[group.minutes2 < MINUTES]),
           check("forwards", table[table.position_id == 4]),
           check("midfielders", table[table.position_id == 3])]
# A penalty is worth 0.79 xG, so no gameweek under 0.75 xG can hold one. Picking on xG, not
# goals, keeps the test fair. It also throws out open-play matches with big chances.
no_pens = past[past.expected_goals < 0.75]
checks.append(check("no gameweek that could hold a penalty", halves(no_pens)))
cold = start[start.over1 <= -HOT]
checks.append(describe("mirror image: cold starters", cold))
checks = pd.DataFrame(checks)
print(checks.to_string(index=False))
np_both = halves(no_pens)
np_both = np_both[(np_both.minutes1 >= MINUTES) & (np_both.minutes2 >= MINUTES)]
print(f"carry-over without possible penalty gameweeks: {np_both.over1.corr(np_both.over2):.2f}, n = {len(np_both)}")

print("\nSUPPORTING FINDING: among players scoring a lot, who keeps scoring?")
GOALS = 5


def rate(t, what, h):
    return t[f"{what}{h}"].sum() / t[f"minutes{h}"].sum() * 90


def compare(name, t, minutes=MINUTES, goals=GOALS, over=HOT):
    """Goals per 90 for big scorers, split by whether they were beating their xG by halfway."""
    t = t[(t.minutes1 >= minutes) & (t.goals1 >= goals)]
    above, rest = t[t.over1 >= over], t[t.over1 < over]
    drops = []
    for _ in range(4000):
        a, b = (g.iloc[rng.integers(len(g), size=len(g))] for g in (above, rest))
        drops.append((rate(a, "goals", 1) - rate(a, "goals", 2)) - (rate(b, "goals", 1) - rate(b, "goals", 2)))
    row = {"check": name}
    for label, g in (("above", above), ("rest", rest)):
        row |= {f"{label}_n": len(g), f"{label}_goals90_first": round(rate(g, "goals", 1), 2),
                f"{label}_xg90_first": round(rate(g, "xg", 1), 2), f"{label}_goals90_second": round(rate(g, "goals", 2), 2)}
    extra = (rate(above, "goals", 1) - rate(above, "goals", 2)) - (rate(rest, "goals", 1) - rate(rest, "goals", 2))
    return row | {"extra_drop": round(extra, 2), "low": round(np.percentile(drops, 2.5), 2),
                  "high": round(np.percentile(drops, 97.5), 2)}


scorers = [compare("main", table)]
scorers += [compare(f"season {s}", table[table.season == s]) for s in SEASONS]
scorers += [compare(f"{g}+ goals", table, goals=g) for g in (4, 6, 7, 8, 9)]
scorers += [compare(f"{m}+ first-half minutes", table, minutes=m) for m in (600, 1200)]
scorers += [compare(f"beat xG by {o}+", table, over=o) for o in (1, 1.5, 3)]
scorers += [compare(f"split after gameweek {g}", halves(past, g)) for g in (15, 17, 20, 22)]
scorers += [compare("rest within 2 goals of their xG", table[table.over1 > -HOT]),
            compare("no gameweek that could hold a penalty", halves(no_pens))]
scorers = pd.DataFrame(scorers)
print(scorers.to_string(index=False))

print("\nOTHER QUESTIONS FROM THE WALKTHROUGH")
short = table[(table.minutes1 < MINUTES) & (table.over1 >= HOT)]
print(f"left out by the minutes rule: {len(short)}, {short.goals2.sum()} goals from {short.xg2.sum():.1f} xG after halfway")
defenders = halves(everyone[everyone.season.isin(SEASONS) & (everyone.position_id == 2)])
backs = hot(defenders)
print(f"defenders who would qualify: {len(backs)} of {(defenders.minutes1 >= MINUTES).sum()}:", ", ".join(backs.web_name))
runs = []
for _, t in past[past.minutes >= 45].sort_values("gameweek").groupby(["season", "player_code"]):
    g, x = t.goals.to_numpy(), t.expected_goals.to_numpy()
    runs += [(g[i - 5:i].sum(), x[i - 5:i].sum(), g[i:i + 5].sum(), x[i:i + 5].sum()) for i in range(5, len(t) - 4, 10)]
runs = pd.DataFrame(runs, columns=["goals1", "xg1", "goals2", "xg2"])
five = runs[runs.goals1 - runs.xg1 >= HOT]
print(f"five-gameweek runs 2+ above xG: {len(five)} of {len(runs)}, {five.goals1.sum()} goals from {five.xg1.sum():.1f} xG, "
      f"then {five.goals2.sum()} from {five.xg2.sum():.1f} in the next five")

# Semenyo joined Manchester City on 9 January 2026. His first league match for them was in gameweek 22.
semenyo = past[(past.web_name == "Semenyo") & (past.season == "2025-26")]
for club, t in (("Bournemouth", semenyo[semenyo.gameweek < 22]), ("Man City", semenyo[semenyo.gameweek >= 22])):
    print(f"Semenyo at {club}: {t.goals.sum()} goals, {t.expected_goals.sum():.2f} xG, {t.minutes.sum()} minutes, "
          f"xG per 90 {t.expected_goals.sum() / t.minutes.sum() * 90:.2f}")

# The release has one club per season, so the club for each match comes from the archive's fixtures.
games = sources.vaastav("2025-26", "gws/merged_gw.csv")
fixtures = sources.vaastav("2025-26", "fixtures.csv").set_index("id")
clubs = sources.vaastav("2025-26", "teams.csv").set_index("id")["name"]
home, away = (clubs.reindex(fixtures.loc[games.fixture, c]).to_numpy() for c in ("team_h", "team_a"))
games["club"] = np.where(games.was_home, home, away)
his = games[(games.name == "Antoine Semenyo") & (games.minutes > 0)]
for club, t in his.groupby("club", sort=False):
    side = games[(games.club == club) & games.fixture.isin(t.fixture)].expected_goals.sum()
    print(f"{club}, {len(t)} matches he played: {side / len(t):.2f} xG a match, his share {t.expected_goals.sum() / side:.0%}")

print("\nHOW QUICKLY IT STOPS, the overperformers together")
theirs = raw.merge(group[["season", "player_code"]], on=["season", "player_code"])
for a, b in [(1, 5), (6, 10), (11, 15), (16, 19), (20, 24), (25, 29), (30, 34), (35, 38)]:
    t = theirs[theirs.gameweek.between(a, b)]
    print(f"gameweeks {a} to {b}: {t.goals.sum()} goals from {t.expected_goals.sum():.1f} xG")

print("\nTHE FOUR WHO KEPT IT UP, every gameweek with xG")
with_xg = raw[(raw.season > "2022-23") | ((raw.season == "2022-23") & (raw.gameweek >= 16))]
for r in group[group.over2 >= HOT].itertuples():
    t = with_xg[with_xg.player_code == r.player_code]
    by = (t.groupby("season").goals.sum() - t.groupby("season").expected_goals.sum()).round(1)
    print(f"{r.web_name}: {t.goals.sum()} goals, {t.expected_goals.sum():.1f} xG; above xG by season {by.to_dict()}")

# Complete seasons only. 2022-23 has xG from gameweek 16 and this season isn't finished, so neither counts as a season here.
print(f"\nIS SEMENYO DIFFERENT? Midfielders and forwards, {SEASONS[0]} to {SEASONS[-1]}")
by_season = past[past.minutes > 0].groupby(["player_code", "season"]).agg(
    name=("web_name", "last"), goals=("goals", "sum"), xg=("expected_goals", "sum")).reset_index()
by_season["above"] = by_season.goals > by_season.xg
career = by_season.groupby("player_code").agg(name=("name", "last"), seasons=("season", "size"), above=("above", "sum"),
                                              goals=("goals", "sum"), xg=("xg", "sum"))
career["over"], career["ratio"] = career.goals - career.xg, career.goals / career.xg
big = career[career.xg >= 15]
him = big[big.name == "Semenyo"].iloc[0]
regulars = big[big.seasons == len(SEASONS)]
always = regulars[regulars.above == len(SEASONS)]
print(f"{len(big)} players with 15+ xG, {len(regulars)} of them played in all {len(SEASONS)} seasons. "
      f"{len(always)} beat their xG in every one:")
print(always.sort_values("over", ascending=False).round(2).to_string(index=False))
skill_rng = np.random.default_rng(2027)  # its own numbers, so the checks below don't move
each = by_season[by_season.player_code.isin(regulars.index)]
for chance in (0.1, 0.2, 0.3):  # luck only: every player finishes exactly as well as his chances suggest
    shots = np.floor(big.xg.to_numpy() / chance + skill_rng.random((20000, len(big)))).astype(int)
    anyone = (skill_rng.binomial(shots, chance) - big.xg.to_numpy() >= him.over).any(axis=1).mean()
    shots = np.floor(each.xg.to_numpy() / chance + skill_rng.random((20000, len(each)))).astype(int)
    above = pd.DataFrame((skill_rng.binomial(shots, chance) > each.xg.to_numpy()).T).groupby(each.player_code.to_numpy()).sum()
    count = (above == len(SEASONS)).sum()
    print(f"chances worth {chance}, luck alone: someone gets as far above his xG as Semenyo {anyone:.0%} of the time, "
          f"{count.mean():.1f} players above every season, {len(always)} or more {(count >= len(always)).mean():.0%} of the time")

print("\nSIMPLE BASELINE: forecasting a hot starter's second-half goals")
for label, col in [("repeat his goals per 90", "goals90_1"), ("repeat his xG per 90", "xg90_1")]:
    guess = group[col] * group.minutes2 / 90
    print(f"{label}: forecast {guess.sum():.0f} goals, scored {group.goals2.sum():.0f}, "
          f"average miss {(guess - group.goals2).abs().mean():.2f}")

print("\nHOW BIG A FINISHING SKILL COULD HIDE IN THIS?")
# Each half's goals are simulated from its xG as equal chances worth 0.1 or 0.3, bracketing the
# noise. A player's skill multiplies his chances and stays the same all season.
codes, who = np.unique(both.player_code, return_inverse=True)
for chance in (0.1, 0.3):
    for spread in (0, 0.1, 0.2, 0.3):
        r = []
        for _ in range(2000):
            skill = np.exp(rng.normal(-spread**2 / 2, spread, len(codes)))[who]
            sims = []
            for h in (1, 2):
                xg = both[f"xg{h}"].to_numpy()
                shots = np.floor(xg / chance + rng.random(len(xg))).astype(int)
                sims.append(rng.binomial(shots, np.clip(chance * skill, 0, 1)) - xg)
            r.append(np.corrcoef(*sims)[0, 1])
        print(f"chances worth {chance}, skill spread {spread:.0%}: expect {np.mean(r):.2f}, "
              f"a result this low {np.mean(np.array(r) <= carry['goals above xG']):.0%} of the time")

print("\nTHIS SEASON")
last = int(now.gameweek.max())
print(f"{NOW}, through gameweek {last}")
live = hot(halves(now, 38)).sort_values("over1", ascending=False).copy()
print(f"{(halves(now, 38).minutes1 >= MINUTES).sum()} players with {MINUTES}+ minutes, {len(live)} hot")
print(live[["web_name", "minutes1", "goals1", "xg1", "over1", "goals90_1", "xg90_1"]].round(2).to_string(index=False))

(HERE / "data").mkdir(exist_ok=True)
cols = ["season", "player_code", "web_name", "minutes1", "goals1", "xg1", "over1", "minutes2", "goals2", "xg2", "over2"]
group.sort_values("over1", ascending=False)[cols].round(2).to_csv(HERE / "data/hot_starters.csv", index=False)
live[["player_code", "web_name", "minutes1", "goals1", "xg1", "over1", "goals90_1", "xg90_1"]].round(2).to_csv(
    HERE / "data/hot_now.csv", index=False)
per_season = by_season.assign(text=by_season.goals.astype(str) + " from " + by_season.xg.map("{:.1f}".format)).pivot(
    index="player_code", columns="season", values="text")
regulars.join(per_season).sort_values("over", ascending=False).round(2).to_csv(HERE / "data/regulars.csv")
checks.to_csv(HERE / "data/checks.csv", index=False)
scorers.to_csv(HERE / "data/scorers_checks.csv", index=False)

# Chart 1: every hot starter, first half to second half.
fig, ax = style.new_chart("Overperformers cool off after halfway",
                         "Goals above or below expected goals (xG). Each line is one player season.", height_px=1700)
ax.axhline(0, color=style.BLACK, lw=1)
for r in group.itertuples():
    ax.plot([0, 1], [r.over1, r.over2], color="#BDBDBD", lw=1, marker="o", ms=4, zorder=2)
a, b = group.over1.mean(), group.over2.mean()
ax.plot([0, 1], [a, b], color=style.RED, lw=4, marker="o", ms=11, zorder=5)
ax.text(-0.04, a, f"Average\n{a:+.1f}", ha="right", va="center", weight="semibold")
ax.text(1.04, b, f"Average {b:+.1f}", va="center", weight="semibold")
for name, season in [("Semenyo", "2025-26"), ("Wood", "2024-25"), ("Mbeumo", "2024-25"), ("Solanke", "2023-24")]:
    y = group[(group.web_name == name) & (group.season == season)].over2.iloc[0]
    ax.text(1.04, y, f"{name} {season[2:]}", va="center", fontsize=9, color="#444444")
ax.set_xlim(-0.25, 1.36)
ax.set_xticks([0, 1], ["First half of season\n(gameweeks 1 to 19)", "Second half\n(gameweeks 20 to 38)"])
ax.set_ylabel("Goals above or below expected goals (xG)")
ax.yaxis.set_major_formatter(lambda v, _: f"{v:+.0f}" if v else "0")
ax.spines["bottom"].set_visible(False)
ax.tick_params(length=0)
style.save(fig, HERE / "charts/hot-finishers-cool-off.png",
           f"{SOURCE}, {SEASONS[0]} to {SEASONS[-1]}. {len(group)} overperformers (2+ goals above xG) from {len(start)}\n"
           f"player seasons. Midfielders and forwards with {MINUTES}+ first-half minutes. Penalties included.")

# The main chart: the average, then every name.
named = group.sort_values("over1").reset_index(drop=True)
up = named[named.over2 > named.over1]
assert list(up.web_name) == ["Semenyo"]  # the post says so
fig, ax = style.new_chart("The extra goals mostly stop after halfway",
                          "Goals above or below expected goals (xG), before and after halfway", height_px=2700)
mean1, mean2, average = named.over1.mean(), named.over2.mean(), len(named) + 0.6  # a small gap sets the average apart
ax.axhspan(average - 0.55, average + 0.55, color=style.PALE_RED, zorder=0)
ax.axvline(0, color=style.BLACK, lw=1.2, zorder=1)
ax.hlines(average, mean2, mean1, color=style.RED, lw=3, zorder=1)
ax.scatter(mean1, average, s=74, color="white", edgecolor=style.GREY, lw=1.8, zorder=2)
ax.scatter(mean2, average, s=90, color=style.RED, edgecolor="white", lw=0.8, zorder=3)
ax.annotate(f"{mean1:+.1f}", (mean1, average), (9, 0), textcoords="offset points", va="center", weight="semibold", color=style.NOTE)
ax.annotate(f"{mean2:+.1f}", (mean2, average), (-9, 0), textcoords="offset points", ha="right", va="center", weight="semibold",
            color=style.RED)
ax.hlines(named.index, named.over2, named.over1, color=style.LIGHT_GREY, lw=3, zorder=1)
ax.scatter(named.over1, named.index, s=62, color="white", edgecolor=style.GREY, lw=1.8, zorder=2)
ax.scatter(named.over2, named.index, s=74, color=style.RED, edgecolor="white", lw=0.8, zorder=3)
last_row = len(named) - 1
ax.annotate("First half", (mean1, average), (0, 15), textcoords="offset points", ha="center", color=style.NOTE)
ax.annotate("Second half", (mean2, average), (0, 15), textcoords="offset points", ha="center", color=style.RED,
            weight="semibold")
ax.annotate("Scored exactly what\nhis chances were worth", (0, last_row), (-8, 0), textcoords="offset points", ha="right",
            va="center", fontsize=10, color=style.NOTE)
ax.set_yticks([*named.index, average], [*(f"{r.web_name}  {r.season[2:]}" for r in named.itertuples()), "Average"], fontsize=11.5)
ax.get_yticklabels()[-1].set_fontweight("semibold")
ax.set_ylim(-0.8, average + 1.6)
ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}" if v else "0")
ax.grid(axis="x")
ax.spines[["left", "bottom"]].set_visible(False)
style.save(fig, HERE / "charts/all-34-named.png",
           f"{SOURCE}, {SEASONS[0]} to {SEASONS[-1]}. Midfielders and forwards with {MINUTES}+ first-half\n"
           f"minutes who were 2+ goals above xG by halfway. Penalties included.")

# Chart 2: players scoring a lot, split by whether their chances explain it.
main = scorers.iloc[0]
fig, ax = style.new_chart("Overperformers lose more of their scoring",
                          f"Goals per 90 minutes, for players with {GOALS}+ goals by halfway", height_px=1250)
for key, color, label in [("rest", style.GREY, "Everyone else"), ("above", style.RED, "Overperformers")]:
    ends = [main[f"{key}_goals90_first"], main[f"{key}_goals90_second"]]
    ax.plot([0, 1], ends, color=color, lw=5, marker="o", ms=13, mec="white", mew=1.5, solid_capstyle="round", zorder=3)
    ax.text(-0.06, ends[0], f"{ends[0]:.2f}", ha="right", va="center", weight="semibold", fontsize=17, color=color)
    ax.text(1.06, ends[1], f"{ends[1]:.2f}", va="center", weight="semibold", fontsize=17, color=color)
    ax.text(1.27, ends[1], f"{label}\n{main[f'{key}_n']} player seasons", va="center", fontsize=12, linespacing=1.3)
ax.set_xlim(-0.25, 1.75)
ax.set_ylim(0, 0.6)
ax.set_xticks([0, 1], ["First half", "Second half"], fontsize=13)
ax.set_yticks([0, 0.2, 0.4, 0.6], ["0", "0.2", "0.4", "0.6"], color=style.NOTE)
ax.grid(axis="y")
ax.spines["left"].set_visible(False)
style.save(fig, HERE / "charts/scorers-split.png",
           f"{SOURCE}, {SEASONS[0]} to {SEASONS[-1]}. Overperformers were 2+ goals above xG by halfway.\n"
           f"Midfielders and forwards with {MINUTES}+ minutes in gameweeks 1 to {HALF}. Penalties included.")

# Chart 3: who is hot now, and the pace their chances point to.
live = live.sort_values("over1").reset_index(drop=True)
first = live.iloc[-1]
fig, ax = style.new_chart(f"{first.web_name} is scoring furthest above his chances",
                          f"Goals and expected goals (xG) in {NOW}, through gameweek {last}",
                          height_px=520 + 125 * max(len(live), 6))
y = live.index
ax.hlines(y, live.xg1, live.goals1, color=style.LIGHT_GREY, lw=4, zorder=1)
ax.scatter(live.xg1, y, s=110, color="white", edgecolor=style.GREY, lw=2, zorder=2)
ax.scatter(live.goals1, y, s=130, color=style.RED, edgecolor="white", lw=1, zorder=3)
for r in live.itertuples():
    ax.annotate(f"{r.xg1:.1f}", (r.xg1, r.Index), (-10, 0), textcoords="offset points", ha="right", va="center",
                color=style.NOTE)
    ax.annotate(f"{r.goals1:.0f}", (r.goals1, r.Index), (11, 0), textcoords="offset points", va="center",
                weight="semibold", color=style.RED)
ax.annotate("What his chances\nwere worth", (first.xg1, y[-1]), (0, 13), textcoords="offset points", ha="center",
            color=style.NOTE, fontsize=11)
ax.annotate("Goals", (first.goals1, y[-1]), (0, 13), textcoords="offset points", ha="center", color=style.RED,
            weight="semibold", fontsize=11)
ax.set_yticks(y, live.web_name, fontsize=13)
ax.set_ylim(-0.6, len(live) - 0.1)
ax.set_xlim(-1, live.goals1.max() * 1.1)
ax.xaxis.set_major_locator(plt.MultipleLocator(5))
ax.grid(axis="x")
ax.spines[["left", "bottom"]].set_visible(False)
style.save(fig, HERE / "charts/hot-now.png",
           f"{SOURCE}, {NOW} through gameweek {last}. Midfielders and forwards with {MINUTES}+ minutes\n"
           f"who are 2+ goals above xG. Penalties included.")
