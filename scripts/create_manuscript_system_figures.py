"""Draw system geometry and controller workflow as vector scientific figures."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, Polygon, Rectangle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'manuscript/research_draft_v2/figures'

def save(fig,name):
    for ext in ('pdf','png'):
        fig.savefig(OUT/f'{name}.{ext}',dpi=250,bbox_inches='tight',facecolor='white')
    plt.close(fig)

def draw_system_model():
    """Single-room schematic; link endpoints identify roles, not coordinates."""
    fig, ax = plt.subplots(figsize=(6.7, 3.65))
    ax.set(xlim=(0, 12.4), ylim=(0, 7.1), aspect="equal")
    ax.axis("off")
    ink, signal, jam, reflected = "#26313a", "#ad5700", "#206244", "#375b94"
    def text(x, y, content, color=ink, size=10):
        ax.text(x, y, content, color=color, fontsize=size, fontfamily="DejaVu Serif",
                ha="center", va="center", zorder=6,
                bbox=dict(facecolor="white", edgecolor="none", pad=.3))
    def path(start, end, color, style, curve=0):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="->", mutation_scale=10,
                     lw=1.05, linestyle=style, color=color,
                     connectionstyle=f"arc3,rad={curve}", zorder=1))
    def lamp(x, y, label, color):
        ax.add_patch(Polygon([(x-.26,y),(x-.15,y+.22),(x+.15,y+.22),(x+.26,y)],
                             facecolor="#b6c1ca",edgecolor=ink,zorder=4))
        ax.add_patch(Ellipse((x,y),.56,.19,facecolor="#f8fafb",edgecolor=ink,zorder=4))
        ax.add_patch(Ellipse((x,y),.32,.08,facecolor=color,edgecolor="none",zorder=5))
        text(x,y+.49,label,color)
    def user(x, name, color):
        # Seated user, screen and upward-facing photodetector.
        ax.add_patch(Ellipse((x-.22,1.53),.27,.28,fc=ink))
        ax.plot([x-.23,x-.23,x+.03,x+.12],[1.33,.99,.99,.71],color=ink,lw=4,solid_capstyle="round")
        ax.plot([x-.20,x-.04,x+.19],[1.29,1.12,1.21],color=ink,lw=2)
        ax.plot([x-.39,x-.39,x-.08],[1.24,.87,.87],color=ink,lw=1.6)
        ax.add_patch(Polygon([(x+.12,1.22),(x+.45,1.22),(x+.51,1.48),(x+.18,1.48)],
                             facecolor="#eff4f6",edgecolor=ink,lw=1))
        ax.plot([x+.20,x+.47],[1.56,1.56],color=ink,lw=2)
        text(x,.40,name,color)
    bx, ex = 1.65, 8.45
    jammers = [(1.15, 6.05), (2.70, 3.00), (9.10, 6.05), (7.30, 3.00)]
    for i, (x, y) in enumerate(jammers, 1):
        lamp(x, y, f"Friendly jammer $J_{i}$", jam)
        for rx in [bx, ex]:
            path((x, y-.12), (rx+.29+(x-5)*.04, 1.66), jam, (0, (1.3, 2.3)))
    lamp(5.05, 5.37, "Alice", signal)
    for rx in [bx, ex]:
        path((5.05, 5.23), (rx+.32, 1.67), signal, (0, (4, 2)))
    text(3.78, 4.65, r"$h_{AB}^{\mathrm{dir}}$", signal)
    text(6.32, 4.65, r"$h_{AE}^{\mathrm{dir}}$", signal)
    text(0.65, 4.75, r"$\mathbf{h}_{JB}^{\mathrm{dir}}$", jam)
    text(9.65, 2.75, r"$\mathbf{h}_{JE}^{\mathrm{dir}}$", jam)
    # Draw one reflected information path. The caption defines the remaining links.
    px, py = 11.15, 3.20
    path((5.29, 5.34), (px-.45, py+.28), reflected, "-", -.20)
    path((px-.15, py-.28), (bx+.42, 1.64), reflected, "-", .16)
    for row in range(2):
        for col in range(3):
            ax.add_patch(Rectangle((px-.48+.32*col,py-.29+.30*row),.29,.27,
                                   facecolor="#c9d8ea",edgecolor=reflected,lw=1))
    text(px,py+.64,"Optical RIS",reflected)
    user(bx,"Legitimate receiver Bob","#234f90")
    user(ex,"Eavesdropper Eve","#9a3342")
    handles=[Line2D([],[],color=signal,ls="--",label="Private VLC signal"),
             Line2D([],[],color=jam,ls=":",label="Friendly jamming"),
             Line2D([],[],color=reflected,label="RIS-reflected signal")]
    fig.legend(handles=handles,loc="lower center",ncol=3,frameon=False,fontsize=8)
    fig.subplots_adjust(left=.015,right=.985,bottom=.10,top=1)
    save(fig,"fig_system_model")

def main():
    OUT.mkdir(exist_ok=True)
    draw_system_model()
    if __package__:
        from .build_professional_fig2 import main as draw_controller
    else:
        from build_professional_fig2 import main as draw_controller
    draw_controller()


if __name__=='__main__': main()
