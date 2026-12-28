"""Build manuscript/research_draft_v2/evaluation.docx directly aligned with main.pdf."""

from __future__ import annotations

import copy
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "manuscript" / "research_draft_v2"
OUT_DOCX = OUT_DIR / "evaluation.docx"
FIGS = OUT_DIR / "figures"
DEMO_FIG = ROOT / "supervisor_package" / "figures" / "demo_3d_nominal.png"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

NAVY = RGBColor(0x1B, 0x2A, 0x6B)
DARK = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x4B, 0x55, 0x63)

CONTENT_WIDTH_IN = 6.70  # 8.5 - 0.9 - 0.9


def find_pandoc() -> Path:
    for p in (
        Path(r"C:\Users\victu\AppData\Local\Pandoc\pandoc.exe"),
        Path(r"C:\Program Files\Pandoc\pandoc.exe"),
    ):
        if p.exists():
            return p
    raise FileNotFoundError("pandoc.exe not found")


def set_omath_font_size(omath_el: etree._Element, half_pts: int = 21) -> etree._Element:
    el = copy.deepcopy(omath_el)
    for r in el.findall(f".//{{{M_NS}}}r"):
        rPr = r.find(f"{{{W_NS}}}rPr")
        if rPr is None:
            rPr = etree.Element(f"{{{W_NS}}}rPr")
            m_rPr = r.find(f"{{{M_NS}}}rPr")
            if m_rPr is not None:
                m_rPr.addnext(rPr)
            else:
                r.insert(0, rPr)
        for tag in ("sz", "szCs"):
            sub = rPr.find(f"{{{W_NS}}}{tag}")
            if sub is None:
                sub = etree.SubElement(rPr, f"{{{W_NS}}}{tag}")
            sub.set(f"{{{W_NS}}}val", str(half_pts))
    return el


def batch_convert_display_math(exprs: list[str]) -> dict[str, etree._Element]:
    pandoc = find_pandoc()
    lines = [r"\documentclass{article}", r"\usepackage{amsmath,amssymb}", r"\begin{document}"]
    for i, expr in enumerate(exprs):
        lines.append(f"DISPSTART{i:04d}DISPEND")
        lines.append("\\[\n" + expr.strip() + "\n\\]")
    lines.append(r"\end{document}")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        tex_path = td_path / "math.tex"
        docx_path = td_path / "math.docx"
        tex_path.write_text("\n\n".join(lines), encoding="utf-8")
        res = subprocess.run(
            [str(pandoc), str(tex_path), "--from=latex", "--to=docx", "-o", str(docx_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        if "Could not convert TeX math" in res.stderr:
            raise RuntimeError(f"Pandoc math warning: {res.stderr}")
        with zipfile.ZipFile(docx_path) as zf:
            xml_bytes = zf.read("word/document.xml")

    root = etree.fromstring(xml_bytes)
    body = root.find(f"{{{W_NS}}}body")
    paras = body.findall(f"{{{W_NS}}}p")
    out: dict[str, etree._Element] = {}
    idx = 0
    while idx < len(paras):
        txt = "".join(paras[idx].itertext())
        m = re.search(r"DISPSTART(\d{4})DISPEND", txt)
        if m and idx + 1 < len(paras):
            orig = exprs[int(m.group(1))]
            omath_para = paras[idx + 1].find(f"{{{M_NS}}}oMathPara")
            if omath_para is None:
                omath = paras[idx + 1].find(f"{{{M_NS}}}oMath")
                if omath is not None:
                    omath_para = etree.Element(f"{{{M_NS}}}oMathPara")
                    omath_para.append(copy.deepcopy(omath))
            if omath_para is None:
                raise RuntimeError(f"Missing oMathPara for: {orig}")
            out[orig] = set_omath_font_size(copy.deepcopy(omath_para), half_pts=21)
            idx += 2
            continue
        idx += 1
    assert len(out) == len(exprs)
    return out


def set_cell_margins(cell, top=60, bottom=60, left=95, right=95):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_shading(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))


def set_table_borders(table, border_color: str = "CBD5E1"):
    tblPr = table._tbl.tblPr
    tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="1B2A6B"/>'
            f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B2A6B"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
    )


def remove_table_borders(table):
    table._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
            '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
            "</w:tblBorders>"
        )
    )


def add_page_number_field(p):
    for fld_type, text in (("begin", None), ("instr", " PAGE "), ("separate", None), ("disp", "1"), ("end", None)):
        r = p.add_run()
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.5)
        r.font.color.rgb = MUTED
        if fld_type in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fld_type)
            r._r.append(fc)
        elif fld_type == "instr":
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = text
            r._r.append(it)
        else:
            r.text = text


def configure_document(doc: Document):
    sec = doc.sections[0]
    sec.page_width = Inches(8.5)
    sec.page_height = Inches(11.0)
    sec.left_margin = Inches(0.90)
    sec.right_margin = Inches(0.90)
    sec.top_margin = Inches(0.80)
    sec.bottom_margin = Inches(0.80)
    sec.different_first_page_header_footer = True

    # Running header (pages 2+)
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    hr = hp.add_run("Optical RIS & Friendly Jamming in Secure VLC  |  System & Evaluation Study")
    hr.font.name = "Times New Roman"
    hr.font.size = Pt(9)
    hr.font.color.rgb = MUTED

    # Running footer with page number
    for footer in (sec.first_page_footer, sec.footer):
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r0 = fp.add_run("Department of Computer Science & Engineering, Assam down town University   |   Page ")
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(9.5)
        r0.font.color.rgb = MUTED
        add_page_number_field(fp)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11.0)
    normal.font.color.rgb = DARK


