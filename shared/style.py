"""The look every chart shares: grey for the ordinary, red for the one thing to see."""

import matplotlib.pyplot as plt

RED = "#D7191E"
BLACK = "#111111"
GREY = "#9A9A9A"
LIGHT_GREY = "#E3E3E3"

WIDTH_PX = 1600
DPI = 200


def new_chart(title, height_px=1000):
    """Start a chart. The title should say the finding."""
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.size": 11,
        "text.color": BLACK,
        "axes.labelcolor": BLACK,
        "axes.edgecolor": GREY,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": BLACK,
        "ytick.color": BLACK,
    })
    fig, ax = plt.subplots(
        figsize=(WIDTH_PX / DPI, height_px / DPI), dpi=DPI, layout="constrained"
    )
    ax.set_title(title, loc="left", fontsize=15, fontweight="bold", pad=12)
    return fig, ax


def save(fig, path, source):
    """Save at full width. Source is required, so no chart goes out without one."""
    fig.supxlabel(f"Source: {source}", x=0.01, ha="left", fontsize=8, color="#555555")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
