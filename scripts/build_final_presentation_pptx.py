"""Build the completed AdtU B.Tech Final Year Project Presentation from the official template."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEPS = ROOT / "scratch" / "poster_deps"
if str(DEPS) not in sys.path:
    sys.path.insert(0, str(DEPS))

from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Inches, Pt  # noqa: E402

TEMPLATE_PPTX = ROOT / "Final" / "AdtU_BTech_Final_Year_Project_Template.pptx"
OUT_PPTX = ROOT / "Final" / "Ruposhi_Bytes_Final_Year_Project_Presentation.pptx"
OUT_PDF = ROOT / "Final" / "Ruposhi_Bytes_Final_Year_Project_Presentation.pdf"

NAVY = RGBColor(0x1B, 0x2A, 0x6B)
DARK_SLATE = RGBColor(0x2B, 0x34, 0x45)
MUTED_SLATE = RGBColor(0x52, 0x5E, 0x70)
GOLD_ACCENT = RGBColor(0xC9, 0x8A, 0x00)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
ROW_ALT = RGBColor(0xF1, 0xF4, 0xFA)
ROW_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER_GRAY = "CBD5E1"

PROJECT_TITLE = "Deep Reinforcement Learning-Based Physical Layer Security of OWC Systems"
PROJECT_SUBTITLE = "Fixed vs. Joint Optical RIS and Friendly Jamming Control in Visible Light Communication"
FONT_NAME = "Segoe UI"


def set_shape_paragraphs(
    shape,
    items: list[list[tuple[str, bool, RGBColor | None, int | None]]],
    default_size: int = 15,
    default_color: RGBColor = DARK_SLATE,
    align: PP_ALIGN = PP_ALIGN.LEFT,
    line_spacing: float = 1.15,
    space_after_pt: int = 4,
    anchor: MSO_ANCHOR = MSO_ANCHOR.TOP,
):
    """Replace all paragraphs in a shape while keeping clean consistent styling."""
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for idx in range(len(tf.paragraphs) - 1, 0, -1):
        p = tf.paragraphs[idx]._p
        p.getparent().remove(p)

    for p_idx, segments in enumerate(items):
        p = tf.paragraphs[0] if p_idx == 0 else tf.add_paragraph()
        p.text = ""
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after_pt)
        for text, bold, color, sz in segments:
            r = p.add_run()
            r.text = text
            r.font.name = FONT_NAME
            r.font.bold = bold
            r.font.italic = False
            r.font.size = Pt(sz if sz is not None else default_size)
            r.font.color.rgb = color if color is not None else default_color


def set_lead_bullet(shape, lead: str, body: str, size: int = 16, top: float | None = None, height: float | None = None):
    """Format a bold-lead single bullet textbox cleanly without template italic leftover."""
    if top is not None:
        shape.top = Inches(top)
    if height is not None:
        shape.height = Inches(height)
    set_shape_paragraphs(
        shape,
        [[(lead + " ", True, NAVY, size), (body, False, DARK_SLATE, size)]],
        default_size=size,
        line_spacing=1.12,
        space_after_pt=0,
        anchor=MSO_ANCHOR.TOP,
    )


def set_cell_border(cell, border_color: str = BORDER_GRAY, border_width: int = 12700):
    """Apply thin cell borders on all four sides in python-pptx."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = tcPr.makeelement(qn(tag), {"w": str(border_width), "cap": "flat", "cmpd": "sng", "algn": "ctr"})
        solid = ln.makeelement(qn("a:solidFill"), {})
        solid.append(solid.makeelement(qn("a:srgbClr"), {"val": border_color}))
        ln.append(solid)
        tcPr.append(ln)


