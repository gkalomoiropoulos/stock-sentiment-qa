"""Recreate the case-study figure after running analyze.py (requires matplotlib)."""
from pathlib import Path
import matplotlib.pyplot as plt
from analyze import read_tsv

root = Path(__file__).resolve().parent
prices = read_tsv(root / "data/tsla_prices.tsv")
summary = read_tsv(root / "output/case_summary.tsv")

fig, (tone, price) = plt.subplots(1, 2, figsize=(11.2, 4.3), layout="constrained")
fig.set_facecolor("#f6f7fa")
fig.suptitle("Tesla news audit | 2 January 2026", x=0.07, ha="left",
             fontsize=18, fontweight="bold", color="#18243d")

bars = tone.barh([1, 0], [float(row["net_tone_pct"]) for row in summary],
                 color=["#a23848", "#d1736b"], height=0.46)
tone.bar_label(bars, [f"{float(row['net_tone_pct']):.1f}%" for row in summary],
               padding=5, color="#18243d")
tone.set_xlim(-104, 0)
tone.set_yticks([1, 0], [f"All {summary[0]['count']} documents", f"{summary[1]['count']} distinct stories"])
tone.set_xlabel("Net tone in the reviewed sample (%)")
tone.set_title("Removing repeated coverage", loc="left", fontsize=12)

closes = [float(row["close"]) for row in prices]
price.plot(range(len(closes)), closes, color="#234f80", linewidth=2.2, marker="o")
price.scatter([1], [closes[1]], color="#a23848", s=65, zorder=3)
for index, close in enumerate(closes):
    price.annotate(f"${close:.2f}", (index, close), xytext=(0, 8),
                   textcoords="offset points", ha="center", color="#18243d")
price.set_title("Daily stock closes", loc="left", fontsize=12)
price.set_xticks(range(len(closes)), ["31 Dec", "2 Jan", "5 Jan"])
price.set_xlim(-0.2, 2.2)
price.set_ylim(433, 458)
price.set_ylabel("USD")

for axis in (tone, price):
    axis.set_facecolor("#f6f7fa")
    axis.set_axisbelow(True)
    axis.grid(alpha=0.2)
    axis.spines[["top", "right"]].set_visible(False)
    axis.tick_params(length=0, pad=6)

fig.savefig(root / "docs/tesla-case.png", dpi=170)