def add_title_banner(doc: Document):
    p_tag = doc.add_paragraph()
    p_tag.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tag.paragraph_format.space_before = Pt(0)
    p_tag.paragraph_format.space_after = Pt(4)
    rt = p_tag.add_run("TECHNICAL EVALUATION & ANALYTICAL WALKTHROUGH")
    rt.bold = True
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(10)
    rt.font.color.rgb = RGBColor(0xB4, 0x7B, 0x00)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    p_title.paragraph_format.line_spacing = 1.12
    r1 = p_title.add_run("Fixed vs. Joint Optical RIS and Friendly Jamming Control in Secure Visible Light Communication")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(16.0)
    r1.font.color.rgb = NAVY

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(3)
    ra = p_auth.add_run("Atikur Rahman, Md Samiur Rahman Tanim, Mahidul Ahasan, and Md Amit Hasan Robi")
    ra.bold = True
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(11.0)
    ra.font.color.rgb = DARK

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(10)
    p_aff.paragraph_format.line_spacing = 1.12
    rf = p_aff.add_run(
        "Department of Computer Science and Engineering, Assam down town University, Guwahati 781026, India\n"
        "Supervisor: Dr. Rima Deka, Assistant Professor, Faculty of Computer Science & Engineering, Assam down town University"
    )
    rf.font.name = "Times New Roman"
    rf.font.size = Pt(10.0)
    rf.font.color.rgb = MUTED

    # Subtle bottom rule under title banner
    p_rule = doc.add_paragraph()
    p_rule.paragraph_format.space_before = Pt(0)
    p_rule.paragraph_format.space_after = Pt(8)
    p_rule._p.get_or_add_pPr().append(
        parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="10" w:space="1" w:color="1B2A6B"/></w:pBdr>')
    )


def add_section_h1(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(13.0)
    r.font.color.rgb = NAVY
    p._p.get_or_add_pPr().append(
        parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="4" w:space="2" w:color="CBD5E1"/></w:pBdr>')
    )
    return p


def add_section_h2(doc: Document, title: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(11.5)
    r.font.color.rgb = NAVY
    return p


def add_para(doc: Document, text: str, align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after: float = 5.0):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.14
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.8)
    return p


def add_lead_bullet(doc: Document, lead: str, body: str):
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.12
    r1 = p.add_run(lead + " ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10.5)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(body)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10.5)
    return p


def add_callout_box(doc: Document, title: str, text: str, fill_hex: str = "F1F5F9"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Inches(CONTENT_WIDTH_IN)
    set_cell_shading(cell, fill_hex)
    set_cell_margins(cell, top=80, bottom=80, left=130, right=110)
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="1B2A6B"/>'
            f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
            f"</w:tblBorders>"
        )
    )
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.12
    r1 = p.add_run(title + " ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10.2)
    r1.font.color.rgb = NAVY
    r2 = p.add_run(text)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10.2)
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(3)


def add_equation(doc: Document, omml_el: etree._Element, eq_num: int):
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    remove_table_borders(tbl)
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    c0.width = Inches(6.05)
    c1.width = Inches(0.65)
    c0.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(c0, top=30, bottom=30, left=20, right=20)
    set_cell_margins(c1, top=30, bottom=30, left=20, right=10)
    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(1)
    p0.paragraph_format.space_after = Pt(1)
    p0._p.append(copy.deepcopy(omml_el))
    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(1)
    p1.paragraph_format.space_after = Pt(1)
    r = p1.add_run(f"({eq_num})")
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.5)


def add_figure(doc: Document, img_path: Path, fig_num: int, caption: str, width_in: float = 6.10):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(3)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.line_spacing = 1.10
    r1 = p_cap.add_run(f"Figure {fig_num}: ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9.5)
    r1.font.color.rgb = NAVY
    r2 = p_cap.add_run(caption)
    r2.italic = True
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(9.5)
    r2.font.color.rgb = MUTED


def add_table(
    doc: Document,
    tbl_num: int,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    right_cols: set[int] | None = None,
    font_size: float = 9.0,
):
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    r1 = p_cap.add_run(f"Table {tbl_num}: ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(9.8)
    r1.font.color.rgb = NAVY
    r2 = p_cap.add_run(caption)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(9.8)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    rc = right_cols or set()

    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for ci, h in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.width = Inches(col_widths[ci])
        set_cell_shading(cell, "1B2A6B")
        set_cell_margins(cell, top=65, bottom=65, left=80, right=80)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if ci in rc else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for ri, row in enumerate(rows, start=1):
        tbl.rows[ri]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        bg = "F8FAFC" if ri % 2 == 0 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.width = Inches(col_widths[ci])
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=55, bottom=55, left=80, right=80)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if ci in rc else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            if len(rows) <= 8 and ri < len(rows):
                p.paragraph_format.keep_with_next = True
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)