def style_table_cell(
    cell,
    text: str,
    bold: bool = False,
    font_size: int = 12,
    color: RGBColor = DARK_SLATE,
    bg_color: RGBColor | None = None,
    align: PP_ALIGN = PP_ALIGN.LEFT,
):
    """Populate and style a PPTX table cell."""
    if bg_color is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = bg_color
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.08)
    cell.margin_right = Inches(0.08)
    cell.margin_top = Inches(0.05)
    cell.margin_bottom = Inches(0.05)
    set_cell_border(cell)
    tf = cell.text_frame
    tf.word_wrap = True
    for idx in range(len(tf.paragraphs) - 1, 0, -1):
        p = tf.paragraphs[idx]._p
        p.getparent().remove(p)
    p = tf.paragraphs[0]
    p.text = ""
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_NAME
    r.font.bold = bold
    r.font.size = Pt(font_size)
    r.font.color.rgb = color


def add_textbox(slide, left: float, top: float, width: float, height: float, items, **kwargs):
    """Create a textbox and populate styled paragraphs."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    set_shape_paragraphs(tb, items, **kwargs)
    return tb


def populate_slide_1(slide):
    s = slide.shapes
    # Title (TextBox 5) — fit cleanly on left side before Picture 3 (left=8.55)
    s[4].top = Inches(1.68)
    s[4].height = Inches(1.62)
    s[4].width = Inches(7.45)
    set_shape_paragraphs(
        s[4],
        [[(PROJECT_TITLE, True, NAVY, 25)]],
        line_spacing=1.12,
        space_after_pt=0,
    )
    # Subtitle (TextBox 6)
    s[5].top = Inches(3.38)
    s[5].width = Inches(7.80)
    s[5].height = Inches(0.70)
    set_shape_paragraphs(
        s[5],
        [[(PROJECT_SUBTITLE, False, MUTED_SLATE, 15)]],
        line_spacing=1.15,
    )
    # Students (TextBox 9)
    s[8].top = Inches(4.86)
    s[8].width = Inches(11.60)
    s[8].height = Inches(0.56)
    set_shape_paragraphs(
        s[8],
        [
            [("Mahidul Ahasan (ADTU/0/2023-27/BTCS/174)  |  Atikur Rahman (ADTU/0/2023-27/BTCS/191)", True, DARK_SLATE, 13)],
            [("Md Amit Hasan Robi (ADTU/0/2023-27/BTCS/210)  |  Md Samiur Rahman Tanim (ADTU/0/2023-27/BTCS/212)", True, DARK_SLATE, 13)],
        ],
        line_spacing=1.15,
        space_after_pt=2,
    )
    # Supervisor (TextBox 10)
    s[9].top = Inches(5.58)
    s[9].width = Inches(11.20)
    set_shape_paragraphs(
        s[9],
        [[("Under the supervision of  ", False, MUTED_SLATE, 13), ("Dr. Rima Deka, Assistant Professor (Faculty of Computer Science & Engineering)", True, DARK_SLATE, 13)]],
    )
    # Department & Faculty (TextBox 11)
    s[10].width = Inches(11.20)
    set_shape_paragraphs(
        s[10],
        [[("Department of Computer Science & Engineering  \u2022  Faculty of Computer Technology", True, NAVY, 13)]],
    )
    # Footer university + date (TextBox 12)
    s[11].width = Inches(11.20)
    set_shape_paragraphs(
        s[11],
        [[("Assam down town University  |  Guwahati, Assam  |  December 2026", False, MUTED_SLATE, 13)]],
    )


def populate_slide_2(slide):
    s = slide.shapes
    roadmap = [
        ("1. Optical Wireless Security Context:", "Confidentiality risks in indoor broadcast VLC links and physical-layer defenses"),
        ("2. Problem Statement, Aim & Objectives:", "Controlling discrete friendly jammers and an optical RIS mirror array under limited training budgets"),
        ("3. Literature Review & Research Gap:", "Unmatched architectures, unverified RIS approximations and absent zero-shot transfer checks"),
        ("4. Methodology & System Architecture:", "3D Lambertian + polygon-clipped RIS channel model and matched CNN\u2013DND discrete control"),
        ("5. Matched-Budget Results & Sensitivity:", "90 training runs (2k/5k/10k slots), frozen greedy evaluation, geometry transfer and 4-PAM checks"),
        ("6. Discussion, Conclusion & Future Scope:", "Exploration bottleneck in joint action spaces, design lessons and hardware-ready roadmap"),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11, 13, 15), roadmap):
        set_lead_bullet(s[box_idx], lead, body, size=16)


def populate_slide_3(slide):
    s = slide.shapes
    # Replace placeholder text in TextBox 6 with concise project context on left side of card
    tb = s[5]
    tb.left = Inches(1.10)
    tb.top = Inches(1.75)
    tb.width = Inches(5.75)
    tb.height = Inches(4.45)
    set_shape_paragraphs(
        tb,
        [
            [("Indoor VLC Opportunity & Risk: ", True, NAVY, 15),
             ("LED fixtures deliver high-speed optical wireless links without RF spectrum congestion, yet unshielded light broadcasts data across open rooms where a passive eavesdropper (Eve) can intercept signals.", False, DARK_SLATE, 14)],
            [("Friendly Jamming (FJ): ", True, NAVY, 15),
             ("Four auxiliary ceiling LEDs transmit artificial interference to degrade Eve\u2019s channel while canceling leakage at the legitimate receiver (Bob).", False, DARK_SLATE, 14)],
            [("Optical Reconfigurable Intelligent Surface (RIS): ", True, NAVY, 15),
             ("A wall-mounted 6-tile mirror array steers light paths onto Bob or redirects jamming light toward Eve using five selectable codebook orientations.", False, DARK_SLATE, 14)],
            [("Online DRL Control Challenge: ", True, NAVY, 15),
             ("Combining discrete jammer weights and RIS states expands control from 625 to 3,125 actions, demanding sample-efficient learning.", False, DARK_SLATE, 14)],
        ],
        line_spacing=1.18,
        space_after_pt=10,
    )
    # System model image on right side of card (1516x948 -> 1.60 aspect ratio)
    fig_path = ROOT / "manuscript" / "research_draft_v2" / "figures" / "fig_system_model.png"
    slide.shapes.add_picture(str(fig_path), Inches(7.05), Inches(1.80), width=Inches(5.20))
    add_textbox(
        slide,
        7.05,
        5.12,
        5.20,
        0.55,
        [[("Fig. 1. 3D indoor VLC geometry (5 m \u00d7 5 m \u00d7 3 m) with central data LED, four friendly jammers, 6-tile optical RIS, Bob and Eve.", False, MUTED_SLATE, 11)]],
        align=PP_ALIGN.CENTER,
        line_spacing=1.1,
    )


def populate_slide_4(slide):
    s = slide.shapes
    rows = [
        ("Specific Problem:", "Indoor VLC broadcast channels leave legitimate links exposed to nearby eavesdroppers, while jointly selecting discrete jammer weights and RIS mirror configurations creates 3,125 actions."),
        ("Limitations of Existing Practice:", "Analytical convex solvers require full global CSI, whereas earlier optical DRL studies vary network capacity, exploration budgets or omit fixed-RIS control baselines."),
        ("Motivation:", "Fair evaluation under strict slot budgets is essential before deploying adaptive DRL controllers for indoor physical-layer optical security."),
        ("Project Scope:", "Includes finite-aperture RIS physics, 90 matched CNN\u2013DND runs (2k/5k/10k slots), statistical tests, geometry-transfer probes and an interactive 3D simulator; excludes physical LED hardware."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11), rows):
        set_lead_bullet(s[box_idx], lead, body, size=16, height=0.84)


def populate_slide_5(slide):
    s = slide.shapes
    rows = [
        ("Aim:", "Design and benchmark a discrete CNN\u2013DND controller comparing No-RIS, Fixed-RIS and Joint RIS/FJ policies under matched training budgets."),
        ("Objective 1 (Channel & RIS Model):", "Simulate a 5 m \u00d7 5 m \u00d7 3 m indoor VLC link combining Lambertian LoS propagation and 3\u00d73 Gauss\u2013Legendre specular mirror reflections."),
        ("Objective 2 (Matched DRL Control):", "Train identical 11-frame CNN\u2013DND agents (497,000 parameters) across 2k, 5k and 10k slots over 10 random seeds per scheme."),
        ("Objective 3 (Verification & Diagnostics):", "Evaluate frozen greedy policies, Holm-adjusted paired CIs, zero-shot user-movement transfer and calibrated 4-PAM BER feasibility."),
        ("Expected Outcome:", "Quantified secrecy and utility trade-offs across 90 reproducible runs, verified by 98 unit tests and a live 3D web visualization."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11, 13), rows):
        set_lead_bullet(s[box_idx], lead, body, size=15, height=0.82)


def populate_slide_6(slide):
    s = slide.shapes
    s[5].left = Inches(1.08)
    s[5].top = Inches(1.68)
    s[5].width = Inches(11.18)
    s[5].height = Inches(0.42)
    set_shape_paragraphs(
        s[5],
        [[("Summary of representative physical-layer security, optical RIS and DRL studies motivating this project:", True, NAVY, 14)]],
    )

    headers = ["Study", "Control / Method", "Key Contribution", "Identified Gap"]
    rows = [
        ["Mostafa & Lampe [11, 12]", "Friendly jamming & zero-forcing", "Established artificial optical noise for secrecy rate enhancement", "Static channel assumptions; no optical RIS reflection"],
        ["Cho et al. [14]", "Joint LED beamforming & jamming", "Quantified spatial dependence of Eve-to-Alice proximity", "No reconfigurable mirror steering or online learning"],
        ["Abdelhady et al. [19]", "Radiance-based mirror-array RIS", "Showed mirror arrays focus optical beams vs. metasurfaces", "Focuses on steady-state channel optics without DRL control"],
        ["Qian et al. [35]", "Discrete mirror-array RIS secrecy", "Demonstrated optical RIS redirection boosts secrecy rate", "Iterative offline solver; unsuitable for slot-by-slot DRL"],
        ["Saifaldeen [38] / Liu [17, 39]", "CNN\u2013DND & RIS-assisted DRL", "Real-time discrete control over noisy VLC observations", "Lacks matched-budget Fixed vs. Joint parity & transfer checks"],
    ]

    table_shape = slide.shapes.add_table(len(rows) + 1, 4, Inches(1.08), Inches(2.15), Inches(11.18), Inches(4.05))
    table = table_shape.table
    col_widths = [Inches(2.35), Inches(2.55), Inches(3.25), Inches(3.03)]
    for ci, w in enumerate(col_widths):
        table.columns[ci].width = w

    for ci, h in enumerate(headers):
        style_table_cell(table.cell(0, ci), h, bold=True, font_size=12, color=WHITE, bg_color=NAVY)
    for ri, row in enumerate(rows, start=1):
        bg = ROW_WHITE if ri % 2 == 1 else ROW_ALT
        for ci, val in enumerate(row):
            style_table_cell(table.cell(ri, ci), val, bold=(ci == 0), font_size=11, color=DARK_SLATE, bg_color=bg)


def populate_slide_7(slide):
    s = slide.shapes
    rows = [
        ("Observed Gap:", "Prior VLC studies rarely separate optical RIS physical benefits from the sample-complexity penalty of expanding discrete actions from 625 to 3,125."),
        ("Proposed Approach:", "Evaluate No-RIS (625 acts), Fixed-RIS q=1 (625 acts) and Joint RIS/FJ (3,125 acts) using an identical CNN\u2013DND architecture across matched budgets."),
        ("Key Contribution 1:", "Integrated finite-aperture Sutherland\u2013Hodgman clipped RIS optics with a unified slot-by-slot simulator and interactive 3D engine."),
        ("Key Contribution 2:", "Audited finite-grid oracle bounds (U* = 0.9959, R_s* = 1.8413 bps/Hz at q=1) alongside matched 90-run exploration diagnostics."),
        ("Validation:", "100% deterministic policy replay (< 10^-10 drift over 90,000 slots), Holm multiplicity correction, zero-shot transfer and 300k-symbol 4-PAM checks."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11, 13), rows):
        set_lead_bullet(s[box_idx], lead, body, size=15, height=0.82)


def populate_slide_8(slide):
    s = slide.shapes
    # Repurpose TextBox 6 as clean section header above diagram inside card
    s[5].left = Inches(1.08)
    s[5].top = Inches(1.66)
    s[5].width = Inches(11.18)
    s[5].height = Inches(0.38)
    set_shape_paragraphs(
        s[5],
        [[("Four-stage simulation and matched CNN\u2013DND discrete control pipeline:", True, NAVY, 14)]],
    )
    fig_path = ROOT / "manuscript" / "research_draft_v2" / "figures" / "fig_control_workflow.png"
    # 2555x1256 -> width 7.40 yields height 3.64
    slide.shapes.add_picture(str(fig_path), Inches(1.08), Inches(2.22), width=Inches(7.35))

    add_textbox(
        slide,
        8.60,
        2.10,
        3.68,
        4.15,
        [
            [("1. Optical Channel Physics: ", True, NAVY, 13),
             ("Computes direct Lambertian gain plus 3\u00d73 quadrature RIS mirror reflections (0.159 m square facets).", False, DARK_SLATE, 12)],
            [("2. Objective Formulation: ", True, NAVY, 13),
             ("Secrecy R_s = max(0, B \u2212 L_E); utility U = R_s \u2212 3.5 p_B \u2212 0.4 ||w||_1 balances rate, BER and L1 cost.", False, DARK_SLATE, 12)],
            [("3. CNN\u2013DND Control: ", True, NAVY, 13),
             ("Zero-pads last m0=11 state frames into an 11\u00d711 tensor (497k params) \u2192 180-D key; SGD (lr=0.01) + DND.", False, DARK_SLATE, 12)],
            [("4. Frozen Evaluation: ", True, NAVY, 13),
             ("Tests saved checkpoints greedily (\u03b5 = 0) over 1,000 independent slots per run.", False, DARK_SLATE, 12)],
        ],
        line_spacing=1.15,
        space_after_pt=8,
    )


def populate_slide_9(slide):
    s = slide.shapes
    s[5].left = Inches(1.08)
    s[5].top = Inches(1.66)
    s[5].width = Inches(11.18)
    s[5].height = Inches(0.38)
    set_shape_paragraphs(
        s[5],
        [[("Interactive 3D room simulator and modular software architecture:", True, NAVY, 14)]],
    )
    demo_img = ROOT / "supervisor_package" / "figures" / "demo_3d_nominal.png"
    # 1600x1000 -> width 6.30 gives height 3.94
    slide.shapes.add_picture(str(demo_img), Inches(1.08), Inches(2.12), width=Inches(6.25))

    add_textbox(
        slide,
        7.55,
        2.06,
        4.72,
        4.20,
        [
            [("Indoor Study Room: ", True, NAVY, 13),
             ("5 m \u00d7 5 m \u00d7 3 m enclosure; central LED Alice (2.5, 2.5, 3.0) m; nominal Bob (1.5, 2.5, 0.85) m; Eve (3.8, 2.5, 0.85) m.", False, DARK_SLATE, 12)],
            [("4-LED Friendly Jammers: ", True, NAVY, 13),
             ("Corner fixtures weighted from {\u22121, \u22120.5, 0, +0.5, +1}^4 (625 beamformer combinations).", False, DARK_SLATE, 12)],
            [("6-Facet South-Wall RIS: ", True, NAVY, 13),
             ("Centered at (2.5, 0.25, 2.6) m; five codebook states q \u2208 {0: Stowed, 1: Bob, 2: Mid-Bob, 3: Mid-Eve, 4: Eve}.", False, DARK_SLATE, 12)],
            [("Live 3D Engine (Left): ", True, NAVY, 13),
             ("Real-time Python HTTP + HTML5 Canvas 3D simulator showing active preset coordinates, mirror tilts and ray links.", False, DARK_SLATE, 12)],
        ],
        line_spacing=1.14,
        space_after_pt=7,
    )


def populate_slide_10(slide):
    s = slide.shapes
    rows = [
        ("Computing Platform:", "Windows 64-bit multi-worker execution (--workers 2, single BLAS/Torch thread per process, ~400 MB RAM/worker)."),
        ("Software & Frameworks:", "Python, PyTorch (497k-param FeatureCNN + SGD lr=0.01), NumPy, SciPy, Matplotlib and Python HTTP + HTML5 Canvas 3D UI."),
        ("Experimental Matrix:", "90 matched runs (3 schemes \u00d7 3 budgets {2k, 5k, 10k} \u00d7 10 seeds {42..51}) plus 1,000 greedy slots/run (90,000 slots total)."),
        ("Engineering Highlights:", "Sutherland\u2013Hodgman polygon mirror clipping, atomic checkpoint writes (.pt + .json) and 98 passing automated unit tests."),
        ("Team Contributions:", "Optical RIS channel model (Mahidul); CNN\u2013DND training pipeline (Amit); stats & 4-PAM audit (Atikur); 3D server & docs (Samiur)."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11, 13), rows):
        set_lead_bullet(s[box_idx], lead, body, size=15, height=0.82)


def populate_slide_11(slide):
    s = slide.shapes
    # Remove default instruction text in SH5 and repurpose as bottom finding caption
    s[5].left = Inches(1.05)
    s[5].top = Inches(5.88)
    s[5].width = Inches(11.25)
    s[5].height = Inches(0.36)
    set_shape_paragraphs(
        s[5],
        [[("Key Contrast at 10k Slots (df=9): ", True, NAVY, 11),
          ("Joint vs. Fixed RIS \u0394U = +0.0183 (p=0.8289), \u0394R_s = \u22120.0817 bps/Hz (p=0.4182)  |  Fixed vs. No-RIS \u0394U = +0.2051 (p=0.00034).", False, DARK_SLATE, 11)]],
        align=PP_ALIGN.CENTER,
    )

    fig1 = ROOT / "manuscript" / "research_draft_v2" / "figures" / "fig1_budget_convergence.png"
    fig2 = ROOT / "manuscript" / "research_draft_v2" / "figures" / "fig2_budget_paired_differences.png"
    # 1520x620 -> w=5.45 -> h=2.22; 1520x586 -> w=5.45 -> h=2.10
    slide.shapes.add_picture(str(fig1), Inches(1.08), Inches(1.66), width=Inches(5.45))
    slide.shapes.add_picture(str(fig2), Inches(6.78), Inches(1.68), width=Inches(5.45))

    headers = ["Scheme (10,000 Slots)", "Actions", "Mean Utility \u00b1 SE", "Mean Secrecy (bps/Hz)", "Coverage", "Runtime (s)"]
    rows = [
        ["No RIS Baseline (q=0)", "625", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "45.36%", "1781.7"],
        ["Fixed RIS (q=1)", "625", "0.7056 \u00b1 0.0632", "1.5656 \u00b1 0.0766", "41.30%", "1608.2"],
        ["Joint RIS/FJ (q \u2208 {0..4})", "3,125", "0.7239 \u00b1 0.0784", "1.4839 \u00b1 0.0598", "9.11%", "1632.2"],
    ]
    tbl_shape = slide.shapes.add_table(4, 6, Inches(1.05), Inches(4.00), Inches(11.25), Inches(1.70))
    tbl = tbl_shape.table
    widths = [Inches(2.55), Inches(1.10), Inches(2.25), Inches(2.55), Inches(1.35), Inches(1.45)]
    for ci, w in enumerate(widths):
        tbl.columns[ci].width = w
    for ci, h in enumerate(headers):
        style_table_cell(tbl.cell(0, ci), h, bold=True, font_size=11, color=WHITE, bg_color=NAVY, align=PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT)
    for ri, row in enumerate(rows, start=1):
        bg = ROW_WHITE if ri % 2 == 1 else ROW_ALT
        for ci, val in enumerate(row):
            style_table_cell(tbl.cell(ri, ci), val, bold=(ci == 0), font_size=11, color=DARK_SLATE, bg_color=bg, align=PP_ALIGN.CENTER if ci > 0 else PP_ALIGN.LEFT)


def populate_slide_12(slide):
    s = slide.shapes
    rows = [
        ("What Worked Well:", "Optical RIS mirror steering raised mean utility over No-RIS by +0.2051 (Fixed) and +0.2234 (Joint) by enhancing Bob and directing jamming toward Eve."),
        ("Challenges Encountered:", "Even at 10,000 training slots, Joint RIS covered only 9.11% of its 3,125 actions versus 41.30% in Fixed RIS, falling below the q=1 oracle (U* = 0.9959)."),
        ("Known Limitations:", "Nominal-trained policies degraded under zero-shot receiver movement (U = \u22120.7876 to \u22120.5608); 4-PAM QoS failed at 10 dB SNR and required 20\u201330 dB."),
        ("Key Engineering Insights:", "Unfactored discrete RL suffers under 5\u00d7 action expansion; independent replay, Holm correction and shifted-geometry tests prevented overstating joint gains."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11), rows):
        set_lead_bullet(s[box_idx], lead, body, size=15, height=0.84)


def populate_slide_13(slide):
    s = slide.shapes
    rows = [
        ("Conclusion:", "Built a physics-accurate Optical RIS + Friendly Jamming VLC testbed and matched CNN\u2013DND controller validated across 90 training runs and 98 tests."),
        ("Major Outcome:", "Confirmed strong Optical RIS secrecy gains (1.5656 bps/Hz fixed, 1.4839 bps/Hz joint vs. 1.3205 baseline) with statistically matched fixed vs. joint utility."),
        ("Future Enhancement 1:", "Factorize jammer weight selection and RIS orientation into hierarchical actor-critic policies trained across randomized user locations."),
        ("Future Enhancement 2:", "Prototype an indoor visible-light hardware benchtop using steerable MEMS/servo mirrors and photodiode receivers to verify BER limits."),
    ]
    for box_idx, (lead, body) in zip((5, 7, 9, 11), rows):
        set_lead_bullet(s[box_idx], lead, body, size=15, height=0.84)


def populate_slide_14(slide):
    s = slide.shapes
    s[5].left = Inches(1.08)
    s[5].top = Inches(1.66)
    s[5].width = Inches(11.18)
    s[5].height = Inches(0.36)
    set_shape_paragraphs(
        s[5],
        [[("Core IEEE references (complete numbered bibliography [1]\u2013[44] is provided in the Project Report):", True, NAVY, 13)]],
    )

    left_refs = [
        "[1] P. H. Pathak et al., \"Visible Light Communication, Networking, and Sensing: A Survey, Potential and Challenges,\" IEEE Commun. Surv. Tut., vol. 17, no. 4, pp. 2047\u20132077, 2015.",
        "[6] A. D. Wyner, \"The Wire-Tap Channel,\" Bell Syst. Tech. J., vol. 54, no. 8, pp. 1355\u20131387, 1975.",
        "[11] A. Mostafa and L. Lampe, \"Securing Visible Light Communications via Friendly Jamming,\" in Proc. IEEE Globecom Wkshps, 2014, pp. 524\u2013529.",
        "[12] A. Mostafa and L. Lampe, \"Physical-Layer Security for MISO Visible Light Communication Channels,\" IEEE J. Sel. Areas Commun., vol. 33, no. 9, pp. 1806\u20131818, 2015.",
        "[14] S. Cho, G. Chen, and J. P. Coon, \"Enhancement of Physical Layer Security With Simultaneous Beamforming and Jamming for VLC Systems,\" IEEE TIFS, vol. 14, no. 10, 2019.",
        "[17] S. Liu et al., \"Smart Jamming for Secrecy: DRL Enabled Secure Visible Light Communication,\" IEEE Trans. Wireless Commun., vol. 23, no. 12, pp. 17915\u201317928, 2024.",
    ]
    right_refs = [
        "[18] A. Pritzel et al., \"Neural Episodic Control,\" in Proc. ICML, vol. 70, pp. 2827\u20132836, 2017.",
        "[19] A. M. Abdelhady et al., \"Visible Light Communications via Intelligent Reflecting Surfaces: Metasurfaces vs Mirror Arrays,\" IEEE OJ-COMS, vol. 2, pp. 1\u201320, 2021.",
        "[35] L. Qian, X. Chi, L. Zhao, and A. Chaaban, \"Secure Visible Light Communications via Intelligent Reflecting Surfaces,\" in Proc. IEEE ICC, 2021, pp. 1\u20136.",
        "[38] D. A. Saifaldeen et al., \"DRL-Based IRS-Assisted Secure Visible Light Communications,\" IEEE Photonics J., vol. 14, no. 6, pp. 1\u20139, 2022.",
        "[39] S. Liu et al., \"Optical Reflecting Intelligent Surface-Assisted Secure VLC: An Inverse Pre-Reflection Model-Driven DRL Approach,\" IEEE Trans. Wireless Commun., vol. 25, 2026.",
        "[43] I. E. Sutherland and G. W. Hodgman, \"Reentrant Polygon Clipping,\" Commun. ACM, vol. 17, no. 1, pp. 32\u201342, 1974.  |  [44] S. Holm, Scand. J. Stat., 1979.",
    ]
    add_textbox(
        slide,
        1.08,
        2.10,
        5.45,
        4.15,
        [[(r, False, DARK_SLATE, 10.5)] for r in left_refs],
        line_spacing=1.15,
        space_after_pt=6,
    )
    add_textbox(
        slide,
        6.78,
        2.10,
        5.48,
        4.15,
        [[(r, False, DARK_SLATE, 10.5)] for r in right_refs],
        line_spacing=1.15,
        space_after_pt=6,
    )


def populate_slide_15(slide):
    s = slide.shapes
    s[5].top = Inches(5.48)
    s[5].width = Inches(11.40)
    s[5].height = Inches(0.65)
    set_shape_paragraphs(
        s[5],
        [
            [(PROJECT_TITLE, True, NAVY, 15)],
            [("Mahidul Ahasan  \u2022  Atikur Rahman  \u2022  Md Amit Hasan Robi  \u2022  Md Samiur Rahman Tanim", False, DARK_SLATE, 13)],
        ],
        line_spacing=1.15,
        space_after_pt=3,
    )
    s[6].top = Inches(6.22)
    s[6].width = Inches(11.40)
    set_shape_paragraphs(
        s[6],
        [[("Supervisor: Dr. Rima Deka (Faculty of Computer Science & Engineering)  \u2022  Department of Computer Science & Engineering  \u2022  Assam down town University", False, MUTED_SLATE, 12)]],
    )


def build_presentation():
    shutil.copy2(TEMPLATE_PPTX, OUT_PPTX)
    prs = Presentation(str(OUT_PPTX))
    handlers = [
        populate_slide_1,
        populate_slide_2,
        populate_slide_3,
        populate_slide_4,
        populate_slide_5,
        populate_slide_6,
        populate_slide_7,
        populate_slide_8,
        populate_slide_9,
        populate_slide_10,
        populate_slide_11,
        populate_slide_12,
        populate_slide_13,
        populate_slide_14,
        populate_slide_15,
    ]
    for slide, fn in zip(prs.slides, handlers):
        fn(slide)
    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    build_presentation()
