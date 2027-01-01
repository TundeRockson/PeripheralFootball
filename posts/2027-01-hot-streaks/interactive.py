"""Build the three interactive charts in Datawrapper. Run analysis.py first, because it writes the data."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from shared import datawrapper, style

IDS = HERE / "data/datawrapper.json"
GREY = "#A3A3A3"
LINE = "#D9D9D9"
LAST = 18  # gameweeks played in 2026-27


def gap(value):
    """Words, because Datawrapper drops the plus sign from a number."""
    return f"{abs(value):.1f} {'above' if value > 0 else 'below'} xG"


def label(text, x, y, color=style.BLACK, align="mr", bold=False, size=13):
    return {"text": text, "x": float(x), "y": float(y), "color": color, "align": align, "bold": bool(bold), "size": size, "dx": 0, "dy": 0,
            "bg": False, "italic": False, "underline": False, "width": 40, "showMobile": True, "showDesktop": True,
            "connectorLine": {"enabled": False}, "mobileFallback": False}


# The wide left margin leaves room for the names on a phone.
def dumbbells(rows, colors, x_range, ticks, x_format, labels, lines, tooltip, height):
    return {
        "x-axis": {"log": False, "range": x_range, "ticks": ticks}, "x-format": x_format, "x-grid-lines": "on",
        "y-axis": {"log": False, "range": [0.3, rows + 1.2], "ticks": [""]}, "y-grid-lines": "off", "y-pos": "off",
        "color-by-column": True, "color-category": {"map": colors, "palette": [], "categoryOrder": list(colors), "categoryLabels": {}},
        "show-color-key": False, "size": "fixed", "fixed-size": 7, "opacity": 1, "outlines": True, "color-outline": "#ffffff",
        "auto-labels": False, "add-labels": [], "text-annotations": labels, "custom-lines": "\n".join(lines),
        "hover-highlight": True, "tooltip": {"enabled": True, "sticky": False, **tooltip},
        "plotHeightMode": "fixed", "plotHeightFixed": height,
    }


# The main chart: every overperformer, before and after halfway.
group = pd.read_csv(HERE / "data/hot_starters.csv").sort_values("over1").reset_index(drop=True)
group["row"] = group.index + 1
both = []
for half, n in (("First half", 1), ("Second half", 2)):
    both.append(pd.DataFrame({
        "Goals above xG": group[f"over{n}"], "row": group.row, "half": half, "player": group.web_name, "season": group.season,
        "goals1": group.goals1.astype(int), "xg1": group.xg1.round(1), "over1": group.over1.map(gap),
        "goals2": group.goals2.astype(int), "xg2": group.xg2.round(1), "over2": group.over2.map(gap)}))
up = group[group.over2 > group.over1].iloc[0]
top = group.iloc[-1]
names = [label(f"{r.web_name} {r.season[2:]}", -3.1, r.row, bold=r.row == up.row, size=12) for r in group.itertuples()]
names += [label("Second half", top.over2, top.row + 0.95, style.RED, "mc", True), label("First half", 7.0, top.row + 0.95, style.NOTE, "mr")]
lines = [f"{-3}, {up.row - 0.5}, 7, {up.row - 0.5}, 7, {up.row + 0.5}, -3, {up.row + 0.5} @color:{style.PALE_RED} @opacity:1"]
lines += [f"{r.over2}, {r.row}, {r.over1}, {r.row} @color:{LINE} @width:3" for r in group.itertuples()]
lines += [f"0, 0.3, 0, {len(group) + 0.5} @color:#111111 @width:1"]
main = datawrapper.publish(
    IDS, "main", "d3-scatter-plot", "Of 34 overperformers, only Semenyo did better later",
    "Goals above or below expected goals (xG), before and after halfway. Hover over or tap a dot to see the goals behind it.",
    "2023-24 to 2025-26. Midfielders and forwards with 900+ first-half minutes who were 2+ goals above xG by halfway. Penalties included.",
    pd.concat(both),
    dumbbells(len(group), {"First half": GREY, "Second half": style.RED}, [-7.8, 7.1], [-2, 0, 2, 4, 6], "+0", names, lines, {
        "title": "{{ player }}, {{ season }}",
        "body": "First half: {{ goals1 }} goals, {{ over1 }}<br>Chances worth {{ xg1 }}<br>"
                f"<b style=\"color:{style.RED}\">Second half: {{{{ goals2 }}}} goals, {{{{ over2 }}}}</b><br>Chances worth {{{{ xg2 }}}}"}, 900),
    axes={"x": "Goals above xG", "y": "row", "color": "half"})

# The supporting finding: players with 5+ goals by halfway, split by whether their chances explain it.
row = pd.read_csv(HERE / "data/scorers_checks.csv").set_index("check").loc["main"]
points, names, lines = [], [], []
for key, name, color in (("rest", "Everyone else", GREY), ("above", "Overperformers", style.RED)):
    ends = [row[f"{key}_goals90_first"], row[f"{key}_goals90_second"]]
    ink = style.NOTE if key == "rest" else color
    for x, half in enumerate(("First half", "Second half")):
        points.append({"half": x, "Goals per 90": ends[x], "group": name, "when": half, "n": int(row[f"{key}_n"]),
                       "first": f"{ends[0]:.2f}", "second": f"{ends[1]:.2f}", "worth": f"{row[f'{key}_xg90_first']:.2f}"})
    lines.append(f"0, {ends[0]}, 1, {ends[1]} @color:{color} @width:4")
    names += [label(f"{ends[0]:.2f}", -0.06, ends[0], ink, "mr", True, 16),
              label(f"{ends[1]:.2f}  {name}", 1.06, ends[1], ink, "ml", True, 14)]
names += [label(half, x, 0.03, style.NOTE, "mc") for x, half in enumerate(("First half", "Second half"))]
split_style = dumbbells(1, {"Everyone else": GREY, "Overperformers": style.RED}, [-0.28, 1.95], [""], "0", names, lines, {
    "title": "{{ group }}",
    "body": "{{ n }} player seasons<br>Goals per 90: {{ first }} in the first half, {{ second }} in the second<br>"
            "First-half chances were worth {{ worth }} per 90"}, 340)
split_style.update({"x-pos": "off", "x-grid-lines": "off", "y-pos": "left", "y-grid-lines": "on", "y-format": "0.0", "fixed-size": 9,
                    "y-axis": {"log": False, "range": [0, 0.6], "ticks": [0, 0.2, 0.4, 0.6]}})
split = datawrapper.publish(
    IDS, "split", "d3-scatter-plot", "Overperformers lose more of their scoring",
    "Goals per 90 minutes, for players with 5+ goals by halfway. Hover over or tap a dot for more.",
    "2023-24 to 2025-26. Overperformers were 2+ goals above xG by halfway. Midfielders and forwards with 900+ minutes in "
    "gameweeks 1 to 19. Penalties included.",
    pd.DataFrame(points), split_style, axes={"x": "half", "y": "Goals per 90", "color": "group"})

# Who is overperforming this season.
live = pd.read_csv(HERE / "data/hot_now.csv").sort_values("over1").reset_index(drop=True)
live["row"] = live.index + 1
first = live.iloc[-1]
both = [pd.DataFrame({"Goals": values, "row": live.row, "kind": kind, "player": live.web_name, "scored": live.goals1.astype(int),
                      "worth": live.xg1.round(1), "above": live.over1.map(gap), "minutes": live.minutes1.astype(int)})
        for kind, values in (("Chances", live.xg1), ("Scored", live.goals1))]
names = [label(r.web_name, -0.7, r.row) for r in live.itertuples()]
names += [label("Chances worth", first.xg1 + 0.4, first.row + 0.6, style.NOTE, "mr"),
          label("Goals", first.goals1, first.row + 0.6, style.RED, "mc", True)]
lines = [f"{r.xg1}, {r.row}, {r.goals1}, {r.row} @color:{LINE} @width:4" for r in live.itertuples()]
now = datawrapper.publish(
    IDS, "now", "d3-scatter-plot", f"{first.web_name} is scoring furthest above his chances",
    f"Goals and expected goals (xG) in 2026-27, through gameweek {LAST}. Hover over or tap a dot for more.",
    "Midfielders and forwards with 900+ minutes who are 2+ goals above xG. Penalties included.",
    pd.concat(both),
    dumbbells(len(live), {"Chances": GREY, "Scored": style.RED}, [-6.6, 17], [0, 5, 10, 15], "0", names, lines, {
        "title": "{{ player }}",
        "body": f"<b style=\"color:{style.RED}\">{{{{ scored }}}} goals</b> from {{{{ worth }}}} xG<br>{{{{ above }}}}<br>"
                "{{ minutes }} minutes"}, 330),
    axes={"x": "Goals", "y": "row", "color": "kind"})

for name, chart in (("main", main), ("split", split), ("now", now)):
    print(name, datawrapper.call("GET", f"/{chart}").json()["publicUrl"])
    if len(sys.argv) > 1:  # a folder to save check pictures in
        datawrapper.png(chart, Path(sys.argv[1]) / f"dw-{name}.png")
        datawrapper.png(chart, Path(sys.argv[1]) / f"dw-{name}-phone.png", width=350)
