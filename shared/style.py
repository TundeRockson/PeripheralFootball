"""The look every chart shares: grey for the ordinary, red for the one thing to see.

Titles use Anton, like the website's headings. Everything else is Barlow. Both are free Google Fonts.
"""

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Rectangle

from shared.sources import fetch

RED = "#D7191E"
BLACK = "#111111"
GREY = "#8E8E8E"
LIGHT_GREY = "#DEDEDE"
PALE_RED = "#FBE9E9"
NOTE = "#5A5A5A"

WIDTH_PX = 1600
DPI = 200
FONTS = "https://raw.githubusercontent.com/google/fonts/main/ofl"

for file in ("anton/Anton-Regular", "barlow/Barlow-Regular", "barlow/Barlow-SemiBold"):
    font_manager.fontManager.addfont(fetch(f"{FONTS}/{file}.ttf", f"fonts/{file}.ttf"))


def new_chart(title, subtitle, height_px=1000):
    """Start a chart. The title says the finding, and the subtitle says how to read it."""
    plt.rcParams.update({
        "font.family": "Barlow",
        "font.size": 12.5,
        "text.color": BLACK,
        "axes.labelcolor": NOTE,
        "axes.edgecolor": LIGHT_GREY,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.axisbelow": True,
        "grid.color": "#EFEFEF",
        "grid.linewidth": 1,
        "xtick.color": NOTE,
        "ytick.color": BLACK,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    })
    height = height_px / DPI
    fig, ax = plt.subplots(figsize=(WIDTH_PX / DPI, height), dpi=DPI, layout="constrained")
    lines = subtitle.count("\n") + 1
    header, footer = 0.9 + 0.23 * lines, 0.72
    fig.get_layout_engine().set(rect=(0.02, footer / height, 0.96, 1 - (header + footer) / height))
    fig.add_artist(Rectangle((0.025, 1 - 0.09 / height), 0.07, 0.09 / height, color=RED, transform=fig.transFigure))
    heading = fig.text(0.025, 1 - 0.24 / height, title, fontfamily="Anton", fontsize=23, va="top")
    while heading.get_window_extent().width > WIDTH_PX * 0.95:
        heading.set_fontsize(heading.get_fontsize() - 0.5)
    fig.text(0.025, 1 - 0.76 / height, subtitle, fontsize=12.5, color=NOTE, va="top", linespacing=1.3)
    return fig, ax


def save(fig, path, source):
    """Save at full width. Source is required, so no chart goes out without one."""
    height = fig.get_figheight()
    fig.add_artist(plt.Line2D([0.025, 0.975], [0.62 / height] * 2, color=LIGHT_GREY, lw=1))
    fig.text(0.025, 0.5 / height, f"Source: {source}", va="top", fontsize=9, color=NOTE, linespacing=1.3)
    fig.text(0.975, 0.5 / height, "PERIPHERAL FOOTBALL", va="top", ha="right", fontfamily="Anton", fontsize=10)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
