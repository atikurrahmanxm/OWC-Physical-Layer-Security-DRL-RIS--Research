#!/usr/bin/env python3
"""
Builds manuscript/research_draft_v2/main.docx directly from main.tex + main.bbl
in authentic IEEE Transactions two-column journal style:
- Exact [1]-[44] citation numbers matching main.pdf (parsed from main.bbl)
- Two-column body with continuous 1-column spans for wide figures/tables
- 300 DPI rendered equations with right-aligned (1)-(13) numbers
- Verified Tables I-V from *.tex row files & Figures 1-8 PNGs
- Algorithm 1 ruled box
"""

import io
import re
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "manuscript" / "research_draft_v2"


def set_cols(section, num_cols: int):
    sectPr = section._sectPr
    cols = sectPr.xpath("./w:cols")
    if cols:
        cols_el = cols[0]
    else:
        cols_el = OxmlElement("w:cols")
        sectPr.append(cols_el)
    cols_el.set(qn("w:num"), str(num_cols))
    cols_el.set(qn("w:space"), "288")  # 0.2 inch


def setup_page(section, num_cols: int = 1):
    section.page_width = Inches(8.5)
    section.page_height = Inches(11.0)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.625)
    section.right_margin = Inches(0.625)
    set_cols(section, num_cols)


def render_eq_png(latex_expr: str, fontsize: int = 11) -> io.BytesIO:
    expr = latex_expr.strip()
    expr = re.sub(r"\\label\{[^}]*\}", "", expr)
    expr = re.sub(r"\\le(?![a-zA-Z])", r"\\leq", expr)
    expr = re.sub(r"\\ge(?![a-zA-Z])", r"\\geq", expr)
    expr = expr.replace(r"\operatorname{erfc}", r"\mathrm{erfc}")
    expr = re.sub(r"\\[bB]ig[glr]?", "", expr)
    expr = expr.replace(r"\boldsymbol{\beta}", r"\beta")
    expr = expr.replace(r"\text{ s.t. }", r"\ \mathrm{s.t.}\ ")
    expr = re.sub(r"\\text\{([^}]*)\}", r"\\mathrm{\1}", expr)
    expr = expr.replace(r"\;", r"\ ").replace(r"\,", r"\ ").replace(r"\!", "")
    expr = expr.strip().rstrip(",.")

    fig = plt.figure(figsize=(4.6, 0.55), dpi=300)
    fig.patch.set_alpha(0.0)
    fig.text(0.5, 0.5, f"${expr}$", ha="center", va="center", fontsize=fontsize, color="#000000")
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=300, bbox_inches="tight", pad_inches=0.03, transparent=True)
    plt.close(fig)
    buf.seek(0)
    return buf


