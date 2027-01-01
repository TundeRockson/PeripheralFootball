"""Build the four interactive charts in Datawrapper. Run analysis.py first, because it writes the data."""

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


# The main chart: the average, then every overperformer, before and after halfway.
group = pd.read_csv(HERE / "data/hot_starters.csv").sort_values("over1").reset_index(drop=True)
group["row"] = group.index + 1.0
group["who"] = group.web_name + ", " + group.season
mean = group[["goals1", "xg1", "over1", "goals2", "xg2", "over2"]].mean()
AVERAGE = len(group) + 1.6  # a small gap sets the average apart from the players
everyone = pd.concat([group, pd.DataFrame([{**mean, "row": AVERAGE, "who": f"Average of the {len(group)}"}])], ignore_index=True)
goals = {h: [f"{v:.0f}" if r < AVERAGE else f"{v:.1f}" for v, r in zip(everyone[f"goals{h}"], everyone.row)] for h in (1, 2)}
both = []
for half, n in (("First half", 1), ("Second half", 2)):
    both.append(pd.DataFrame({
        "Goals above xG": everyone[f"over{n}"], "row": everyone.row, "half": half, "who": everyone.who,
        "goals1": goals[1], "xg1": everyone.xg1.round(1), "over1": everyone.over1.map(gap),
        "goals2": goals[2], "xg2": everyone.xg2.round(1), "over2": everyone.over2.map(gap)}))
names = [label(f"{r.web_name} {r.season[2:]}", -3.1, r.row, size=12) for r in group.itertuples()]
names += [label("Average", -3.1, AVERAGE, bold=True), label("Second half", mean.over2, AVERAGE + 1.05, style.RED, "mc", True),
          label("First half", mean.over1, AVERAGE + 1.05, style.NOTE, "mc"),
          label(f"{mean.over2:+.1f}", mean.over2 - 0.25, AVERAGE, style.RED, "mr", True),
          label(f"{mean.over1:+.1f}", mean.over1 + 0.25, AVERAGE, style.NOTE, "ml", True)]
band = [f"{x}, {y}" for x, y in ((-3, AVERAGE - 0.55), (7, AVERAGE - 0.55), (7, AVERAGE + 0.55), (-3, AVERAGE + 0.55))]
lines = [f"{', '.join(band)} @color:{style.PALE_RED} @opacity:1"]
lines += [f"{r.over2}, {r.row}, {r.over1}, {r.row} @color:{LINE if r.row < AVERAGE else style.RED} @width:3" for r in everyone.itertuples()]
lines += [f"0, 0.3, 0, {AVERAGE + 0.55} @color:#111111 @width:1"]
main = datawrapper.publish(
    IDS, "main", "d3-scatter-plot", "The extra goals mostly stop after halfway",
    "Goals above or below expected goals (xG), before and after halfway. Hover over or tap a dot to see the goals behind it.",
    "2023-24 to 2025-26. Midfielders and forwards with 900+ first-half minutes who were 2+ goals above xG by halfway. Penalties included.",
    pd.concat(both),
    dumbbells(AVERAGE + 0.5, {"First half": GREY, "Second half": style.RED}, [-7.8, 7.1], [-2, 0, 2, 4, 6], "+0", names, lines, {
        "title": "{{ who }}",
        "body": "First half: {{ goals1 }} goals, {{ over1 }}<br>Chances worth {{ xg1 }}<br>"
                f"<b style=\"color:{style.RED}\">Second half: {{{{ goals2 }}}} goals, {{{{ over2 }}}}</b><br>Chances worth {{{{ xg2 }}}}"}, 950),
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

# Who beats his xG every season: the regulars over three full seasons.
regulars = pd.read_csv(HERE / "data/regulars.csv")
always = regulars.above == regulars.seasons
points = pd.DataFrame({
    "Total xG": regulars.xg, "Goals above xG": regulars.over, "group": always.map({True: "Every season", False: "Not every season"}),
    "player": regulars.name, "goals": regulars.goals, "worth": regulars.xg.round(1), "gap": regulars.over.map(gap),
    "s1": regulars["2023-24"], "s2": regulars["2024-25"], "s3": regulars["2025-26"]})
# Cunha and Foden sit close together, so each name has its own side.
SIDES = {"Foden": "mr", "Semenyo": "mr", "Trossard": "mr", "Barnes": "mr"}
names = [label(r.name_, r.xg, r.over + 0.9, style.BLACK, "mc") if r.name_ == "Isak" else  # on a phone its sides are taken
         label(r.name_, r.xg + (-1.2 if SIDES.get(r.name_) else 1.2), r.over, style.RED if r.name_ in ("Semenyo", "Cunha") else style.BLACK,
               SIDES.get(r.name_, "ml"), r.name_ in ("Semenyo", "Cunha"))
         for r in regulars[always].rename(columns={"name": "name_"}).itertuples()]
steady_style = dumbbells(1, {"Not every season": "#C4C4C4", "Every season": style.RED}, [5, 82], [20, 40, 60, 80], "0", names,
                         ["5, 0, 82, 0 @color:#111111 @width:1"], {
    "title": "{{ player }}",
    "body": "<b>{{ goals }} goals, {{ gap }}</b><br>Chances worth {{ worth }}<br>2023-24: {{ s1 }}<br>2024-25: {{ s2 }}<br>2025-26: {{ s3 }}"}, 420)
steady_style.update({"y-pos": "left", "y-grid-lines": "on", "y-format": "+0", "fixed-size": 8,
                     "y-axis": {"log": False, "range": [-12, 14], "ticks": [-10, -5, 0, 5, 10]}})
steady = datawrapper.publish(
    IDS, "steady", "d3-scatter-plot", "Nine players beat their xG three seasons running",
    f"Goals above or below expected goals (xG) against total xG, three seasons combined. The nine are in "
    f"<b style=\"color:{style.RED}\">red</b>. Hover over or tap a dot for each season.",
    f"2023-24 to 2025-26. The {len(regulars)} midfielders and forwards who played in all three seasons and had 15+ xG in total. "
    "Penalties included.",
    points, steady_style, axes={"x": "Total xG", "y": "Goals above xG", "color": "group"})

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

for name, chart in (("main", main), ("split", split), ("steady", steady), ("now", now)):
    print(name, datawrapper.call("GET", f"/{chart}").json()["publicUrl"])
    if len(sys.argv) > 1:  # a folder to save check pictures in
        datawrapper.png(chart, Path(sys.argv[1]) / f"dw-{name}.png")
        datawrapper.png(chart, Path(sys.argv[1]) / f"dw-{name}-phone.png", width=350)
