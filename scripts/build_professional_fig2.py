"""Draw the manuscript's controller loop as a monochrome vector figure."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle


def main():
    plt.rcParams.update({"font.family": "DejaVu Serif", "pdf.fonttype": 42, "mathtext.fontset": "stix"})
    out = Path(__file__).resolve().parents[1] / "manuscript/research_draft_v2/figures"
    fig, ax = plt.subplots(figsize=(7.4, 3.65))
    fig.subplots_adjust(left=.01, right=.99, bottom=.02, top=.99)
    ax.set(xlim=(0, 100), ylim=(0, 51))
    ax.axis("off")

    def block(x, y, w, h, title, detail):
        ax.add_patch(Rectangle((x, y), w, h, facecolor="white", edgecolor=".15", lw=.85))
        ax.text(x+w/2, y+h*.79, title, ha="center", va="center", weight="bold", fontsize=8.8)
        ax.text(x+w/2, y+h*.34, detail, ha="center", va="center", fontsize=8.0, linespacing=1.45)

    def link(points, training=False):
        xs, ys = zip(*points)
        ax.plot(xs, ys, color=".17", lw=.85, ls=(0,(3,2)) if training else "-")
        a, b = points[-2:]
        ax.annotate("", xy=b, xytext=(b[0]-.12*(b[0]-a[0]), b[1]-.12*(b[1]-a[1])),
                    arrowprops=dict(arrowstyle="-|>", color=".17", lw=.85,
                                    shrinkA=0, shrinkB=0, mutation_scale=8))

    block(11, 40, 78, 10, "Optical channel and slot utility",
          r"$U_t=R_{s,t}-3.5\,p_{B,t}-0.4\,\|\mathbf{w}_t\|_1$")
    block(2, 18, 33, 13, "Receiver feedback and history",
          r"$\mathbf{s}_t=[p_{B,t-1},\,R_{s,t-1},\,h_{AB}(q_{t-1}),\,E_{t-1}]^{\mathsf{T}}$"
          "\n" r"$\phi_t$: state and 11-slot history")
    block(39, 18, 20, 13, "CNN encoder",
          r"$\mathbf{k}_t=f_\theta(\phi_t)$" "\n" r"$11\times11$ input, 180-D key")
    block(63, 18, 35, 13, "Action values and policy",
          r"$a_t^{\mathrm{greedy}}=\arg\max_a Q_{\mathrm{DND}}(\mathbf{k}_t,a)$"
          "\n" r"Training: $\epsilon$-greedy after warm-up")
    link([(18,40),(18,31)])
    ax.text(20,35.1,"Observe",ha="left",va="center",fontsize=8.4)
    link([(81,31),(81,40)])
    ax.text(79,35.1,r"Apply $\mathbf{w}_t$ and RIS state $q_t$",ha="right",va="center",fontsize=8.4)
    link([(35,24.5),(39,24.5)])
    link([(59,24.5),(63,24.5)])
    block(20, .5, 62, 10.5, "Training only",
          r"$y_t=U_t+\beta\,\max_{a'} Q_{\mathrm{DND}}(\mathbf{k}_{t+1},a')$"
          "\n" "Update the selected dictionary; train the CNN from replay.")
    link([(11,45),(0,45),(0,5.8),(20,5.8)],True)
    ax.text(1,7.5,r"Slot utility $U_t$",ha="left",va="center",fontsize=8)
    link([(49,11),(49,18)],True)
    link([(77,11),(77,18)],True)
    for ext in ("pdf","png"):
        fig.savefig(out / f"fig_control_workflow.{ext}", dpi=350,
                    bbox_inches="tight",pad_inches=.025, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    main()
