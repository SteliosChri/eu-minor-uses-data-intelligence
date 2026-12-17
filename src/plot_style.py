"""Shared style for the static (matplotlib) charts in the notebooks."""
import matplotlib.pyplot as plt

GREEN = "#1b6b4a"   # main data
GREY = "#555555"    # targets, notes, EU reference
RED = "#c0392b"     # highlighted country

GROUP_NAMES = {
    "GRP1": "Group 1 – low-risk",
    "GRP2": "Group 2 – approved",
    "GRP3": "Group 3 – candidates for substitution",
    "GRP4": "Group 4 – not approved",
}
GROUP_COLORS = {"GRP1": "#2e9e5b", "GRP2": "#6b7f99", "GRP3": "#e08a1e", "GRP4": "#c0392b"}


def apply_style():
    """Clean look for every chart: no top/right frame, light grid behind the data."""
    plt.rcParams.update({
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#e5e5e5",
        "axes.axisbelow": True,
    })


def titles(ax, title, subtitle):
    """A bold title that states the conclusion, and a grey subtitle that says what is shown."""
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", pad=24)
    ax.annotate(subtitle, (0, 1), xycoords="axes fraction", xytext=(0, 8),
                textcoords="offset points", color=GREY, fontsize=10)


def add_source(fig, text):
    """Source line at the bottom-left of the figure."""
    fig.text(0.01, -0.03, text, fontsize=9, color=GREY)