def build_evaluation():
    eq_texs = [
        r"G_{sr}^{\mathrm{dir}} = N_L\frac{(m+1)A_P}{2\pi d_{sr}^2}\cos^m\phi_{sr}\cos\psi_{sr}\,g_c, \quad 0 \le \psi_{sr} \le \Psi_c",
        r"h_{sr}^{\mathrm{dir}} = R_{\mathrm{PD}}\eta G_{sr}^{\mathrm{dir}}, \qquad h_{sr}(q) = h_{sr}^{\mathrm{dir}} + R_{\mathrm{PD}}\eta\sum_{k=1}^{6} G_{srk}^{\mathrm{RIS}}(q)",
        r"B(\mathbf{w}, q) = \frac{1}{2}\log_2\!\left(1 + \frac{2h_{AB}(q)^2 a^2}{\pi\mathrm{e}(\sigma_B^2 + 2b^2 a^2)}\right)",
        r"L_E(\mathbf{w}, q) = \min\!\left\{\log_2\frac{h_{AE}(q)}{e_J} + \frac{e_J}{h_{AE}(q)}\ell,\; \frac{h_{AE}(q)}{e_J}\ell\right\}, \qquad R_s(\mathbf{w}, q) = \max\big(0,\, B(\mathbf{w}, q) - L_E(\mathbf{w}, q)\big)",
        r"p_B(\mathbf{w}, q) = \frac{3}{4}\operatorname{erfc}\!\left(\sqrt{\frac{2P_T\big(h_{AB}(q)+b\big)^2}{5\sigma_B^2}}\right), \qquad P_T = 1.0",
        r"U(\mathbf{w}, q) = R_s(\mathbf{w}, q) - \delta_1 p_B(\mathbf{w}, q) - \delta_2 \sum_{i=1}^{4}|w_i|, \qquad \max_{\pi}\; \mathbb{E}_{\pi}\!\left[\sum_{t=0}^{\infty}\beta^t U(\mathbf{w}_t,q_t)\right]",
        r"\mathbf{S}'_k = \mathbf{S} - 2\big[(\mathbf{S} - \mathbf{M}_k)\cdot\mathbf{n}_k\big]\mathbf{n}_k",
        r"J_{srk} = \int_{\mathcal{C}_{srk}} \frac{m+1}{2\pi L^2} \cos^m\phi' \cos\psi'\,\mathbf{1}_{\mathrm{FOV}}\,dA, \qquad F_{sk} = \int_{\mathcal{T}_k} \frac{m+1}{2\pi d^2} \cos^m\phi\,[\cos\theta]_+\,dA",
        r"G_{srk}^{\mathrm{RIS}}(q) = \rho N_L \min(J_{srk}, F_{sk})",
        r"\mathbf{s}_t = \big[p_{B,t-1},\; R_{s,t-1},\; h_{AB}(q_{t-1}),\; E_{t-1}\big]^T",
        r"p_r(y \mid x) = \frac{1}{2b_r\sigma_r}\int_{-b_r}^{b_r}\varphi\!\left(\frac{y - h_{Ar}(q)x - u}{\sigma_r}\right)du",
        r"P_{b,B} = \frac{1}{8}\sum_{m,n=0}^{3} d_H(\boldsymbol{\beta}_m, \boldsymbol{\beta}_n)\int_{\tau_n}^{\tau_{n+1}} p_B(y \mid x_m)\,dy",
    ]
    omml = batch_convert_display_math(eq_texs)

    doc = Document()
    configure_document(doc)
    add_title_banner(doc)

    # =========================================================================
    # 1. ABSTRACT AND INTRODUCTION
    # =========================================================================
    add_section_h1(doc, "1. Abstract and Introduction")
    add_section_h2(doc, "1.1 Abstract")
    add_para(
        doc,
        "An optical reconfigurable intelligent surface (RIS) can redirect both the transmitted signal and friendly jamming in indoor visible light communication (VLC). We tested whether learning the mirror configuration and jammer weights jointly improves utility over keeping the mirrors aligned with the intended receiver. We extended a deep reinforcement learning (DRL) simulator with a six-facet specular RIS. Across 90 runs, we compared No RIS, Fixed alignment (q = 1), and Joint control using matched network architectures, ten common seeds, and training budgets of 2,000, 5,000, and 10,000 slots. Five mirror configurations expanded the action space from 625 to 3,125 choices. Utility rewarded secrecy and penalized receiver bit errors and jammer amplitude. At 10,000 slots, the mean paired utility difference between Joint and Fixed control was +0.0183 (95% CI [\u22120.1677, +0.2043], unadjusted p = 0.8289). Mean modeled secrecy rates were 1.5656 bps/Hz for Fixed alignment and 1.4839 bps/Hz for Joint control (unadjusted p = 0.4182). Exhaustive enumeration showed that Fixed alignment already attains both the maximum utility (U* = 0.9959) and maximum secrecy rate (R_s* = 1.8413 bps/Hz) on the nominal action grid. Across four altered geometries, frozen policies fell 0.76 to 1.83 utility units below same-geometry grid optima. A separate 4-PAM diagnostic yielded zero secrecy for colocated receivers and 1.65\u20131.73 bits/channel use for separated receivers meeting the BER constraint at 20 and 30 dB reference SNRs."
    )

    add_section_h2(doc, "1.2 Introduction")
    add_para(
        doc,
        "Visible light communication uses indoor Light Emitting Diodes (LEDs) to transmit data while illuminating a room. Because LED beams illuminate broad open spaces, light intended for a legitimate receiver (Bob) also spreads across the floor, allowing a passive eavesdropper (Eve) inside the field of view to intercept optical signals. Physical-layer security (PLS) addresses this exposure directly by exploiting channel differences between Bob and Eve rather than depending purely on cryptographic keys."
    )
    add_para(
        doc,
        "Friendly jamming (FJ) transmits controlled interference from auxiliary ceiling LEDs so Eve's reception degrades while signal distortion at Bob stays minimal. Selecting jammer weights via online deep reinforcement learning lets a controller adapt slot by slot without solving static global optimizations. Following Liu et al. [5], our controller uses a Convolutional Neural Network paired with a Differentiable Neural Dictionary (CNN\u2013DND). We extend that system by placing a six-facet Optical RIS on the south wall. Because each mirror tilt simultaneously redirects signal light and jamming light, adding five mirror configurations expands discrete actions from 625 (beamformer alone) to 3,125 choices. This evaluation report documents every system element, equation, property, manual calculation walkthrough, virtual simulation figure, and empirical performance comparison."
    )

    # =========================================================================
    # 2. RELATED WORK
    # =========================================================================
    add_section_h1(doc, "2. Related Work (Core Studies Most Related to This Project)")
    add_para(
        doc,
        "Our system builds directly on five closely connected lines of prior research in indoor optical physical-layer security, mirror-array optical RIS modeling, and discrete DRL control:"
    )
    add_table(
        doc,
        1,
        "Five Most Related Studies Forming the Technical Basis of This Project",
        ["Study", "Core Method", "Key Finding", "Connection & Gap in Our System"],
        [
            ["Mostafa & Lampe [1]\n(IEEE JSAC, 2015)", "MISO VLC friendly jamming & zero-forcing beamforming", "Demonstrated positive optical secrecy rates by nulling jammer light toward Bob", "Provides the foundational multi-LED friendly jamming concept; lacks reconfigurable RIS walls"],
            ["Cho et al. [2]\n(IEEE TIFS, 2019)", "Joint transmitter beamforming and optical jamming optimization", "Quantified strong dependence of secrecy on Eve proximity and receiver geometry", "Direct transmitter-side secrecy reference; relies on offline analytical solvers"],
            ["Abdelhady et al. [3]\n(IEEE OJ-COMS, 2021)", "Radiance-based mirror-array vs. metasurface RIS physics", "Showed mirror arrays focus incoherent optical beams strongly toward finite apertures", "Motivates our finite-aperture specular mirror array and energy conservation formulation"],
            ["Qian et al. [4]\n(IEEE ICC, 2021)", "Optical RIS secrecy via PSO vs. fixed Bob-aimed baseline", "Compared steered RIS focus against keeping mirrors aimed toward Bob", "Direct precedent for our Fixed (q=1) vs. Joint RIS benchmark in a non-DRL setting"],
            ["Liu et al. [5]\n(IEEE TWC, 2024)", "Discrete CNN\u2013DND agent for VLC friendly jamming", "Real-time online slot selection balancing secrecy, BER, and amplitude", "Primary software & mathematical baseline extended here with six-facet Optical RIS"],
        ],
        [1.45, 1.55, 1.85, 1.85],
        font_size=8.5,
    )
    add_para(
        doc,
        "Related optical DRL work by Saifaldeen et al. [6] applied continuous DDPG over roughly 100,000 steps for mobile IRS-assisted VLC, while Liu et al. [7] studied multiuser optical RIS with inverse pre-reflection guidance. None of those studies isolated whether expanding a discrete action set fivefold (625 to 3,125) actually outperforms fixed Bob alignment (q = 1) when CNN architecture, random seeds, and slot budgets (2k\u201310k) are strictly matched."
    )

    # =========================================================================
    # 3. SYSTEM MODEL AND ELEMENTS
    # =========================================================================
    add_section_h1(doc, "3. System Model and Explanation of Every Component")
    add_figure(
        doc,
        FIGS / "fig_system_model.png",
        1,
        "Indoor VLC wiretap room model (5.0 m \u00d7 5.0 m \u00d7 3.0 m) showing Alice, four friendly jammers (J1\u2013J4), the six-facet south-wall Optical RIS, legitimate receiver Bob, and eavesdropper Eve.",
        width_in=5.80,
    )
    add_figure(
        doc,
        FIGS / "fig_control_workflow.png",
        2,
        "CNN\u2013DND closed-loop training and frozen evaluation pipeline mapping 11-slot feedback states into 180-D dictionary keys and discrete actions (w_t, q_t).",
        width_in=6.20,
    )

    add_section_h2(doc, "3.1 Functional Explanation of All System Elements")
    add_lead_bullet(doc, "1. Room Enclosure (5.0 m \u00d7 5.0 m \u00d7 3.0 m):", "Defines the indoor Cartesian coordinate workspace where all optical fixtures mount downward on the ceiling plane (z = 3.0 m), receivers rest on the horizontal desk plane (z = 0.85 m), and the RIS sits near the south wall (y = 0.25 m).")
    add_lead_bullet(doc, "2. Alice (Information LED Fixture):", "Positioned at ceiling center (2.5, 2.5, 3.0) m. Uses four downward-facing Lambertian LEDs (1.0 W per LED optical bias, modulation index alpha = 0.10, half-power angle 60 degrees) to transmit private optical data to Bob.")
    add_lead_bullet(doc, "3. Four Friendly Jammers (J1\u2013J4):", "Ceiling LED fixtures located symmetrically at (1.5, 1.5, 3.0), (1.5, 3.5, 3.0), (3.5, 1.5, 3.0), and (3.5, 3.5, 3.0) m. Each fixture applies a discrete signed weight w_i in {\u22121.0, \u22120.5, 0.0, +0.5, +1.0} around its DC bias (5^4 = 625 total jammer vectors), canceling interference at Bob while degrading Eve.")
    add_lead_bullet(doc, "4. Passive Eavesdropper (Eve) & Legitimate Receiver (Bob):", "Upward-facing photodiode detectors (area 1.0 cm^2, responsivity 0.54 A/W, concentrator index n_0 = 1.5, FoV 60 degrees). Nominally placed symmetrically around ceiling center: Bob at (1.8, 1.6, 0.85) m and Eve at (3.2, 3.4, 0.85) m (equal distance 2.4336 m from Alice).")
    add_lead_bullet(doc, "5. Six-Facet Optical RIS Array:", "Centered at (2.5, 0.25, 2.6) m with six independent square mirrors (2 \u00d7 3 grid, side length 0.1591 m, reflectivity 0.85, max tilt 85 degrees). Selectable discrete codebook q in {0: Off, 1: All Alice\u2192Bob, 2: Round-robin Jammers\u2192Eve, 3: Split 3+3, 4: Flat +y normal}.")
    add_lead_bullet(doc, "6. CNN\u2013DND Discrete Controller (Figure 2):", "Stacks the last 11 slot feedback states and actions into a zero-padded 11 \u00d7 11 input tensor fed into a fixed 497,000-parameter CNN encoder (producing a 180-D key). Per-action DND memory dictionaries lookup Gaussian-kernel Q-values to choose w_t (No/Fixed RIS) or (w_t, q_t) (Joint RIS/FJ).")

    # =========================================================================
    # 4. EQUATIONS AND THEIR PROPERTIES
    # =========================================================================
    add_section_h1(doc, "4. Mathematical Equations and Their Physical Properties")

    add_section_h2(doc, "4.1 Direct LoS & RIS-Assisted Channel Gains")
    add_equation(doc, omml[eq_texs[0]], 1)
    add_equation(doc, omml[eq_texs[1]], 2)
    add_callout_box(
        doc,
        "Properties of Eqs. (1)\u2013(2):",
        "Equation (1) models Lambertian direct line-of-sight optical attenuation with distance d_sr, emission angle phi_sr, and incidence angle psi_sr. For half-power angle 60 deg, Lambertian order m = 1, and concentrator gain g_c = n_0^2 / sin^2(60 deg) = 3.0. Outside FoV (psi_sr > 60 deg), G_sr^dir = 0 cleanly. In (2), multiplying by R_PD = 0.54 A/W and eta = 1.0 W/A converts optical watt ratio into electrical A/W gain, and incoherent direct + six-facet RIS gains add linearly."
    )

    add_section_h2(doc, "4.2 Secrecy Rate, BER, and DRL Control Objective")
    add_equation(doc, omml[eq_texs[2]], 3)
    add_equation(doc, omml[eq_texs[3]], 4)
    add_equation(doc, omml[eq_texs[4]], 5)
    add_equation(doc, omml[eq_texs[5]], 6)
    add_callout_box(
        doc,
        "Properties of Eqs. (3)\u2013(6):",
        "With signal drive current a = 0.1 A, jammer leakage at Bob b = h_JB(q)^T w, and jammer impact at Eve e_J = |h_JE(q)^T w|, (3) captures signal-to-interference-plus-noise scaling at Bob while (4) defines Eve's leakage using ell = log2(sqrt(e)) and floors secrecy R_s = max(0, B - L_E) >= 0. Notice two properties critical for interpretation: first, in (5), (h_AB + b)^2 causes sign-asymmetric BER underflow to 0.0 in 64-bit float at high optical SNR (addressed in Sec. 4.4); second, (6) subtracts an explicit nonnegative L1 jammer cost delta_2 * sum(|w_i|) (delta_2 = 0.4, delta_1 = 3.5, beta = 0.5) so negative jammer weights represent bipolar drive amplitude rather than free energy gain."
    )

    add_section_h2(doc, "4.3 Finite-Aperture Specular Optical RIS Reflection")
    add_equation(doc, omml[eq_texs[6]], 7)
    add_equation(doc, omml[eq_texs[7]], 8)
    add_equation(doc, omml[eq_texs[8]], 9)
    add_callout_box(
        doc,
        "Properties of Eqs. (7)\u2013(9):",
        "Equation (7) reflects source position S across facet center M_k and normal n_k to form virtual source S'_k. Instead of point-source far-field approximations, (8) integrates reflected irradiance over the Sutherland\u2013Hodgman polygon-clipped detector footprint C_srk (giving J_srk) and over the mirror face T_k via 3\u00d73 Gauss\u2013Legendre quadrature (giving F_sk). Taking min(J_srk, F_sk) in (9) guarantees strict energy conservation: no passive mirror can reflect more optical power toward a receiver than intercepts its finite 0.1591 m aperture."
    )

    add_section_h2(doc, "4.4 DRL State Feedback & Current-Domain 4-PAM Diagnostic")
    add_equation(doc, omml[eq_texs[9]], 10)
    add_equation(doc, omml[eq_texs[10]], 11)
    add_equation(doc, omml[eq_texs[11]], 12)
    add_callout_box(
        doc,
        "Properties of Eqs. (10)\u2013(12):",
        "At each slot t, (10) supplies previous BER, secrecy rate, current effective link gain h_AB(q), and jammer L1 cost. Zero-padding 11 historical tuples into an identical 11\u00d711 CNN input guarantees all three schemes use exactly 497,000 trainable parameters. Separately, (11)\u2013(12) replace asymmetric (5) in our current-domain check with equiprobable Gray 4-PAM symbols X in {-A, -A/3, A/3, A} corrupted by symmetric uniform jammer noise U[-b_r, b_r] and calibrated AWGN noise sigma_r^2, restoring exact bit-level physical symmetry."
    )

    # =========================================================================
    # 5. SAMPLE VALUES TABLES
    # =========================================================================
    add_section_h1(doc, "5. Project Tables With Sample & Configuration Values")
    add_table(
        doc,
        2,
        "Simulation and Hyperparameter Values Used Across All Three Control Modes",
        ["Parameter", "Value", "Parameter", "Value"],
        [
            ["Room Dimensions (X \u00d7 Y \u00d7 Z)", "5.0 \u00d7 5.0 \u00d7 3.0 m", "RIS Array Center & Layout", "(2.5, 0.25, 2.6) m; 2 \u00d7 3 tiles"],
            ["Alice Position", "(2.5, 2.5, 3.0) m", "Mirror Side / Reflectivity", "0.15910 m / rho = 0.85"],
            ["Friendly Jammers (J1\u2013J4)", "(1.5/3.5, 1.5/3.5, 3.0) m", "Max Tilt / BER & L1 Weights", "85 deg / delta_1=3.5, delta_2=0.4"],
            ["Bob & Eve Nominal Positions", "(1.8, 1.6, 0.85) & (3.2, 3.4, 0.85) m", "CNN Input & Total Params", "11 \u00d7 11 tensor; 497,000 params"],
            ["LED Bias / Modulation Index", "1.0 W / alpha = 0.10 (10%)", "Q-Step / Discount / SGD LR", "0.5 / beta = 0.5 / 0.01 (batch 4)"],
            ["Noise Power sigma_B^2", "1.3213 \u00d7 10^\u221213 W (\u221298.79 dBm)", "Exploration Schedule", "eps: 0.15 \u2192 0.02 (decay 0.998)"],
        ],
        [1.75, 1.60, 1.75, 1.60],
        font_size=8.8,
    )

    add_table(
        doc,
        3,
        "Optical RIS Discrete Codebook Configurations & Action-Space Sizes",
        ["Codebook q", "Configuration Name", "Facet Normal Steering Strategy", "Enabled Mode(s)", "Total Actions |A|"],
        [
            ["q = 0", "RIS Disabled (Stowed)", "G_srk^RIS = 0 (direct LoS paths only)", "No RIS Baseline, Joint", "625 (No RIS)"],
            ["q = 1", "Aim All at Bob", "All 6 facets bisect Alice\u2013facet\u2013Bob vectors", "Fixed RIS, Joint", "625 (Fixed RIS)"],
            ["q = 2", "Aim All at Eve", "Facets steered round-robin J1..J4 \u2192 Eve", "Joint RIS/FJ only", "Combined:"],
            ["q = 3", "Split 3+3 Alignment", "Facets 1\u20133 Alice\u2192Bob; facets 4\u20136 Jammers\u2192Eve", "Joint RIS/FJ only", "625 \u00d7 5 ="],
            ["q = 4", "Flat Unsteered (+y)", "All normals parallel to +y wall axis", "Joint RIS/FJ only", "3,125 (Joint)"],
        ],
        [0.80, 1.35, 2.35, 1.15, 1.05],
        font_size=8.8,
    )

    add_table(
        doc,
        4,
        "Precomputed Electrical Channel Gains (A/W) for Nominal Room Coordinates (Exact Code Outputs)",
        ["Link / Vector", "No RIS (q = 0, Direct Only)", "Fixed RIS (q = 1, Direct + RIS)", "Net RIS Reflection Gain"],
        [
            ["Alice \u2192 Bob (h_AB)", "2.718266 \u00d7 10^\u22125", "3.353812 \u00d7 10^\u22125", "+6.355463 \u00d7 10^\u22126 (+23.4%)"],
            ["Alice \u2192 Eve (h_AE)", "2.718266 \u00d7 10^\u22125", "2.718266 \u00d7 10^\u22125", "0.000000"],
            ["J1\u2013J4 \u2192 Bob (h_JB)", "[4.2752e-5, 1.3766e-5, 1.6849e-5, 7.7072e-6]", "[4.2752e-5, 1.3766e-5, 1.6849e-5, 7.7072e-6]", "0.000000 (specular focus misses J\u2192B)"],
            ["J1\u2013J4 \u2192 Eve (h_JE)", "[7.7072e-6, 1.6849e-5, 1.3766e-5, 4.2752e-5]", "[7.7072e-6, 1.6849e-5, 1.3766e-5, 4.2752e-5]", "0.000000 (+5.198e-7 under q=2)"],
        ],
        [1.25, 1.85, 1.95, 1.65],
        font_size=8.5,
    )

    # =========================================================================
    # 6. FIGURES FROM THE VIRTUAL SIMULATION
    # =========================================================================
    add_section_h1(doc, "6. Figures from the Virtual Simulation")
    add_para(
        doc,
        "Below are the interactive virtual 3D simulator view and empirical simulation curves generated from the 90 matched runs, arranged sequentially from spatial environment inspection through convergence, action exploration, and robustness diagnostics."
    )
    add_figure(
        doc,
        DEMO_FIG,
        3,
        "Interactive 3D virtual room simulator showing Alice, J1\u2013J4, the 6-tile south-wall RIS panel, Bob, Eve, and live backend-driven optical beam states.",
        width_in=5.85,
    )
    add_figure(
        doc,
        FIGS / "fig1_budget_convergence.png",
        4,
        "Frozen greedy evaluation utility (left) and secrecy rate (right) across 2,000, 5,000, and 10,000 training slots (mean \u00b1 95% Student's t CI, n = 10 seeds).",
        width_in=6.15,
    )
    add_figure(
        doc,
        FIGS / "fig2_budget_paired_differences.png",
        5,
        "Seed-paired differences (Joint RIS/FJ minus Fixed RIS) across all three training budgets; every 95% confidence interval spans zero.",
        width_in=5.95,
    )
    add_figure(
        doc,
        FIGS / "fig3_budget_coverage_and_q.png",
        6,
        "Fraction of discrete actions visited during training (left) and modal RIS configuration choices across the ten Joint seeds per budget (right).",
        width_in=6.10,
    )
    add_figure(
        doc,
        FIGS / "fig_spatial_secrecy.png",
        7,
        "Spatial secrecy heatmap over a 21\u00d721 receiver floor grid (z = 0.85 m) under Fixed RIS q = 1 and beamformer w = [0, 0, \u22120.5, 1.0]^T: (a) sweeping Eve with Bob fixed; (b) sweeping Bob with Eve fixed.",
        width_in=5.95,
    )
    add_figure(
        doc,
        FIGS / "fig_release_geometry_transfer.png",
        8,
        "Zero-shot transfer utility of nominal 10,000-slot policies across altered layouts (left) and optimality gaps against same-room discrete oracles (right).",
        width_in=5.95,
    )

    # =========================================================================
    # 7. RESULTS BY SIMULATION AND MANUAL CALCULATION
    # =========================================================================
    add_section_h1(doc, "7. Results: Manual Step-by-Step Calculation vs. Simulation")

    add_section_h2(doc, "7.1 Manual Step-by-Step Calculation Using Nominal Coordinates & Assumed Beamformers")
    add_para(
        doc,
        "To verify every formula directly by hand without black-box shortcuts, we compute a single slot step-by-step using the nominal coordinates Alice = (2.5, 2.5, 3.0) m, Bob = (1.8, 1.6, 0.85) m, Eve = (3.2, 3.4, 0.85) m, N_L = 4, A_P = 10^\u22124 m^2, g_c = 3.0, R_PD = 0.54 A/W, eta = 1.0, a = 0.10 A, sigma_B^2 = 1.3213 \u00d7 10^\u221213 W, delta_1 = 3.5, and delta_2 = 0.4:"
    )
    add_lead_bullet(
        doc,
        "Step 1 \u2014 Direct Distance & Lambertian Gain (Eqs. 1\u20132):",
        "From Alice to Bob, dx = \u22120.7, dy = \u22120.9, dz = \u22122.15 \u21d2 d_AB = sqrt(0.49 + 0.81 + 4.6225) = 2.433619 m (d_AB^2 = 5.9225 m^2) and cos(phi_AB) = cos(psi_AB) = 2.15 / 2.433619 = 0.883458. Plugging into (1) gives G_AB^dir = 4 \u00d7 [2 \u00d7 10^\u22124 / (2\u03c0 \u00d7 5.9225)] \u00d7 (0.883458)^2 \u00d7 3.0 = 5.033826 \u00d7 10^\u22125. By symmetry, Eve sits at equal distance d_AE = 2.433619 m, so h_AB^dir = h_AE^dir = 0.54 \u00d7 5.033826 \u00d7 10^\u22125 = 2.718266 \u00d7 10^\u22125 A/W."
    )
    add_lead_bullet(
        doc,
        "Step 2 \u2014 Effective Channel Under No RIS (q = 0) vs. Fixed RIS (q = 1):",
        "With RIS off (q = 0), h_AB(0) = h_AE(0) = 2.718266 \u00d7 10^\u22125 A/W. Aiming all 6 mirrors Alice\u2192Bob (q = 1) adds +6.355463 \u00d7 10^\u22126 A/W at Bob only (Table 4), yielding h_AB(1) = 3.353812 \u00d7 10^\u22125 A/W while h_AE(1) remains 2.718266 \u00d7 10^\u22125 A/W."
    )
    add_lead_bullet(
        doc,
        "Step 3 \u2014 Assumed Beamformer Comparison b, e_J, B, L_E, R_s, and Utility U (Eqs. 3\u20136):",
        "Table 5 presents complete manual substitutions across four candidate jammer vectors: (i) zero jamming w = [0, 0, 0, 0], (ii) un-nulled single jammer w = [0, 0, 0, +1.0], (iii) utility-maximizing beamformer w* = [0, 0, \u22120.5, +1.0], and (iv) unconstrained secrecy-maximizing beamformer w = [\u22120.5, +1.0, 0, +1.0]. For w* = [0, 0, \u22120.5, +1.0] under q = 1: b = (\u22120.5)(1.6849\u00d710^\u22125) + (1.0)(7.7072\u00d710^\u22126) = \u22127.1736 \u00d7 10^\u22127 A/W (nearly canceled at Bob), whereas e_J = |(\u22120.5)(1.3766\u00d710^\u22125) + (1.0)(4.2752\u00d710^\u22125)| = 3.5869 \u00d7 10^\u22125 A/W (50\u00d7 stronger at Eve). Substituting into (3) gives B = 2.142568 bps/Hz and (4) gives L_E = 0.546654 bps/Hz, so R_s = 1.595914 bps/Hz, ||w||_1 = 1.50, and U = 1.595914 \u2212 3.5(0) \u2212 0.4(1.50) = 0.995914."
    )

    add_table(
        doc,
        5,
        "Manual Calculation Results Under Nominal Room Geometry & Candidate Jammer Assumptions",
        ["RIS State", "Assumed w", "Bob b (A/W)", "Eve e_J (A/W)", "B (bps/Hz)", "L_E (bps/Hz)", "R_s (bps/Hz)", "||w||_1", "Utility U"],
        [
            ["q = 0 (Off)", "[0, 0, 0, 0]", "0.0", "0.0", "1.908654", "1.908654", "0.000000", "0.00", "0.000000"],
            ["q = 0 (Off)", "[0, 0, 0, +1]", "+7.707e-6", "4.275e-5", "0.604205", "0.458647", "0.145558", "1.00", "\u22120.254442"],
            ["q = 0 (Off)", "[0, 0, \u22120.5, +1]", "\u22127.174e-7", "3.587e-5", "1.858522", "0.546654", "1.311868", "1.50", "+0.711868"],
            ["q = 1 (Bob)", "[0, 0, 0, 0]", "0.0", "0.0", "2.193997", "2.193997", "0.000000", "0.00", "0.000000"],
            ["q = 1 (Bob)", "[0, 0, 0, +1]", "+7.707e-6", "4.275e-5", "0.791385", "0.458647", "0.332738", "1.00", "\u22120.067262"],
            ["q = 1 (Bob)", "[0, 0, \u22120.5, +1]", "\u22127.174e-7", "3.587e-5", "2.142568", "0.546654", "1.595914", "1.50", "+0.995914 (U*)"],
            ["q = 1 (Bob)", "[\u22120.5, +1, 0, +1]", "4.599e-6*", "5.573e-5*", "1.925560*", "0.084265*", "1.841295 (R_s*)", "2.50", "+0.841295"],
        ],
        [0.72, 0.90, 0.72, 0.72, 0.70, 0.70, 0.85, 0.44, 0.95],
        right_cols={7},
        font_size=8.0,
    )
    add_para(
        doc,
        "*Note on [\u22120.5, +1, 0, +1]: Although this vector achieves the grid-highest secrecy rate (R_s* = 1.841295 bps/Hz), its larger L1 penalty (0.4 \u00d7 2.50 = 1.00) lowers total utility (0.841295) below w* = [0, 0, \u22120.5, +1] (U* = 0.995914). In an asymmetric shifted room test with Bob at (2.0, 3.0, 0.85) m and Eve at (3.5, 1.5, 0.85) m under q = 1, Alice's direct asymmetry gives h_AB(1) = 3.8741\u00d710^\u22125 vs. h_AE(1) = 2.1740\u00d710^\u22125 A/W, lifting the discrete utility oracle to U* = 1.0418.",
        space_after=4.0,
    )

    add_section_h2(doc, "7.2 Simulation Results Across 90 Matched Runs (2,000 / 5,000 / 10,000 Slots)")
    add_table(
        doc,
        6,
        "Frozen Greedy Evaluation Means \u00b1 Seed-Level SE (n = 10 Seeds per Budget & Scheme)",
        ["Budget (Slots)", "Scheme", "Mean Utility \u00b1 SE", "Mean Secrecy (bps/Hz)", "Coverage (%)", "Train Time (s)"],
        [
            ["2,000", "No RIS (625 actions)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "28.59", "37.2"],
            ["2,000", "Fixed RIS (q=1, 625)", "0.6178 \u00b1 0.0888", "1.4978 \u00b1 0.0793", "23.58", "41.3"],
            ["2,000", "Joint RIS/FJ (3,125)", "0.6565 \u00b1 0.0813", "1.4565 \u00b1 0.0604", "4.26", "47.4"],
            ["5,000", "No RIS (625 actions)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "34.94", "209.2"],
            ["5,000", "Fixed RIS (q=1, 625)", "0.6396 \u00b1 0.0797", "1.4996 \u00b1 0.0786", "30.43", "207.8"],
            ["5,000", "Joint RIS/FJ (3,125)", "0.6565 \u00b1 0.0813", "1.4565 \u00b1 0.0604", "6.12", "280.4"],
            ["10,000", "No RIS (625 actions)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "45.36", "1781.7"],
            ["10,000", "Fixed RIS (q=1, 625)", "0.7056 \u00b1 0.0632", "1.5656 \u00b1 0.0766", "41.30", "1608.2"],
            ["10,000", "Joint RIS/FJ (3,125)", "0.7239 \u00b1 0.0784", "1.4839 \u00b1 0.0598", "9.11", "1632.2"],
        ],
        [0.95, 1.45, 1.35, 1.45, 0.75, 0.75],
        right_cols={0, 4, 5},
        font_size=8.6,
    )

    # =========================================================================
    # 8. EVALUATION OF THE PROPOSED SYSTEM
    # =========================================================================
    add_section_h1(doc, "8. Evaluation of the Proposed System")
    add_table(
        doc,
        7,
        "Paired Contrasts & Multiplicity Sensitivity at 10,000 Slots (df = 9, 18-Contrast Holm Family)",
        ["Contrast (10,000 Slots)", "Metric", "Mean Diff", "95% Student's t CI", "t-test p", "Holm p"],
        [
            ["Joint RIS/FJ \u2212 Fixed RIS (Primary)", "Utility U", "+0.0183", "[\u22120.1677, +0.2043]", "0.82887", "1.00000"],
            ["Joint RIS/FJ \u2212 Fixed RIS", "Secrecy R_s", "\u22120.0817", "[\u22120.2996, +0.1362]", "0.41825", "1.00000"],
            ["Fixed RIS \u2212 No RIS", "Utility U", "+0.2051", "[+0.1220, +0.2881]", "0.00034", "0.00614"],
            ["Fixed RIS \u2212 No RIS", "Secrecy R_s", "+0.2451", "[+0.0999, +0.3902]", "0.00409", "0.06956"],
            ["Joint RIS/FJ \u2212 No RIS", "Utility U", "+0.2234", "[+0.0394, +0.4074]", "0.02261", "0.31661"],
            ["Joint RIS/FJ \u2212 No RIS", "Secrecy R_s", "+0.1634", "[\u22120.0226, +0.3494]", "0.07818", "1.00000"],
        ],
        [1.90, 0.85, 0.80, 1.45, 0.85, 0.85],
        right_cols={2, 4, 5},
        font_size=8.6,
    )
    add_figure(
        doc,
        FIGS / "fig_release_calibrated.png",
        9,
        "Calibrated current-domain 4-PAM QoS-feasible grid optima across 10, 20, and 30 dB reference SNRs (missing markers at 10 dB denote BER > 10^\u22123 across all candidate actions).",
        width_in=5.85,
    )
    add_lead_bullet(doc, "1. Physical RIS Benefit vs. Controller Overhead:", "Activating Optical RIS (q = 1) reliably lifts utility over No RIS (+0.2051, p = 0.00034; Holm p = 0.00614) by focusing +23.4% extra electrical gain exclusively onto Bob. Conversely, expanding actions to 3,125 choices spreads exploration thinly (9.11% visited by 10,000 slots vs. 41.30% for Fixed RIS), leaving Joint statistically indistinguishable from Fixed (p = 0.8289) while scoring lower on secrecy (1.4839 vs. 1.5656 bps/Hz).")
    add_lead_bullet(doc, "2. Sensitivity to Receiver Movement (Zero-Shot Transfer):", "Evaluating the 30 converged 10,000-slot policies across altered rooms without retraining caused severe failure: in changed positions (Bob 2.0,3.0; Eve 3.5,1.5), utility dropped to \u22120.7876 to \u22120.5608 (1.60\u20131.83 below same-room oracles), and swapped receivers dropped secrecy to zero because policies never switched from q = 1 to q = 2.")
    add_lead_bullet(doc, "3. Calibrated 4-PAM QoS Feasibility:", "Under consistent current-domain 4-PAM equations (11)\u2013(12), 10 dB SNR fails BER <= 10^\u22123 across all 3,125 actions, whereas 20\u201330 dB yields 1.65\u20131.73 bits/use in separated rooms and exactly 0.0000 bits/use under receiver colocation.")

    # =========================================================================
    # 9. CONCLUSION AND TASKS DONE SO FAR
    # =========================================================================
    add_section_h1(doc, "9. Conclusion and Tasks Completed So Far")
    add_para(
        doc,
        "Under strictly matched CNN\u2013DND capacity (497,000 parameters, m_0 = 11) and training budgets (2,000 to 10,000 slots across 90 runs), joint RIS and friendly-jamming control offered no statistically significant utility gain over fixed Bob alignment (p = 0.8289) because fixed q = 1 already attains the nominal discrete grid optimum (U* = 0.9959) while flat exploration reaches under 10% of the 3,125 joint actions. Fixing or slowly adapting RIS alignment while focusing fast DRL updates on jammer weights saves exploration budget in stationary rooms."
    )
    add_table(
        doc,
        8,
        "Summary of Engineering, Modeling, Verification, and Documentation Tasks Completed So Far",
        ["Task Area", "Completed Milestone", "Verified Result / Deliverable"],
        [
            ["Channel & RIS Modeling", "Implemented 3D Lambertian LoS + polygon-clipped 6-tile specular Optical RIS", "Conserves optical flux via min(J_srk, F_sk); < 4.44\u00d710^\u221216 Fixed-in-Joint parity"],
            ["Matched DRL Benchmark", "Standardized cnn_m0=11 across 3 schemes \u00d7 3 budgets \u00d7 10 seeds (90 runs)", "90 saved checkpoints (.pt + .json) with atomic writes & 1,000-slot frozen eval"],
            ["Audit & Policy Replay", "Executed 98-test suite + 90-policy fresh greedy replay + manual verification", "98/98 unit tests pass; 360,000 stored metrics replayed within < 10^\u221210"],
            ["Sensitivity & Calibration", "Evaluated 5-layout zero-shot transfer & current-domain 4-PAM BER check", "Integration error < 10^\u22128; 300k-symbol Monte Carlo match < 0.0025"],
            ["3D UI & Reporting Package", "Delivered live HTML5 3D optical web simulator, poster, slides & reports", "Real-time backend-linked 3D room visualizer & verified academic deliverables"],
        ],
        [1.45, 2.75, 2.50],
        font_size=8.6,
    )

    # =========================================================================
    # 10. MOST RELATED REFERENCES
    # =========================================================================
    add_section_h1(doc, "10. Most Related References")
    refs = [
        "[1] A. Mostafa and L. Lampe, \"Physical-Layer Security for MISO Visible Light Communication Channels,\" IEEE Journal on Selected Areas in Communications, vol. 33, no. 9, pp. 1806\u20131818, 2015.",
        "[2] S. Cho, G. Chen, and J. P. Coon, \"Enhancement of Physical Layer Security With Simultaneous Beamforming and Jamming for Visible Light Communication Systems,\" IEEE Transactions on Information Forensics and Security, vol. 14, no. 10, pp. 2633\u20132648, 2019.",
        "[3] A. M. Abdelhady, A. K. Sultan-Salem, O. Amin, B. Shihada, and M.-S. Alouini, \"Visible Light Communications via Intelligent Reflecting Surfaces: Metasurfaces vs Mirror Arrays,\" IEEE Open Journal of the Communications Society, vol. 2, pp. 1\u201320, 2021.",
        "[4] L. Qian, X. Chi, L. Zhao, and A. Chaaban, \"Secure Visible Light Communications via Intelligent Reflecting Surfaces,\" in Proc. IEEE International Conference on Communications (ICC), 2021, pp. 1\u20136.",
        "[5] S. Liu, X. Liu, X. Du, and M. Guizani, \"Smart Jamming for Secrecy: Deep Reinforcement Learning Enabled Secure Visible Light Communication,\" IEEE Transactions on Wireless Communications, vol. 23, no. 12, pp. 17915\u201317928, 2024.",
        "[6] D. A. Saifaldeen, B. S. Ciftler, M. M. Abdallah, and K. A. Qaraqe, \"DRL-Based IRS-Assisted Secure Visible Light Communications,\" IEEE Photonics Journal, vol. 14, no. 6, pp. 1\u20139, 2022.",
        "[7] S. Liu, H. Zhang, L. Song, and Z. Han, \"Optical Reflecting Intelligent Surface-Assisted Secure Visible Light Communication: An Inverse Pre-Reflection Model-Driven Deep Reinforcement Learning Approach,\" IEEE Transactions on Wireless Communications, vol. 25, pp. 19162\u201319178, 2026.",
        "[8] I. E. Sutherland and G. W. Hodgman, \"Reentrant Polygon Clipping,\" Communications of the ACM, vol. 17, no. 1, pp. 32\u201342, 1974.",
        "[9] S. Holm, \"A Simple Sequentially Rejective Multiple Test Procedure,\" Scandinavian Journal of Statistics, vol. 6, no. 2, pp. 65\u201370, 1979.",
    ]
    for rtxt in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.32)
        p.paragraph_format.first_line_indent = Inches(-0.32)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(3.5)
        p.paragraph_format.line_spacing = 1.12
        r = p.add_run(rtxt)
        r.font.name = "Times New Roman"
        r.font.size = Pt(9.8)

    doc.save(str(OUT_DOCX))
    print(f"Saved {OUT_DOCX}")


if __name__ == "__main__":
    build_evaluation()