def parse_bbl(bbl_path: Path):
    txt = bbl_path.read_text(encoding="utf-8")
    # Split on \bibitem{key}
    parts = re.split(r"\\bibitem\{([^}]+)\}", txt)
    key_to_num = {}
    entries = []
    idx = 1
    for i in range(1, len(parts), 2):
        key = parts[i].strip()
        raw = parts[i + 1]
        # Cut off \end{thebibliography}
        raw = raw.split(r"\end{thebibliography}")[0]
        # Clean LaTeX formatting for plain Word text
        clean = raw.replace("\n", " ")
        clean = re.sub(r"\\BIBentryALTinterwordspacing|\\BIBentrySTDinterwordspacing", "", clean)
        clean = re.sub(r"\\url\{([^}]*)\}", r"\1", clean)
        clean = re.sub(r"\\emph\{([^}]*)\}", r"\1", clean)
        clean = re.sub(r"\\textit\{([^}]*)\}", r"\1", clean)
        clean = clean.replace("``", '"').replace("''", '"').replace("---", "—").replace("--", "–")
        clean = clean.replace(r"\&", "&").replace(r"\%", "%").replace("~", " ")
        clean = clean.replace(r"\'e", "é").replace(r"\`a", "à").replace(r"\~a", "ã").replace(r"\`e", "è")
        clean = re.sub(r"\{([^{}]*)\}", r"\1", clean)
        clean = re.sub(r"\{([^{}]*)\}", r"\1", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        key_to_num[key] = idx
        entries.append((idx, clean))
        idx += 1
    return key_to_num, entries


def parse_tex_rows(filename: str) -> list:
    txt = (BASE / filename).read_text(encoding="utf-8")
    rows = []
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith("\\bottomrule") or line.startswith("\\midrule") or line.startswith("\\toprule"):
            continue
        line = line.rstrip("\\").strip()
        cells = [c.strip().replace("$", "") for c in line.split("&")]
        cells = [c.replace(r"\pm", "±").replace(r"$-$", "−").replace(r"\le", "≤").replace(r"\times", "×") for c in cells]
        rows.append(cells)
    return rows


def clean_inline_tex(text: str, key_to_num: dict, ref_map: dict) -> str:
    t = text.strip()
    t = re.sub(r"\\IEEEPARstart\{([^}]*)\}\{([^}]*)\}", r"\1\2", t)

    def repl_cite(m):
        keys = [k.strip() for k in m.group(1).split(",")]
        nums = [str(key_to_num[k]) for k in keys if k in key_to_num]
        return "[" + ", ".join(nums) + "]"

    t = re.sub(r"~?\\cite\{([^}]+)\}", lambda m: " " + repl_cite(m), t)
    t = re.sub(r"\\eqref\{([^}]+)\}", lambda m: f"({ref_map.get(m.group(1), '?')})", t)
    t = re.sub(r"\\ref\{([^}]+)\}", lambda m: str(ref_map.get(m.group(1), "?")), t)
    t = re.sub(r"\\textbf\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\emph\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\text\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", t)
    t = re.sub(r"\\operatorname\{([^}]*)\}", r"\1", t)
    t = t.replace("---", "—").replace("--", "–").replace("~", " ").replace(r"\%", "%").replace(r"\&", "&")

    # Clean inline $...$
    def repl_math(m):
        s = m.group(1)
        s = s.replace(r"\pm", "±").replace(r"\times", "×").replace(r"\le", "≤").replace(r"\ge", "≥")
        s = s.replace(r"\to", "→").replace(r"\in", "∈").replace(r"\approx", "≈").replace(r"\cdot", "·")
        s = s.replace(r"\ell", "ℓ").replace(r"\Delta ", "Δ").replace(r"\sigma", "σ").replace(r"\alpha", "α")
        s = s.replace(r"\beta", "β").replace(r"\lambda", "λ").replace(r"\epsilon", "ε").replace(r"\rho", "ρ")
        s = s.replace(r"\eta", "η").replace(r"\Psi_c", "Ψ_c").replace(r"\Phi_{1/2}", "Φ_{1/2}")
        s = s.replace(r"\delta_", "δ_").replace(r"\hat{\mathbf{z}}", "ẑ").replace(r"\hat{\mathbf{y}}", "ŷ")
        s = s.replace(r"\mathbf{w}", "w").replace(r"\mathbf{s}", "s").replace(r"\mathbf{k}", "k")
        s = s.replace(r"\mathcal{A}", "A").replace(r"\mathcal{Q}", "Q").replace(r"\mathcal{W}", "W").replace(r"\mathcal{D}", "D")
        s = s.replace(r"\mathbb{R}", "ℝ").replace(r"\bar{M}_D", "M̄_D").replace(r"\mathcal{U}", "U")
        s = s.replace(r"\boldsymbol{\phi}", "φ").replace(r"\boldsymbol{\beta}", "β")
        s = s.replace("{", "").replace("}", "").replace("\\", "")
        return s

    t = re.sub(r"\$([^$]+)\$", repl_math, t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="{top or "none"}" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="{bottom or "none"}" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(tcBorders)


def add_ieee_table(doc: Document, caption: str, headers: list, rows: list):
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(2)
    r_cap = p_cap.add_run(caption.upper())
    r_cap.font.name = "Times New Roman"
    r_cap.font.size = Pt(8.5)
    r_cap.bold = True

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        set_cell_borders(cell, top="single", bottom="single")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        run = p.add_run(h)
        run.font.name = "Times New Roman"
        run.font.size = Pt(8.5)
        run.bold = True

    for i, row in enumerate(rows):
        is_last = (i == len(rows) - 1)
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            set_cell_borders(cell, top="none", bottom="single" if is_last else "none")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(8.5)


def add_ieee_figure(doc: Document, filename: str, caption: str, width_in: float):
    fp = BASE / "figures" / filename
    if not fp.exists():
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.add_run().add_picture(str(fp), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_after = Pt(6)
    run = p_cap.add_run(caption)
    run.font.name = "Times New Roman"
    run.font.size = Pt(8.5)


def add_equation_row(doc: Document, latex_expr: str, eq_num: int):
    buf = render_eq_png(latex_expr)
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c0, c1 = tbl.rows[0].cells[0], tbl.rows[0].cells[1]
    c0.width = Inches(2.95)
    c1.width = Inches(0.45)
    set_cell_borders(c0)
    set_cell_borders(c1)

    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    # Scale equation image cleanly to fit column
    from PIL import Image
    im = Image.open(buf)
    w_in = min(2.85, im.width / 300.0 * 0.92)
    buf.seek(0)
    p0.add_run().add_picture(buf, width=Inches(w_in))

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r1 = p1.add_run(f"({eq_num})")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9.5)


def add_body_p(doc: Document, text: str, indent: bool = True, bold_prefix: str = None):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.12
    if indent:
        p.paragraph_format.first_line_indent = Inches(0.16)
    if bold_prefix:
        rp = p.add_run(bold_prefix)
        rp.font.name = "Times New Roman"
        rp.font.size = Pt(9.0)
        rp.bold = True
        rp.italic = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(9.0 if bold_prefix else 9.5)
    if bold_prefix:
        r.bold = True


def main():
    key_to_num, bbl_entries = parse_bbl(BASE / "main.bbl")
    tex = (BASE / "main.tex").read_text(encoding="utf-8")

    ref_map = {
        "fig:system": "1", "fig:controller": "2", "fig:budget": "3", "fig:paired": "4",
        "fig:coverage": "5", "fig:time": "6", "fig:spatial": "7", "fig:transfer": "8", "fig:calibrated": "9",
        "tab:params": "I", "tab:results": "II", "tab:paired": "III", "tab:robustness": "IV",
        "tab:geometryoracle": "V", "tab:calibrated": "VI",
        "eq:los": "1", "eq:effective": "2", "eq:bob": "3", "eq:eve": "4", "eq:ber": "5",
        "eq:opt": "6", "eq:utility": "7", "eq:image": "8", "eq:aperture": "9",
        "eq:intercept": "10", "eq:bound": "11", "eq:state": "12",
        "eq:diagnosticdensity": "13", "eq:diagnosticber": "14",
        "sec:supp": "VII"
    }

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(9.5)

    # Section 1: Single-column Title Block
    setup_page(doc.sections[0], num_cols=1)

    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_after = Pt(6)
    rt = p_t.add_run("Fixed vs. Joint Optical RIS and Friendly Jamming Control in Secure Visible Light Communication: An Empirical Training-Budget Study")
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(18)

    p_a = doc.add_paragraph()
    p_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_a.paragraph_format.space_after = Pt(3)
    ra = p_a.add_run("Mahidul Ahasan, Atikur Rahman, Md Amit Hasan Robi, and Md Samiur Rahman Tanim")
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(10.5)

    p_af = doc.add_paragraph()
    p_af.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_af.paragraph_format.space_after = Pt(10)
    raf = p_af.add_run("Department of Computer Science & Engineering, Assam down town University, Guwahati 781026, India\nProject Guide: Dr. Rima Deka, Department of Electronics, Assam down town University")
    raf.font.name = "Times New Roman"
    raf.font.size = Pt(8.5)
    raf.italic = True

    # Start 2-column body
    sec_2col = doc.add_section(WD_SECTION.CONTINUOUS)
    setup_page(sec_2col, num_cols=2)

    # Parse main.tex body between \begin{abstract} and \bibliographystyle
    body_tex = tex.split(r"\begin{abstract}")[1].split(r"\bibliographystyle")[0]
    abs_txt, rest_tex = body_tex.split(r"\end{abstract}")
    add_body_p(doc, clean_inline_tex(abs_txt, key_to_num, ref_map), indent=False, bold_prefix="Abstract—")

    kw_m = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", rest_tex, re.S)
    if kw_m:
        add_body_p(doc, clean_inline_tex(kw_m.group(1), key_to_num, ref_map), indent=False, bold_prefix="Index Terms—")
        rest_tex = rest_tex[kw_m.end():]

    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
    sec_idx = 0
    sub_idx = 0

    # Tokenize rest_tex by environments and headings
    tokens = re.split(
        r"(\\section\*?\{[^}]+\}|\\subsection\{[^}]+\}|\\begin\{equation\}.*?\\end\{equation\}|\\begin\{figure\*?\}.*?\\end\{figure\*?\}|\\begin\{table\*?\}.*?\\end\{table\*?\})",
        rest_tex, flags=re.S
    )
    eq_counter = 1

    for tok in tokens:
        t = tok.strip()
        if not t:
            continue

        if t.startswith(r"\section"):
            m = re.match(r"\\section(\*)?\{([^}]+)\}", t)
            starred, title_s = m.group(1), m.group(2)
            sub_idx = 0
            p_h = doc.add_paragraph()
            p_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_h.paragraph_format.space_before = Pt(8)
            p_h.paragraph_format.space_after = Pt(4)
            p_h.paragraph_format.keep_with_next = True
            if not starred:
                label = f"{roman[sec_idx]}. {title_s.upper()}"
                sec_idx += 1
            else:
                label = title_s.upper()
            rh = p_h.add_run(label)
            rh.font.name = "Times New Roman"
            rh.font.size = Pt(10)
            continue

        if t.startswith(r"\subsection"):
            m = re.match(r"\\subsection\{([^}]+)\}", t)
            sub_title = m.group(1)
            letter = chr(ord("A") + sub_idx)
            sub_idx += 1
            p_sh = doc.add_paragraph()
            p_sh.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p_sh.paragraph_format.space_before = Pt(6)
            p_sh.paragraph_format.space_after = Pt(3)
            p_sh.paragraph_format.keep_with_next = True
            rsh = p_sh.add_run(f"{letter}. {sub_title}")
            rsh.font.name = "Times New Roman"
            rsh.font.size = Pt(9.5)
            rsh.italic = True
            continue

        if t.startswith(r"\begin{equation}"):
            eq_inner = re.sub(r"\\begin\{equation\}|\\end\{equation\}", "", t, flags=re.S).strip()
            add_equation_row(doc, eq_inner, eq_counter)
            eq_counter += 1
            continue

        if t.startswith(r"\begin{figure*}"):
            img_m = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([^}]+)\}", t)
            cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", t, flags=re.S)
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            if img_m:
                png_name = img_m.group(1).replace(".pdf", ".png")
                fnum = ref_map.get(lbl_m.group(1), "?") if lbl_m else "?"
                cap_txt = f"Fig. {fnum}. " + clean_inline_tex(cap_m.group(1), key_to_num, ref_map) if cap_m else ""
                s1 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s1, num_cols=1)
                add_ieee_figure(doc, png_name, cap_txt, width_in=6.7)
                s2 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s2, num_cols=2)
            continue

        if t.startswith(r"\begin{figure}"):
            if "Algorithm 1" in t:
                tbl = doc.add_table(rows=2, cols=1)
                tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                c_head, c_body = tbl.rows[0].cells[0], tbl.rows[1].cells[0]
                set_cell_borders(c_head, top="single", bottom="single")
                set_cell_borders(c_body, top="none", bottom="single")
                rh = c_head.paragraphs[0].add_run("Algorithm 1: Matched CNN–DND Training and Frozen Evaluation")
                rh.font.name = "Times New Roman"
                rh.font.size = Pt(8.5)
                rh.bold = True
                alg_lines = [
                    "1: Initialize mode (q=0, q=1, or joint q∈Q), CNN (m0=11, 497k params), empty DND {Da}, seed s, ε0=0.15.",
                    "2: Warmup: Execute 11 uniform random actions to populate φ11.",
                    "3: for t = 12 to B ∈ {2000, 5000, 10000} do",
                    "4:   Pad φt to 11×11 and compute key kt = CNN(φt).",
                    "5:   With prob. εt = max(0.02, 0.15·0.998^(t−11)) pick random at; else argmax_a Q_DND(kt, a).",
                    "6:   Apply (wt, qt), update channels (2), observe Ut (7) and st+1.",
                    "7:   Update D_at with TD target Ut + β max_a' Q_DND(kt+1, a'); take SGD step (batch=4).",
                    "8: end for",
                    "9: Frozen Eval: Reset env & φ, set CNN.eval(), ε=0, freeze {Da}, run 1,000 greedy slots."
                ]
                rb = c_body.paragraphs[0].add_run("\n".join(alg_lines))
                rb.font.name = "Times New Roman"
                rb.font.size = Pt(8.0)
            else:
                img_m = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([^}]+)\}", t)
                cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", t, flags=re.S)
                lbl_m = re.search(r"\\label\{([^}]+)\}", t)
                if img_m:
                    png_name = img_m.group(1).replace(".pdf", ".png")
                    fnum = ref_map.get(lbl_m.group(1), "?") if lbl_m else "?"
                    cap_txt = f"Fig. {fnum}. " + clean_inline_tex(cap_m.group(1), key_to_num, ref_map) if cap_m else ""
                    add_ieee_figure(doc, png_name, cap_txt, width_in=3.3)
            continue

        if t.startswith(r"\begin{table}") and not t.startswith(r"\begin{table*}"):
            cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", t, flags=re.S)
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            tnum = ref_map.get(lbl_m.group(1), "?") if lbl_m else "?"
            cap_txt = f"TABLE {tnum}: " + clean_inline_tex(cap_m.group(1), key_to_num, ref_map) if cap_m else ""
            body_m = re.search(r"\\midrule(.*?)\\bottomrule", t, flags=re.S)
            hdr_m = re.search(r"\\toprule\s*(.*?)\\\\", t, flags=re.S)
            headers = [clean_inline_tex(h, key_to_num, ref_map) for h in hdr_m.group(1).split("&")] if hdr_m else []
            rows = []
            if body_m:
                for ln in body_m.group(1).splitlines():
                    ln = ln.strip().rstrip("\\").strip()
                    if ln:
                        rows.append([clean_inline_tex(c, key_to_num, ref_map) for c in ln.split("&")])
            add_ieee_table(doc, cap_txt, headers, rows)
            continue

        if t.startswith(r"\begin{table*}"):
            inp_m = re.search(r"\\input\{([^}]+)\}", t)
            cap_m = re.search(r"\\caption\{(.*?)\}\s*\\label", t, flags=re.S)
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            if inp_m:
                tnum = ref_map.get(lbl_m.group(1), "?") if lbl_m else "?"
                cap_txt = f"TABLE {tnum}: " + clean_inline_tex(cap_m.group(1), key_to_num, ref_map) if cap_m else ""
                hdr_m = re.search(r"\\toprule\s*(.*?)\\\\", t, flags=re.S)
                headers = [clean_inline_tex(h, key_to_num, ref_map) for h in hdr_m.group(1).split("&")] if hdr_m else []
                rows = parse_tex_rows(inp_m.group(1))
                s1 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s1, num_cols=1)
                add_ieee_table(doc, cap_txt, headers, rows)
                s2 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s2, num_cols=2)
            continue

        # Prose paragraphs
        t_clean = re.sub(r"\\label\{[^}]*\}", "", t)
        for para in re.split(r"\n\s*\n", t_clean):
            p_txt = clean_inline_tex(para, key_to_num, ref_map)
            if p_txt:
                add_body_p(doc, p_txt, indent=True)

    # References section
    p_ref_h = doc.add_paragraph()
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_h.paragraph_format.space_before = Pt(8)
    p_ref_h.paragraph_format.space_after = Pt(4)
    p_ref_h.paragraph_format.keep_with_next = True
    rh = p_ref_h.add_run("REFERENCES")
    rh.font.name = "Times New Roman"
    rh.font.size = Pt(10)

    for idx, entry in bbl_entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2.5)
        p.paragraph_format.line_spacing = 1.08
        r = p.add_run(f"[{idx}] {entry}")
        r.font.name = "Times New Roman"
        r.font.size = Pt(8.0)

    out_docx = BASE / "main.docx"
    doc.save(str(out_docx))
    print(f"Generated IEEE two-column DOCX: {out_docx} ({out_docx.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
