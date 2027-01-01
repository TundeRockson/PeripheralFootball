"""Do players who finish brilliantly before halfway keep it up? Rebuilds every number and chart."""

import sys
from pathlib import Path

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
checks.to_csv(HERE / "data/checks.csv", index=False)

# Chart 1: every hot starter, first half to second half.
fig, ax = style.new_chart("Hot finishers cool off after halfway", height_px=1640)
ax.axhline(0, color=style.BLACK, lw=1)
for r in group.itertuples():
    ax.plot([0, 1], [r.over1, r.over2], color="#BDBDBD", lw=1, marker="o", ms=4, zorder=2)
a, b = group.over1.mean(), group.over2.mean()
ax.plot([0, 1], [a, b], color=style.RED, lw=4, marker="o", ms=11, zorder=5)
ax.text(-0.04, a, f"Average\n{a:+.1f}", ha="right", va="center", weight="bold")
ax.text(1.04, b, f"Average {b:+.1f}", va="center", weight="bold")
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
           f"{SOURCE}, {SEASONS[0]} to {SEASONS[-1]}. {len(group)} hot starts (2+ goals above xG) from {len(start)}\n"
           f"player seasons. Midfielders and forwards with {MINUTES}+ first-half minutes. Penalties included.")

# Chart 2: who is hot now, and the pace their chances point to.
live = live.sort_values("goals90_1")
fig, ax = style.new_chart("Who is hot now, and what their chances are worth", height_px=300 + 105 * max(len(live), 6))
y = np.arange(len(live))
ax.hlines(y, live.xg90_1, live.goals90_1, color=style.LIGHT_GREY, lw=3, zorder=1)
ax.scatter(live.goals90_1, y, s=70, color=style.GREY, zorder=2)
ax.scatter(live.xg90_1, y, s=80, color=style.RED, marker="D", zorder=3)
top = live.iloc[-1]
ax.annotate("Goals so far", (top.goals90_1, len(live) - 1), (10, 0), textcoords="offset points",
            va="center", fontsize=9)
ax.annotate("What his chances are worth", (top.xg90_1, len(live) - 1), (-10, 0), textcoords="offset points",
            ha="right", va="center", fontsize=9, weight="bold")
ax.set_yticks(y, live.web_name)
ax.set_ylim(-0.6, len(live) - 0.5)
ax.set_xlim(0, top.goals90_1 * 1.22)
ax.set_xlabel("Per 90 minutes")
ax.spines["left"].set_visible(False)
ax.tick_params(length=0)
style.save(fig, HERE / "charts/hot-now.png",
           f"{SOURCE}, {NOW} through gameweek {last}. {len(live)} midfielders and forwards\n"
           f"with {MINUTES}+ minutes who are 2+ goals above their xG. Penalties included.")
