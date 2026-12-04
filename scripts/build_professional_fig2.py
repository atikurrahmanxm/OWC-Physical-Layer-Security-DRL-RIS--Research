#!/usr/bin/env python3
"""
Generates a publication-grade IEEE Transactions architectural block diagram
for Fig. 2 (fig_control_workflow.pdf & .png) showing the Optical RIS-Assisted
VLC Environment, State/History Formulation, 2D CNN Feature Extractor layers,
Action-Indexed DND Episodic Memory, Experience Replay/SGD, and Train/Frozen Switch.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "manuscript" / "research_draft_v2" / "figures"


def draw_box(ax, x, y, w, h, text, fc="#f8fafc", ec="#1e293b", lw=1.2,
             fontsize=8.2, bold_title=None, title_color="#0f172a", radius=0.012):
    box = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.004,rounding_size={radius}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2
    )
    ax.add_patch(box)
    if bold_title:
        ax.text(x + w / 2, y + h - 0.022, bold_title, ha="center", va="top",
                fontsize=fontsize + 0.5, fontweight="bold", color=title_color, zorder=3)
        ax.text(x + w / 2, y + (h - 0.026) / 2, text, ha="center", va="center",
                fontsize=fontsize, color="#1e293b", linespacing=1.28, zorder=3)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fontsize, color="#1e293b", linespacing=1.28, zorder=3)


def draw_arrow(ax, p1, p2, label=None, lpos=None, dashed=False, color="#334155", lw=1.25, rad=0.0):
    style = "Simple,tail_width=0.4,head_width=4.5,head_length=5.5"
    ls = "--" if dashed else "-"
    arr = FancyArrowPatch(
        p1, p2,
        connectionstyle=f"arc3,rad={rad}",
        arrowstyle="-|>", mutation_scale=11,
        linestyle=ls, linewidth=lw, color=color, zorder=4
    )
    ax.add_patch(arr)
    if label and lpos:
        ax.text(lpos[0], lpos[1], label, ha="center", va="center",
                fontsize=7.6, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85), zorder=5)


def main():
    fig, ax = plt.subplots(figsize=(11.5, 5.4), dpi=300)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Outer Controller Boundary
    ctrl_bg = FancyBboxPatch(
        (0.015, 0.025), 0.97, 0.72,
        boxstyle="round,pad=0.005,rounding_size=0.015",
        facecolor="#f8fafc", edgecolor="#64748b", linewidth=1.2, linestyle="--", zorder=1
    )
    ax.add_patch(ctrl_bg)
    ax.text(0.03, 0.725, "DRL-FJ + Optical RIS Controller (Matched Protocol v2: m0 = 11, 497,000 CNN params)",
            ha="left", va="center", fontsize=8.8, fontweight="bold", color="#334155", zorder=2)

    # 1. Top Environment Box
    draw_box(
        ax, 0.04, 0.81, 0.92, 0.145,
        "Alice (2.5, 2.5, 3.0) m  |  4 Ceiling Jammers  |  6-Facet Optical RIS (2.5, 0.25, 2.6) m (ρ = 0.85)\n"
        "Direct + Specular Reflected Gains: h_sr(q) = h_sr^dir + R_PD·η·Σ G_srk^RIS(q)  →  Bob (1.8, 1.6, 0.85) m, Eve (3.2, 3.4, 0.85) m",
        fc="#e0f2fe", ec="#0369a1", lw=1.5, fontsize=8.4,
        bold_title="Optical RIS–Assisted VLC Environment (Paper Channel & Utility Model)", title_color="#0c4a6e"
    )

    # 2. Feedback / State & History (Left)
    draw_box(
        ax, 0.035, 0.48, 0.25, 0.205,
        "State: s_t = [p_B,t-1, R_s,t-1, h_AB(q_t-1), E_t-1]^T\n"
        "Utility: U_t = R_s − 3.5·p_B − 0.4·Σ|w_i|\n"
        "11-slot history φ_t (92 or 103 entries)\n"
        "Zero-padded → 11 × 11 Input Tensor",
        fc="#fef3c7", ec="#b45309", lw=1.3, fontsize=7.8,
        bold_title="Observation & History Buffer", title_color="#78350f"
    )

    # 3. Experience Pool & SGD (Bottom Left)
    draw_box(
        ax, 0.035, 0.06, 0.25, 0.22,
        "Replay Buffer: (φ_t, a_t, U_t, φ_t+1)\n"
        "Sample Minibatch (T = 4 transitions)\n"
        "TD Target: y_t = U_t + β·max Q(k_t+1, a')\n"
        "SGD Step (LR = 0.01) [Training Only]",
        fc="#fae8ff", ec="#86198f", lw=1.2, fontsize=7.8,
        bold_title="Experience Replay & CNN SGD", title_color="#701a75"
    )

    # 4. CNN Feature Extractor (Center)
    cnn_outer = FancyBboxPatch(
        (0.325, 0.34), 0.315, 0.345,
        boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor="#eef2ff", ec="#3730a3", lw=1.4, zorder=2
    )
    ax.add_patch(cnn_outer)
    ax.text(0.4825, 0.665, "Matched 2D CNN Feature Extractor", ha="center", va="top",
            fontsize=8.6, fontweight="bold", color="#312e81", zorder=3)

    # Inner CNN layers
    draw_box(ax, 0.342, 0.545, 0.28, 0.072, "Input: 1 × 11 × 11 Padded Matrix", fc="#ffffff", ec="#4f46e5", lw=1.0, fontsize=7.8)
    draw_box(ax, 0.342, 0.448, 0.28, 0.075, "Conv1: 20 (3×3, s=1) → Conv2: 40 (2×2, s=1)\nReLU Activations → 40 × 8 × 8 = 2,560", fc="#ffffff", ec="#4f46e5", lw=1.0, fontsize=7.5)
    draw_box(ax, 0.342, 0.356, 0.28, 0.072, "FC1 (2560→180) → FC2 (180→180)\nFeature Key Vector k_t ∈ ℝ^180", fc="#dbeafe", ec="#1d4ed8", lw=1.1, fontsize=7.7)

    # 5. Action-Indexed DND Memory (Right-Top)
    draw_box(
        ax, 0.675, 0.415, 0.255, 0.27,
        "Action Dictionaries {D_a}_{a ∈ A}\n"
        "• No RIS / Fixed (q=1): |A| = 625\n"
        "• Joint RIS/FJ (q ∈ 0..4): |A| = 3,125\n"
        "Gaussian Kernel: exp(−||k_t − k_j||² / 2)\n"
        "Q_DND(k_t, a) lookup (0 if empty)\n"
        "Update step λ = 0.5, γ = 0.5 [Train Only]",
        fc="#ecfdf5", ec="#047857", lw=1.4, fontsize=7.5,
        bold_title="Action-Indexed DND Memory", title_color="#065f46"
    )

    # 6. Mode Switch & Action Output (Right-Bottom)
    draw_box(
        ax, 0.675, 0.06, 0.255, 0.23,
        "Training: ε-greedy (0.15 → 0.02, ×0.998)\n"
        "Frozen Eval (1,000 slots): ε = 0, DND/CNN frozen\n"
        "Output Action a_t = (w_t, q_t):\n"
        "  w_t ∈ {−1, −0.5, 0, 0.5, 1}⁴;  q_t ∈ {0..4}",
        fc="#fff1f2", ec="#be123c", lw=1.3, fontsize=7.5,
        bold_title="Policy Selection & Control Output", title_color="#881337"
    )

    # Arrows
    draw_arrow(ax, (0.16, 0.81), (0.16, 0.69), label="BER, R_s, h_AB", lpos=(0.16, 0.76))
    draw_arrow(ax, (0.16, 0.48), (0.16, 0.285), label="(φ_t, U_t)", lpos=(0.115, 0.38), dashed=True, color="#86198f")
    draw_arrow(ax, (0.285, 0.58), (0.342, 0.58), label="φ_t", lpos=(0.312, 0.605))
    draw_arrow(ax, (0.285, 0.17), (0.48, 0.34), label="∇θ (SGD)", lpos=(0.38, 0.21), dashed=True, color="#86198f", rad=0.18)
    draw_arrow(ax, (0.622, 0.39), (0.675, 0.51), label="k_t", lpos=(0.648, 0.47))
    draw_arrow(ax, (0.802, 0.415), (0.802, 0.295), label="Q(k_t, a) ∀a", lpos=(0.745, 0.355))
    draw_arrow(ax, (0.935, 0.175), (0.955, 0.81), label="Action (w_t, q_t)", lpos=(0.945, 0.76), color="#be123c", rad=0.05)

    # Small internal CNN downward arrows
    draw_arrow(ax, (0.482, 0.545), (0.482, 0.525), lw=1.0, color="#4f46e5")
    draw_arrow(ax, (0.482, 0.448), (0.482, 0.430), lw=1.0, color="#4f46e5")

    fig.tight_layout(pad=0.3)
    for ext in ["png", "pdf"]:
        out_p = OUT_DIR / f"fig_control_workflow.{ext}"
        fig.savefig(out_p, dpi=300, bbox_inches="tight", pad_inches=0.06)
        print(f"Saved {out_p} ({out_p.stat().st_size} bytes)")
    plt.close(fig)


if __name__ == "__main__":
    main()
