#!/usr/bin/env python3
"""
Generates fig_spatial_secrecy.png and .pdf directly from our VLC+Optical RIS
channel/secrecy implementation (RISEnvironment with q=1 fixed nominal normals
and nominal weight w=[0, 0, -0.5, 1.0]), showing:
(a) Secrecy metric R_s vs. Eve (x,y) with Bob fixed at (1.8, 1.6, 0.85) m
(b) Secrecy metric R_s vs. Bob (x,y) with Eve fixed at (3.2, 3.4, 0.85) m
"""

from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sys
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from vlc.config import VLCConfig
from vlc.ris import OpticalRISConfig
from vlc.ris_environment import RISEnvironment

OUT_DIR = ROOT / "manuscript" / "research_draft_v2" / "figures"


def eval_grid(sweep_target: str, grid_n: int = 25):
    xs = np.linspace(0.2, 4.8, grid_n)
    ys = np.linspace(0.2, 4.8, grid_n)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(X)
    w = np.array([0.0, 0.0, -0.5, 1.0])
    ris_cfg = OpticalRISConfig()

    for i in range(grid_n):
        for j in range(grid_n):
            if sweep_target == "eve":
                cfg = VLCConfig(model="paper", energy_model="l1", cnn_m0=11,
                                bob_pos=np.array([1.8, 1.6, 0.85]),
                                eve_pos=np.array([X[i, j], Y[i, j], 0.85]))
            else:
                cfg = VLCConfig(model="paper", energy_model="l1", cnn_m0=11,
                                bob_pos=np.array([X[i, j], Y[i, j], 0.85]),
                                eve_pos=np.array([3.2, 3.4, 0.85]))
            env = RISEnvironment(config=cfg, ris_config=ris_cfg, control_mode="fixed", fixed_configuration=1)
            res = env.step(w)
            Z[i, j] = res[-1]["secrecy_rate"]
    return X, Y, Z


def main():
    print("Evaluating Eve spatial sweep...")
    Xe, Ye, Ze = eval_grid("eve", grid_n=21)
    print("Evaluating Bob spatial sweep...")
    Xb, Yb, Zb = eval_grid("bob", grid_n=21)

    fig = plt.figure(figsize=(10.5, 4.4), dpi=300)

    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    s1 = ax1.plot_surface(Xe, Ye, Ze, cmap="viridis", edgecolor="none", alpha=0.92, antialiased=True)
    ax1.set_xlabel("x (m)", fontsize=8.5, labelpad=4)
    ax1.set_ylabel("y (m)", fontsize=8.5, labelpad=4)
    ax1.set_zlabel("Secrecy metric (bps/Hz)", fontsize=8.5, labelpad=4)
    ax1.set_title("(a) Eve Sweep (Bob fixed at [1.8, 1.6, 0.85] m)", fontsize=9.5, fontweight="bold", pad=8)
    ax1.tick_params(labelsize=7.5)
    ax1.view_init(elev=26, azim=-48)

    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    s2 = ax2.plot_surface(Xb, Yb, Zb, cmap="viridis", edgecolor="none", alpha=0.92, antialiased=True)
    ax2.set_xlabel("x (m)", fontsize=8.5, labelpad=4)
    ax2.set_ylabel("y (m)", fontsize=8.5, labelpad=4)
    ax2.set_zlabel("Secrecy metric (bps/Hz)", fontsize=8.5, labelpad=4)
    ax2.set_title("(b) Bob Sweep (Eve fixed at [3.2, 3.4, 0.85] m)", fontsize=9.5, fontweight="bold", pad=8)
    ax2.tick_params(labelsize=7.5)
    ax2.view_init(elev=26, azim=-48)

    fig.tight_layout(pad=1.2)
    for ext in ["png", "pdf"]:
        p = OUT_DIR / f"fig_spatial_secrecy.{ext}"
        fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.08)
        print(f"Saved {p} ({p.stat().st_size} bytes)")
    plt.close(fig)


if __name__ == "__main__":
    main()
