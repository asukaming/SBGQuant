from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd


def _shade_positions(ax, frame: pd.DataFrame) -> None:
    current_position = 0
    start = None

    for idx, pos in frame["position"].items():
        if pos != current_position:
            if current_position != 0 and start is not None:
                color = "#d1fadf" if current_position > 0 else "#fecdca"
                ax.axvspan(start, idx, color=color, alpha=0.22)
            current_position = pos
            start = idx if pos != 0 else None

    if current_position != 0 and start is not None:
        color = "#d1fadf" if current_position > 0 else "#fecdca"
        ax.axvspan(start, frame.index[-1], color=color, alpha=0.22)


def plot_backtest(signal_frame: pd.DataFrame, output_path: Path, title: str) -> None:
    frame = signal_frame.copy()
    position_change = frame["position"].diff().fillna(frame["position"])

    long_entry_points = frame[(position_change > 0) & (frame["position"] == 1)]
    short_entry_points = frame[(position_change < 0) & (frame["position"] == -1)]
    flat_exit_points = frame[frame["position"] == 0].loc[position_change != 0]

    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=True, gridspec_kw={"height_ratios": [2, 1]})

    _shade_positions(axes[0], frame)
    axes[0].plot(frame.index, frame["close"], label="Price", color="#c89b00", linewidth=1.6)
    axes[0].scatter(
        long_entry_points.index,
        long_entry_points["close"],
        label="Long Entry",
        marker="^",
        color="#147d39",
        s=80,
    )
    axes[0].scatter(
        short_entry_points.index,
        short_entry_points["close"],
        label="Short Entry",
        marker="v",
        color="#b42318",
        s=80,
    )
    axes[0].scatter(
        flat_exit_points.index,
        flat_exit_points["close"],
        label="Exit",
        marker="o",
        color="#344054",
        s=38,
    )
    axes[0].set_title(title)
    axes[0].legend()
    axes[0].grid(alpha=0.2)

    axes[1].plot(frame.index, frame["equity"], label="Equity Curve", color="#1f4b99", linewidth=1.4)
    axes[1].set_ylabel("Equity")
    axes[1].legend()
    axes[1].grid(alpha=0.2)

    plt.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
