"""Build the completed AdtU B.Tech Final Year Project Report (DOCX) from the official template."""

from __future__ import annotations

import copy
import re
import shutil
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
TEMPLATE_DOCX = ROOT / "Final" / "AdtU_BTech_Final_Year_Project_Report_Template.docx"
OUT_DOCX = ROOT / "Final" / "Ruposhi_Bytes_Final_Year_Project_Report.docx"
FIGS = ROOT / "manuscript" / "research_draft_v2" / "figures"
DEMO_FIG = ROOT / "supervisor_package" / "figures" / "demo_3d_nominal.png"
BBL_PATH = ROOT / "manuscript" / "research_draft_v2" / "new_test.bbl"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"

NAVY = RGBColor(0x1B, 0x2A, 0x6B)
DARK_TEXT = RGBColor(0x11, 0x18, 0x27)
MUTED_TEXT = RGBColor(0x4B, 0x55, 0x63)

PROJECT_TITLE_CAPS = "DEEP REINFORCEMENT LEARNING-BASED PHYSICAL LAYER SECURITY OF OWC SYSTEMS"
PROJECT_TITLE = "Deep Reinforcement Learning-Based Physical Layer Security of OWC Systems"
PROJECT_SUBTITLE = "Fixed vs. Joint Optical RIS and Friendly Jamming Control in Visible Light Communication"

STUDENTS = [
    ("Mahidul Ahasan", "ADTU/0/2023-27/BTCS/174"),
    ("Atikur Rahman", "ADTU/0/2023-27/BTCS/191"),
    ("Md Amit Hasan Robi", "ADTU/0/2023-27/BTCS/210"),
    ("Md Samiur Rahman Tanim", "ADTU/0/2023-27/BTCS/212"),
]
SUPERVISOR_NAME = "Dr. Rima Deka"
SUPERVISOR_ROLE = "Assistant Professor, Faculty of Computer Science & Engineering"
BRANCH_NAME = "COMPUTER SCIENCE & ENGINEERING"
DEPARTMENT_CAPS = "DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING"
FACULTY_CAPS = "FACULTY OF COMPUTER TECHNOLOGY"
SESSION_STR = "December, 2026"

CONTENT_WIDTH_IN = 6.50  # 8.50 - 1.15 (left) - 0.85 (right)


def find_pandoc() -> Path:
    candidates = [
        Path(r"C:\Users\victu\AppData\Local\Pandoc\pandoc.exe"),
        Path(r"C:\Program Files\Pandoc\pandoc.exe"),
    ]
    for c in candidates:
        if c.exists():
            return c
    raise FileNotFoundError("pandoc.exe not found")


def batch_convert_display_math(exprs: list[str]) -> dict[str, etree._Element]:
    """Convert LaTeX display equations into native Word OMML via Pandoc."""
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
                raise RuntimeError(f"Missing oMathPara for eq: {orig}")
            out[orig] = set_omath_font_size(copy.deepcopy(omath_para), half_pts=22)
            idx += 2
            continue
        idx += 1
    assert len(out) == len(exprs), (len(out), len(exprs))
    return out


def set_omath_font_size(omath_el: etree._Element, half_pts: int = 22) -> etree._Element:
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


def set_para_segments(
    p,
    segments: list[tuple[str, bool, bool]],
    font_name: str | None = None,
    size_pt: float | None = None,
    color: RGBColor | None = None,
    align: WD_ALIGN_PARAGRAPH | None = None,
):
    """Replace paragraph text runs while preserving paragraph style/properties."""
    for child in list(p._p):
        tag = child.tag.split("}")[-1]
        if tag != "pPr":
            p._p.remove(child)
    if align is not None:
        p.alignment = align
    for text, bold, italic in segments:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        if font_name:
            r.font.name = font_name
        if size_pt is not None:
            r.font.size = Pt(size_pt)
        if color is not None:
            r.font.color.rgb = color


def replace_para_text_keeping_format(p, new_text: str):
    """Replace text inside a cover/template paragraph preserving its first run font styling."""
    runs = p.runs
    if runs:
        first = runs[0]
        first.text = new_text
        for extra in runs[1:]:
            extra._r.getparent().remove(extra._r)
    else:
        p.add_run(new_text)


def update_supervisor_txbx(p55):
    """Update Dr. Mrinal Goswami textbox on Certificate from Supervisor to Dr. Rima Deka."""
    for box in p55._element.findall(f".//{{{W_NS}}}txbxContent"):
        sub_ps = box.findall(f"{{{W_NS}}}p")
        # Keep dots line, update remaining lines
        lines = [
            "……………………….........",
            SUPERVISOR_NAME,
            "Assistant Professor",
            "Faculty of Computer Science & Engineering",
            "Assam down town University",
            "Guwahati 781026",
        ]
        for idx, sub_p in enumerate(sub_ps):
            text_val = lines[idx] if idx < len(lines) else ""
            # Replace first w:t and clear others in sub_p to retain exact bold/align XML
            ts = sub_p.findall(f".//{{{W_NS}}}t")
            if ts:
                ts[0].text = text_val
                for extra_t in ts[1:]:
                    extra_t.text = ""


def strip_floating_drawings(p):
    """Remove orphaned floating textbox drawings/picts inside paragraph."""
    for child in list(p._p):
        tag = child.tag.split("}")[-1]
        if tag != "pPr":
            p._p.remove(child)


def add_field_xml(p, instr: str, placeholder: str, font_name: str = "Times New Roman", size_pt: float = 11.0):
    """Insert a genuine Word field (TOC, SEQ, etc.)."""
    for fld_type, val in (("begin", None), ("instr", instr), ("separate", None), ("disp", placeholder), ("end", None)):
        r = p.add_run()
        r.font.name = font_name
        r.font.size = Pt(size_pt)
        if fld_type in ("begin", "separate", "end"):
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), fld_type)
            r._r.append(fc)
        elif fld_type == "instr":
            it = OxmlElement("w:instrText")
            it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it.text = val
            r._r.append(it)
        else:
            r.text = val


def set_cell_margins(cell, top=70, bottom=70, left=110, right=110):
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
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_table_borders(table, border_color: str = "CBD5E1"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="1B2A6B"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="1B2A6B"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def remove_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="none"/><w:left w:val="none"/><w:bottom w:val="none"/>'
        '<w:right w:val="none"/><w:insideH w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def add_signature_grid_2x2(doc: Document, insert_before_p=None, compact: bool = False):
    """Build a crisp 2x2 borderless signature table for all 4 B.Tech students."""
    tbl = doc.add_table(rows=2, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    remove_table_borders(tbl)
    for r_idx in range(2):
        for c_idx in range(2):
            name, roll = STUDENTS[r_idx * 2 + c_idx]
            cell = tbl.cell(r_idx, c_idx)
            cell.width = Inches(CONTENT_WIDTH_IN / 2.0)
            set_cell_margins(cell, top=80 if compact else 110, bottom=80 if compact else 110, left=80, right=80)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            lines = [
                ("____________________________\n", False),
                (f"{name}\n", True),
                (f"Roll No.: {roll}\n", False),
                ("B.Tech CSE  |  Session: 2026\u20132027", False),
            ]
            for text, bold in lines:
                run = p.add_run(text)
                run.bold = bold
                run.font.name = "Times New Roman"
                run.font.size = Pt(10.5 if compact else 11.0)
    if insert_before_p is not None:
        insert_before_p._p.addprevious(tbl._tbl)
    return tbl


def parse_bbl_references() -> list[str]:
    """Parse all 44 bibliography entries cleanly in IEEE reference style from new_test.bbl."""
    raw = BBL_PATH.read_text(encoding="utf-8")
    blocks = raw.split(r"\bibitem")[1:]
    refs = []
    for blk in blocks:
        m = re.match(r"\{[^}]+\}\s*(.*)", blk, re.S)
        body = m.group(1) if m else blk
        body = body.replace(r"\end{thebibliography}", "")
        body = body.replace(r"\BIBentryALTinterwordspacing", "").replace(r"\BIBentrySTDinterwordspacing", "")
        body = body.replace(r"\hskip 1em plus 0.5em minus 0.4em\relax", "")
        body = body.replace("------,", "A. Mostafa and L. Lampe,")
        body = re.sub(r"\\emph\{\{([^{}]*)\}\}", r"\1", body)
        body = re.sub(r"\\emph\{([^{}]*)\}", r"\1", body)
        body = re.sub(r"\\url\{([^{}]*)\}", r"\1", body)
        body = body.replace("``{", '"').replace("},''", ',"').replace(",''", ',"').replace("}''", '"').replace("''", '"').replace("``", '"')
        body = body.replace(r"\&", "&").replace(r"{\`e}", "\u00e8").replace(r"\,", " ").replace("~", " ")
        body = re.sub(r"[{}]", "", body)
        body = body.replace("--", "\u2013")
        body = re.sub(r"\s+", " ", body).strip()
        refs.append(body)
    return refs


def add_body_para(doc: Document, text: str, align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY, space_after: float = 6.0):
    p = doc.add_paragraph()
    p.style = doc.styles["Normal"]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    return p


def add_rich_para(doc: Document, parts: list[tuple[str, bool, bool]], align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY, space_after: float = 6.0, style_name: str = "Normal"):
    p = doc.add_paragraph()
    p.style = doc.styles[style_name]
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    for text, bold, italic in parts:
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        r.font.name = "Times New Roman"
        r.font.size = Pt(12)
    return p


def add_bullet(doc: Document, lead: str, body: str):
    return add_rich_para(doc, [(lead + " ", True, False), (body, False, False)], align=WD_ALIGN_PARAGRAPH.LEFT, space_after=4.0, style_name="List Bullet")


def add_heading_1(doc: Document, title: str, page_break_before: bool = True):
    if page_break_before:
        doc.add_page_break()
    p = doc.add_paragraph(title, style="Heading 1")
    p.paragraph_format.keep_with_next = True
    return p


def add_heading_2(doc: Document, title: str):
    p = doc.add_paragraph(title, style="Heading 2")
    p.paragraph_format.keep_with_next = True
    return p


def add_equation(doc: Document, omml_el: etree._Element, eq_num: int):
    """Centered native Word OMML equation with right-aligned equation number."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    remove_table_borders(tbl)
    c0, c1 = tbl.cell(0, 0), tbl.cell(0, 1)
    c0.width = Inches(5.80)
    c1.width = Inches(0.70)
    c0.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
    c1.vertical_anchor = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(c0, top=40, bottom=40, left=40, right=40)
    set_cell_margins(c1, top=40, bottom=40, left=40, right=20)

    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    p0._p.append(copy.deepcopy(omml_el))

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(2)
    p1.paragraph_format.space_after = Pt(2)
    r = p1.add_run(f"({eq_num})")
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)


def add_figure_block(doc: Document, img_path: Path, caption_text: str, seq_num: int, width_in: float = 5.95):
    """Add centered figure with Word SEQ Caption beneath for List of Figures."""
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph(style="Caption")
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(8)
    r1 = p_cap.add_run("Figure ")
    r1.bold = True
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(10)
    add_field_xml(p_cap, " SEQ Figure \\* ARABIC ", str(seq_num), size_pt=10.0)
    r2 = p_cap.add_run(f": {caption_text}")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(10)


def add_styled_table(
    doc: Document,
    caption_text: str | None,
    seq_num: int | None,
    headers: list[str],
    rows: list[list[str]],
    col_widths: list[float],
    right_align_cols: set[int] | None = None,
    font_size: float = 9.5,
):
    """Add Word SEQ Table caption above (when numbered) + clean navy-header data table."""
    if caption_text is not None and seq_num is not None:
        p_cap = doc.add_paragraph(style="Caption")
        p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_cap.paragraph_format.space_before = Pt(8)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        r1 = p_cap.add_run("Table ")
        r1.bold = True
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10)
        add_field_xml(p_cap, " SEQ Table \\* ARABIC ", str(seq_num), size_pt=10.0)
        r2 = p_cap.add_run(f": {caption_text}")
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(10)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(tbl)
    right_cols = right_align_cols or set()

    # Header row
    tr_pr = tbl.rows[0]._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))
    for ci, h in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.width = Inches(col_widths[ci])
        set_cell_shading(cell, "1B2A6B")
        set_cell_margins(cell, top=80, bottom=80, left=90, right=90)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if ci in right_cols else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(h)
        r.bold = True
        r.font.name = "Times New Roman"
        r.font.size = Pt(font_size)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for ri, row in enumerate(rows, start=1):
        tr_pr_row = tbl.rows[ri]._tr.get_or_add_trPr()
        tr_pr_row.append(OxmlElement("w:cantSplit"))
        bg = "F8FAFC" if ri % 2 == 0 else "FFFFFF"
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.width = Inches(col_widths[ci])
            set_cell_shading(cell, bg)
            set_cell_margins(cell, top=65, bottom=65, left=90, right=90)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if ci in right_cols else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            r = p.add_run(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK_TEXT

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)
    return tbl


def update_front_matter(doc: Document):
    ps = list(doc.paragraphs)
    body = doc.element.body
    # Capture DOM references BEFORE inserting signature tables or trimming paragraphs
    abbr_tbl = doc.tables[0]
    p_body_start_el = ps[131]._p

    # 1. Cover Page (fit cleanly on Page 1)
    replace_para_text_keeping_format(ps[3], PROJECT_TITLE_CAPS)
    if ps[3].runs:
        ps[3].runs[0].font.size = Pt(18.0)
    replace_para_text_keeping_format(ps[4], PROJECT_SUBTITLE)
    if ps[4].runs:
        ps[4].runs[0].font.size = Pt(12.5)
    replace_para_text_keeping_format(ps[8], BRANCH_NAME)

    ps[1].paragraph_format.space_before = Pt(0)
    ps[1].paragraph_format.space_after = Pt(0)
    ps[1].add_run().font.size = Pt(4.0)
    for idx, sa_pt in ((2, 6), (3, 6), (4, 6), (5, 2), (6, 2), (7, 2), (8, 6), (9, 2), (10, 2), (11, 6), (12, 2), (13, 6), (14, 1), (15, 1), (16, 1), (17, 1)):
        ps[idx].paragraph_format.space_after = Pt(sa_pt)

    set_para_segments(
        ps[10],
        [
            (f"{STUDENTS[0][0]}  \u2022  {STUDENTS[1][0]}\n", True, False),
            (f"{STUDENTS[2][0]}  \u2022  {STUDENTS[3][0]}", True, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    set_para_segments(
        ps[11],
        [
            (f"{STUDENTS[0][1]}  |  {STUDENTS[1][1]}\n", False, False),
            (f"{STUDENTS[2][1]}  |  {STUDENTS[3][1]}", False, False),
        ],
        font_name="Times New Roman",
        size_pt=10.5,
        color=MUTED_TEXT,
        align=WD_ALIGN_PARAGRAPH.CENTER,
    )
    replace_para_text_keeping_format(ps[12], "Under the supervision of")
    replace_para_text_keeping_format(ps[13], f"{SUPERVISOR_NAME}, {SUPERVISOR_ROLE}")
    replace_para_text_keeping_format(ps[14], DEPARTMENT_CAPS)
    replace_para_text_keeping_format(ps[15], FACULTY_CAPS)
    replace_para_text_keeping_format(ps[18], SESSION_STR)

    # Ensure explicit page break before Certificate of Approval (P019)
    ps[18]._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:br w:type="page"/></w:r>'))

    student_cert_runs = [
        ("This is to certify that the project report entitled ", False, False),
        (f"\u201c{PROJECT_TITLE}\u201d", True, False),
        (" submitted by ", False, False),
        (STUDENTS[0][0], True, False),
        (" bearing Roll No. ", False, False),
        (STUDENTS[0][1], True, False),
        (", ", False, False),
        (STUDENTS[1][0], True, False),
        (" bearing Roll No. ", False, False),
        (STUDENTS[1][1], True, False),
        (", ", False, False),
        (STUDENTS[2][0], True, False),
        (" bearing Roll No. ", False, False),
        (STUDENTS[2][1], True, False),
        (", and ", False, False),
        (STUDENTS[3][0], True, False),
        (" bearing Roll No. ", False, False),
        (STUDENTS[3][1], True, False),
    ]

    # 2. Certificate of Approval (strictly Page 2)
    ps[28].paragraph_format.line_spacing = 1.40
    set_para_segments(
        ps[28],
        student_cert_runs
        + [
            (", has been approved as a study carried out and presented in a manner required for acceptance in partial fulfilment of the requirements for the award of the degree of ", False, False),
            ("Bachelor of Technology in Computer Science and Engineering", True, False),
            (" under Assam down town University. This approval does not necessarily endorse or accept every statement made, opinion expressed, or conclusion drawn in the report. It only signifies the acceptance of the project report for the purpose for which it was submitted.", False, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    for idx in (29, 30, 35, 36, 37, 38, 39, 40, 41):
        body.remove(ps[idx]._p)
    ps[31].paragraph_format.space_after = Pt(18)
    ps[34]._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:br w:type="page"/></w:r>'))

    # 3. Certificate from Supervisor (strictly Page 3)
    replace_para_text_keeping_format(ps[49], "CERTIFICATE FROM SUPERVISOR")
    ps[51].paragraph_format.line_spacing = 1.40
    ps[52].paragraph_format.line_spacing = 1.35
    set_para_segments(
        ps[51],
        student_cert_runs
        + [
            (" towards the partial fulfilment of the requirements for the award of the degree of ", False, False),
            ("Bachelor of Technology in Computer Science and Engineering", True, False),
            (" under Assam down town University is a bonafide work carried out by them under my supervision and guidance. This work has not been submitted previously for any other degree of this or any other University.", False, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    update_supervisor_txbx(ps[55])
    for idx in (53, 54, 58, 59, 60, 61, 62):
        body.remove(ps[idx]._p)
    ps[52].paragraph_format.space_after = Pt(24)
    ps[57]._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:br w:type="page"/></w:r>'))

    # 4. Certificate from External Examiner (strictly Page 4)
    ps[71].paragraph_format.line_spacing = 1.40
    ps[72].paragraph_format.line_spacing = 1.35
    set_para_segments(
        ps[71],
        student_cert_runs
        + [
            (" towards the partial fulfilment of the requirements for the award of the degree of ", False, False),
            ("Bachelor of Technology in Computer Science and Engineering", True, False),
            (" under Assam down town University is a bonafide work carried out by them under the supervision and guidance of ", False, False),
            (SUPERVISOR_NAME, True, False),
            (f", {SUPERVISOR_ROLE}, Assam down town University, Guwahati, and has been examined by me and found to be satisfactory.", False, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    for idx in (73, 74):
        body.remove(ps[idx]._p)
    ps[72].paragraph_format.space_after = Pt(28)
    ps[76]._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:br w:type="page"/></w:r>'))

    # 5. Clean orphaned floating signature boxes (P077..P090, P095) and build Declaration (Page 5)
    for idx in range(77, 91):
        strip_floating_drawings(ps[idx])
    strip_floating_drawings(ps[95])
    ps[96].text = ""

    set_para_segments(ps[79], [("DECLARATION", True, False)], font_name="Times New Roman", size_pt=14.0, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER)
    ps[80].text = ""
    ps[81].paragraph_format.line_spacing = 1.40
    set_para_segments(
        ps[81],
        [
            ("We hereby declare that the project report entitled ", False, False),
            (f"\u201c{PROJECT_TITLE}\u201d", True, False),
            (" submitted to Assam down town University in partial fulfilment of the requirements for the award of the degree of ", False, False),
            ("Bachelor of Technology in Computer Science and Engineering", True, False),
            (" is an authentic record of our work carried out under the supervision of ", False, False),
            (f"{SUPERVISOR_NAME}, {SUPERVISOR_ROLE}", True, False),
            (". All simulation code, empirical results, data tables, and references included in this report are reported honestly, and this work has not been submitted elsewhere for the award of any degree or diploma.", False, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    add_signature_grid_2x2(doc, insert_before_p=ps[83], compact=True)
    set_para_segments(ps[84], [("Date: ____________________\nPlace: Guwahati, Assam", True, False)], font_name="Times New Roman", size_pt=11.0, align=WD_ALIGN_PARAGRAPH.LEFT)
    for idx in (85, 86, 87, 88, 89):
        body.remove(ps[idx]._p)
    ps[90]._p.append(parse_xml(f'<w:r {nsdecls("w")}><w:br w:type="page"/></w:r>'))

    # 6. Acknowledgement (strictly Page 6)
    ps[94].paragraph_format.line_spacing = 1.40
    set_para_segments(
        ps[94],
        [
            ("We express our sincere gratitude to everyone who supported us throughout this B.Tech final year project. We extend heartfelt thanks to our Supervisor, ", False, False),
            (f"{SUPERVISOR_NAME}, {SUPERVISOR_ROLE}", True, False),
            (", for her sustained guidance, critical review, and helpful discussions on optical wireless security and mathematical modeling. We are also grateful to ", False, False),
            ("Dr. Aniruddha Deka", True, False),
            (", Dean I/C, Faculty of Computer Technology, and the faculty members of the Department of Computer Science & Engineering for providing the academic environment and feedback needed to complete this study. Finally, we thank our families and friends for their encouragement throughout the project.", False, False),
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )
    add_signature_grid_2x2(doc, insert_before_p=ps[96], compact=True)

    # 7. Abstract (P103)
    set_para_segments(
        ps[103],
        [
            ("Indoor visible light communication (VLC) relies on unshielded optical broadcast beams, exposing confidential links to nearby passive eavesdroppers. Combining friendly jamming with an optical reconfigurable intelligent surface (RIS) improves physical-layer secrecy by strengthening the legitimate link (Bob) and steering interference toward the eavesdropper (Eve), yet jointly controlling discrete jammer weights and RIS mirror configurations expands the control space fivefold from 625 to 3,125 discrete actions. Existing optical reinforcement learning studies seldom isolate how this action-space expansion affects finite-budget learning under matched neural architectures. This project implements a 3D indoor VLC simulator (5.0 m \u00d7 5.0 m \u00d7 3.0 m) combining Lambertian direct links and polygon-clipped 6-facet specular RIS optics, and evaluates an identical 11-frame CNN\u2013DND discrete controller (497,000 parameters) across three operating modes: No RIS (625 actions), Fixed Bob-aligned RIS (q=1, 625 actions), and Joint RIS/FJ control (q \u2208 {0..4}, 3,125 actions). Ninety matched training runs across budgets of 2,000, 5,000, and 10,000 slots (10 random seeds each) are evaluated over 1,000 frozen greedy slots per policy. At 10,000 slots, Fixed RIS improves utility over No RIS from 0.5005 \u00b1 0.0383 to 0.7056 \u00b1 0.0632 (+0.2051, p = 0.00034) and secrecy from 1.3205 to 1.5656 bps/Hz (+0.2451 bps/Hz). Joint control achieves mean utility 0.7239 \u00b1 0.0784 and secrecy 1.4839 \u00b1 0.0598 bps/Hz, yielding a non-significant primary utility difference versus Fixed RIS of +0.0183 (95% CI [\u22120.1677, +0.2043], p = 0.8289). Discrete enumeration confirms the nominal global optima (U* = 0.9959, R_s* = 1.8413 bps/Hz) already lie inside the Fixed q=1 subspace, while Joint control visits only 9.11% of its 3,125 actions by 10,000 slots. Supplementary zero-shot transfer probes and a current-domain 4-PAM BER diagnostic confirm severe performance loss under unadapted user movement and identify 20\u201330 dB QoS operating regions.", False, False)
        ],
        font_name="Times New Roman",
        size_pt=12.0,
        align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    )

    # 8. TOC, LOF, LOT dynamic Word fields
    for p_toc_sample in ps[106:123]:
        p_toc_sample.text = ""
    for p_rem in ps[107:123]:
        body.remove(p_rem._p)
    ps[106].text = ""
    add_field_xml(ps[106], ' TOC \\o "1-3" \\h \\z \\u ', "Right-click or update via Word to refresh Table of Contents.", size_pt=11.0)

    ps[125].text = ""
    add_field_xml(ps[125], ' TOC \\h \\z \\c "Figure" ', "Right-click or update via Word to refresh List of Figures.", size_pt=11.0)

    ps[128].text = ""
    add_field_xml(ps[128], ' TOC \\h \\z \\c "Table" ', "Right-click or update via Word to refresh List of Tables.", size_pt=11.0)

    # 9. Expand List of Abbreviations Table (captured via abbr_tbl BEFORE signature inserts!)
    abbrs = [
        ("4-PAM", "Four-Level Pulse Amplitude Modulation"),
        ("BER", "Bit Error Rate"),
        ("CI", "Confidence Interval"),
        ("CNN", "Convolutional Neural Network"),
        ("CSI", "Channel State Information"),
        ("DC", "Direct Current"),
        ("DND", "Differentiable Neural Dictionary"),
        ("DRL", "Deep Reinforcement Learning"),
        ("FJ", "Friendly Jamming"),
        ("FoV", "Field of View"),
        ("LED", "Light Emitting Diode"),
        ("LoS", "Line of Sight"),
        ("NLoS", "Non-Line of Sight"),
        ("OWC", "Optical Wireless Communication"),
        ("PD", "Photodiode"),
        ("PLS", "Physical Layer Security"),
        ("QoS", "Quality of Service"),
        ("RIS", "Reconfigurable Intelligent Surface"),
        ("SGD", "Stochastic Gradient Descent"),
        ("SNR", "Signal-to-Noise Ratio"),
        ("TD", "Temporal Difference"),
        ("VLC", "Visible Light Communication"),
    ]
    while len(abbr_tbl.rows) < len(abbrs) + 1:
        abbr_tbl.add_row()
    for ri, (short, full) in enumerate(abbrs, start=1):
        c0, c1 = abbr_tbl.cell(ri, 0), abbr_tbl.cell(ri, 1)
        c0.paragraphs[0].text = ""
        r0 = c0.paragraphs[0].add_run(short)
        r0.bold = True
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(10.5)
        c1.paragraphs[0].text = ""
        r1 = c1.paragraphs[0].add_run(full)
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10.5)

    # 10. Remove ALL template body elements starting from exact P131 element (no index-shift!)
    started = False
    for child in list(body):
        if child is p_body_start_el:
            started = True
        if started and not child.tag.endswith("sectPr"):
            body.remove(child)


def append_chapters_and_appendices(doc: Document):
    eq_texs = [
        r"G_{sr}^{\mathrm{dir}} = N_L\frac{(m+1)A_P}{2\pi d_{sr}^2}\cos^m\phi_{sr}\cos\psi_{sr}\,g_c, \quad 0 \le \psi_{sr} \le \Psi_c",
        r"h_{sr}^{\mathrm{dir}} = R_{\mathrm{PD}}\eta G_{sr}^{\mathrm{dir}}, \qquad h_{sr}(q) = h_{sr}^{\mathrm{dir}} + R_{\mathrm{PD}}\eta\sum_{k=1}^{6} G_{srk}^{\mathrm{RIS}}(q)",
        r"B(\mathbf{w}, q) = \frac{1}{2}\log_2\!\left(1 + \frac{2h_{AB}(q)^2 a^2}{\pi\mathrm{e}(\sigma_B^2 + 2b^2 a^2)}\right)",
        r"L_E(\mathbf{w}, q) = \min\!\left\{\log_2\frac{h_{AE}(q)}{e_J} + \frac{e_J}{h_{AE}(q)}\ell,\; \frac{h_{AE}(q)}{e_J}\ell\right\}",
        r"p_B(\mathbf{w}, q) = \frac{3}{4}\operatorname{erfc}\!\left(\sqrt{\frac{2P_T\big(h_{AB}(q)+b\big)^2}{5\sigma_B^2}}\right), \qquad P_T = 1.0",
        r"\max_{\pi}\; \mathbb{E}_{\pi}\!\left[\sum_{t=0}^{\infty}\beta^t U(\mathbf{w}_t,q_t)\right] \quad \text{s.t.}\; \mathbf{w}_t\in\mathcal{W}^4,\; q_t\in\mathcal{Q}_{\mathrm{mode}}",
        r"U(\mathbf{w}, q) = R_s(\mathbf{w}, q) - \delta_1 p_B(\mathbf{w}, q) - \delta_2 \sum_{i=1}^{4}|w_i|",
        r"\mathbf{S}'_k = \mathbf{S} - 2\big[(\mathbf{S} - \mathbf{M}_k)\cdot\mathbf{n}_k\big]\mathbf{n}_k",
        r"J_{srk} = \int_{\mathcal{C}_{srk}} \frac{m+1}{2\pi L^2} \cos^m\phi' \cos\psi'\,\mathbf{1}_{\mathrm{FOV}}\,dA",
        r"F_{sk} = \int_{\mathcal{T}_k} \frac{m+1}{2\pi d^2} \cos^m\phi\,[\cos\theta]_+\,dA",
        r"G_{srk}^{\mathrm{RIS}}(q) = \rho N_L \min(J_{srk}, F_{sk})",
        r"\mathbf{s}_t = \big[p_{B,t-1},\; R_{s,t-1},\; h_{AB}(q_{t-1}),\; E_{t-1}\big]^T",
        r"p_r(y \mid x) = \frac{1}{2b_r\sigma_r}\int_{-b_r}^{b_r}\varphi\!\left(\frac{y - h_{Ar}(q)x - u}{\sigma_r}\right)du",
        r"P_{b,B} = \frac{1}{8}\sum_{m,n=0}^{3} d_H(\boldsymbol{\beta}_m, \boldsymbol{\beta}_n)\int_{\tau_n}^{\tau_{n+1}} p_B(y \mid x_m)\,dy",
    ]
    omml_map = batch_convert_display_math(eq_texs)

    # CHAPTER 1
    add_heading_1(doc, "CHAPTER 1: INTRODUCTION", page_break_before=True)
    add_heading_2(doc, "1.1 Background")
    add_body_para(doc, "Visible Light Communication (VLC) uses existing solid-state Light Emitting Diode (LED) illumination to transmit high-rate data inside indoor rooms [1, 2]. By operating in the unlicensed optical spectrum, VLC avoids radio-frequency congestion and immune-to-EM-interference zones such as hospitals and offices. However, indoor lighting illuminates a wide physical footprint rather than a narrow fiber core. Any passive receiver placed inside the lighted room with an unblocked line of sight (LoS) can capture photons emitted by the ceiling fixtures, making eavesdropping possible [5, 8, 9].")
    add_body_para(doc, "Physical-layer security (PLS) protects wireless links using channel differences and controlled interference instead of relying solely on higher-layer cryptography [6, 7]. In indoor VLC, two physical tools work well together. Friendly Jamming (FJ) modulates auxiliary ceiling LEDs with artificial noise whose weights are chosen to degrade signal quality at an eavesdropper (Eve) while keeping distortion low at the intended user (Bob) [11, 12, 14]. An Optical Reconfigurable Intelligent Surface (RIS), built here as a steerable mirror array mounted on an indoor wall, adds controllable specular paths that focus data light toward Bob or redirect jamming light toward Eve [19, 20, 21, 35].")

    add_heading_2(doc, "1.2 Problem Statement")
    add_body_para(doc, "While analytical convex optimization solves friendly-jamming and RIS alignment problems under full channel knowledge, fast online room changes motivate Deep Reinforcement Learning (DRL) controllers [16, 17, 36]. Jointly selecting both the discrete four-LED jammer beamformer and the RIS mirror state seems promising, yet adding five discrete mirror codebook options multiplies the action set fivefold from 625 actions (jammer control alone) to 3,125 actions. Prior VLC security studies frequently change neural network width, input padding, or training slot counts simultaneously when adding RIS control [38], leaving unanswered whether observed gains stem from optical RIS physics or from uneven controller capacity. At the same time, finite discrete slot budgets may starve larger action spaces of exploration [23, 40].")

    add_heading_2(doc, "1.3 Aim and Objectives")
    add_body_para(doc, "The aim of this project is to implement, verify, and compare Fixed Bob-aligned Optical RIS control against Joint Optical RIS and Friendly Jamming control in an indoor VLC room under strictly matched neural architectures and training budgets. To achieve this aim, four measurable objectives were defined:")
    add_bullet(doc, "Objective 1 (Optical Channel & RIS Physics Model):", "Model a 5.0 m \u00d7 5.0 m \u00d7 3.0 m indoor VLC enclosure combining direct Lambertian LoS links and specular reflections from six 0.1591 m \u00d7 0.1591 m RIS mirror tiles evaluated via Sutherland\u2013Hodgman polygon clipping and numerical quadrature.")
    add_bullet(doc, "Objective 2 (Architecture-Matched DRL Controller):", "Standardize a Convolutional Neural Network with Differentiable Neural Dictionary (CNN\u2013DND) controller (497,000 parameters, 11-slot history input) across No-RIS, Fixed-RIS, and Joint RIS/FJ operating modes.")
    add_bullet(doc, "Objective 3 (Matched-Budget Study & Statistical Rigor):", "Execute 90 reproducible runs (3 schemes \u00d7 3 training budgets of 2,000, 5,000, and 10,000 slots \u00d7 10 seeds), evaluate frozen greedy policies over 1,000 slots each, and apply paired Student's t, Holm multiplicity, and exact sign-flip tests.")
    add_bullet(doc, "Objective 4 (Generalization, Channel Checks & 3D Visualization):", "Audit discrete grid optima across 3,125 actions, test zero-shot transfer under moved receivers, cross-check BER feasibility under a consistent 4-PAM physical model, and provide an interactive 3D optical web simulator.")

    add_heading_2(doc, "1.4 Scope of the Project")
    add_body_para(doc, "This project covers full mathematical and software simulation in Python/PyTorch, deterministic verification via 98 automated unit tests, a 90-run matched-budget empirical comparison, sensitivity checks for moved receivers and 4-PAM modulation, and a standalone interactive 3D web interface driven directly by Python backend channel calculations. Physical hardware fabrication of LED drivers or actuated MEMS mirror panels, continuous actor-critic policy gradients, and mobile-receiver online tracking lie outside the scope of this project.")

    add_heading_2(doc, "1.5 Organisation of the Report")
    add_body_para(doc, "Chapter 2 reviews prior literature on indoor VLC physical-layer security, optical RIS mirrors, and discrete DRL controllers. Chapter 3 formalizes problem definitions and design requirements. Chapter 4 presents channel equations, polygon-clipped RIS optics, and the CNN\u2013DND experimental protocol. Chapter 5 documents software implementation, module integration, and the interactive 3D user interface. Chapter 6 reports empirical results, paired statistics, finite-grid bounds, and sensitivity checks. Chapter 7 concludes with key takeaways and future extensions.")

    # CHAPTER 2
    add_heading_1(doc, "CHAPTER 2: LITERATURE REVIEW / RELATED WORK", page_break_before=True)
    add_heading_2(doc, "2.1 Overview of Existing Approaches")
    add_body_para(doc, "Early indoor VLC channel models established deterministic Lambertian LoS propagation characteristics for ceiling white LEDs [3, 4, 32]. Wyner introduced the degraded wiretap channel framework that quantifies secrecy capacity as the difference between legitimate and eavesdropper mutual information [6, 7, 24], and intensity-channel capacity bounds clarified optical transmit constraints [25]. Building on these principles, friendly jamming schemes use auxiliary LEDs to inject artificial interference [11, 12, 13, 14, 27, 28], while optical RIS mirror arrays and liquid-crystal elements steer non-line-of-sight reflections without active RF relays [19, 20, 21, 22, 33].")
    add_body_para(doc, "Because indoor channel optimization grows computationally expensive under frequent user updates, researchers turned to reinforcement learning [15, 16]. Xiao et al. and Liu et al. applied episodic CNN\u2013DND architectures to select discrete friendly-jamming weights online [17, 36, 37]. More recent studies introduced optical RIS elements into DRL-controlled secure VLC [38, 39], motivating rigorous comparison against strong fixed-alignment baselines [23, 40, 41, 42].")

    add_heading_2(doc, "2.2 Review of Relevant Studies")
    add_styled_table(
        doc,
        caption_text="Comparative Summary of Key Related Work in Secure VLC, Optical RIS, and DRL Control",
        seq_num=1,
        headers=["Study / Reference", "Control Mechanism", "Key Contribution", "Observed Gap Addressed Here"],
        rows=[
            ["Mostafa & Lampe [11, 12]", "Convex zero-forcing FJ", "Demonstrated positive VLC secrecy rates via null-space jamming", "Assumes exact CSI; excludes reconfigurable optical RIS paths"],
            ["Cho et al. [14]", "Simultaneous LED beamforming & FJ", "Analyzed spatial dependence on Eve location", "Offline static solution; no wall mirror tilt control"],
            ["Abdelhady et al. [19]", "Radiance mirror-array RIS model", "Proved mirror arrays focus beams strongly vs. metasurfaces", "Focuses on open-loop gain modeling rather than DRL"],
            ["Qian et al. [35]", "Mirror-array RIS secrecy optimization", "Jointly steers RIS tiles to improve secrecy capacity", "Iterative solver without real-time discrete slot learning"],
            ["Liu et al. [17] & Saifaldeen [38]", "CNN\u2013DND / Actor-Critic DRL", "Online discrete FJ control and IRS-assisted VLC secrecy", "Lacks matched CNN size & action-budget parity for Fixed vs. Joint RIS"],
            ["Liu et al. [39]", "Inverse model-driven optical RIS DRL", "Integrated geometry-aware pre-reflection guidance with RL", "Did not benchmark 5x discrete action growth under fixed slot budgets"],
        ],
        col_widths=[1.45, 1.45, 1.80, 1.80],
        font_size=9.0,
    )

    add_heading_2(doc, "2.3 Comparative Analysis")
    add_body_para(doc, "Across existing studies, two design choices repeatedly affect measured secrecy gains. First, analytical mirror models range from closed-form far-field approximations [22] to finite-aperture reflection integrals [19]; passive mirrors must enforce energy conservation so reflected capture never exceeds incident irradiance. Second, discrete RL agents with tabular or dictionary lookup converge predictably on small action sets [40, 41] but struggle when joint combinations expand the discrete action count |A| linearly across mirrors and jammers [23].")

    add_heading_2(doc, "2.4 Research and Engineering Gap")
    add_body_para(doc, "No prior benchmark directly isolated the trade-off between Fixed Bob-aligned RIS (625 actions) and Joint RIS/FJ (3,125 actions) when neural parameter count (497,000 parameters), input tensor width (11 \u00d7 11), random seeds, and training slot budgets are held equal. Moreover, prior reports rarely accompanied DRL evaluation with exhaustive finite-grid oracle bounds, family-wise statistical multiplicity corrections, zero-shot moved-user failure checks, and a physically consistent discrete PAM BER diagnostic. Closing these four measurement gaps defines this project.")

    # CHAPTER 3
    add_heading_1(doc, "CHAPTER 3: PROBLEM DEFINITION AND OBJECTIVES", page_break_before=True)
    add_heading_2(doc, "3.1 Problem Definition")
    add_body_para(doc, "Consider an indoor office measuring 5.0 m \u00d7 5.0 m \u00d7 3.0 m equipped with one central data LED (Alice) and four corner friendly-jamming fixtures (J1 to J4) mounted at the ceiling (z = 3.0 m). Both a legitimate receiver (Bob) and a passive eavesdropper (Eve) stand on a horizontal workplane (z = 0.85 m) facing upward. A passive 6-facet optical RIS mirror array mounted near the south wall controls specular reflections across discrete codebook indices q \u2208 {0, 1, 2, 3, 4}. At each discrete time slot t, the controller observes delayed link quality and past action histories and selects a 4-LED jammer weight vector w_t \u2208 {-1.0, -0.5, 0.0, 0.5, 1.0}^4 along with an allowed mirror state q_t to maximize discounted long-term utility balancing secrecy, Bob's BER, and jammer drive cost.")

    add_heading_2(doc, "3.2 Requirements Analysis")
    add_bullet(doc, "Functional Requirements:", "Deterministic 3D direct + RIS optical channel engine; uniform 11\u00d711 CNN\u2013DND agent API across No-RIS, Fixed-RIS, and Joint modes; atomic checkpoint persistence (.pt model weights and .json DND memory); reproducible 90-run experiment runner; interactive web UI plotting live 3D ray paths.")
    add_bullet(doc, "Non-Functional Requirements:", "Strict numerical determinism for frozen greedy replay (drift < 10^-10); zero silent failure under crash recovery via atomic file writes; complete testability via automated unit assertions; strict wall-clock resource isolation (--workers 2, single BLAS/Torch thread per worker).")

    add_heading_2(doc, "3.3 Proposed Solution and Objectives")
    add_body_para(doc, "Our solution pairs an exact Sutherland\u2013Hodgman clipped optical RIS simulator with an architecture-matched CNN\u2013DND control harness. By padding both 92-element (No-RIS / Fixed-RIS) and 103-element (Joint RIS) history vectors into identical 11 \u00d7 11 input tensors feeding the same 497,000-parameter CNN, any difference between Fixed and Joint performance at 2,000, 5,000, or 10,000 slots reflects the exploration cost and physical flexibility of the action space rather than network capacity bias.")

    add_heading_2(doc, "3.4 Feasibility and Constraints")
    add_body_para(doc, "All optical calculations run analytically per slot or can be pre-cached over discrete action indices (3,125 states), making 90 training runs of up to 10,000 slots feasible overnight on a multicore Windows workstation (~27 minutes per 10,000-slot run). Key physical constraints include non-negative LED intensity bias (limiting negative bipolar jammer modulation within the 0.1 modulation index), maximum mirror tilt capped at 85 degrees to prevent tile collision, and detector field-of-view cutoffs at 60 degrees semi-angle.")

    # CHAPTER 4
    add_heading_1(doc, "CHAPTER 4: PROPOSED METHODOLOGY AND SYSTEM DESIGN", page_break_before=True)
    add_heading_2(doc, "4.1 Overall Methodology")
    add_body_para(doc, "The methodology proceeds in four stages: (1) computing deterministic direct Lambertian and finite-aperture specular RIS optical gains across every fixture-to-receiver link; (2) defining explicit slot-level secrecy, BER, and L1 jammer amplitude utility metrics; (3) training matched CNN\u2013DND discrete agents across ten random seeds and three training budgets; and (4) auditing converged policies via frozen greedy evaluation, statistical multiplicity testing, zero-shot transfer, and a physical 4-PAM channel check.")

    add_heading_2(doc, "4.2 System Architecture")
    add_figure_block(doc, FIGS / "fig_system_model.png", "3D indoor VLC and optical RIS geometry (5.0 m \u00d7 5.0 m \u00d7 3.0 m) showing ceiling data LED Alice, four corner friendly jammers, six-facet south-wall optical RIS, legitimate receiver Bob, and eavesdropper Eve.", seq_num=1, width_in=5.85)
    add_body_para(doc, "Figure 1 illustrates the physical layout. Alice sits at ceiling center (2.5, 2.5, 3.0) m; the four friendly jammers sit symmetrically at (0.5, 0.5, 3.0), (0.5, 4.5, 3.0), (4.5, 0.5, 3.0), and (4.5, 4.5, 3.0) m. In the nominal study room, Bob is located at (1.5, 2.5, 0.85) m and Eve at (3.8, 2.5, 0.85) m. The south-wall RIS panel is centered at (2.5, 0.25, 2.6) m and arranged as a 2 \u00d7 3 mirror array.")

    add_heading_2(doc, "4.3 Module and Component Design")
    add_figure_block(doc, FIGS / "fig_control_workflow.png", "Closed-loop CNN\u2013DND training and frozen evaluation pipeline mapping 11-slot feedback histories into 180-D dictionary keys and discrete actions.", seq_num=2, width_in=6.15)
    add_body_para(doc, "As depicted in Figure 2, the controller operates around a modular separation between environment physics and DRL policy updates. Three major software modules compose the runtime: (a) an optical geometry engine computing virtual images and polygon clipping; (b) an evaluation reward module storing normalized link gains and computing per-slot utility; and (c) the PyTorch CNN\u2013DND agent implementing experience replay, epsilon-greedy action selection, TD target updates, and episodic dictionary storage.")

    add_heading_2(doc, "4.4 Mathematical Formulation and Control Algorithm")
    add_body_para(doc, "Direct Line-of-Sight and Effective Channels: For every ceiling fixture s in {A, J1, J2, J3, J4} and receiver r in {B, E} within detector field-of-view semi-angle 60 degrees, the direct optical channel gain follows the Lambertian propagation law [3, 32]:")
    add_equation(doc, omml_map[eq_texs[0]], 1)
    add_body_para(doc, "where N_L = 4 LEDs form each fixture, A_P = 10^-4 m^2 is photodiode area, Lambertian order m = 1.0, and concentrator gain g_c = 3.0. Multiplying by photodiode responsivity R_PD = 0.54 A/W and electrical-to-optical conversion factor eta = 1.0 W/A yields the effective direct and RIS-assisted electrical gains:")
    add_equation(doc, omml_map[eq_texs[1]], 2)
    add_body_para(doc, "Secrecy Rate, BER, and Optimization Objective: With jammer leakage b = h_JB(q)^T w at Bob, interference e_J = |h_JE(q)^T w| at Eve, and signal drive current a = 0.1 A, the paper-mode secrecy model [17] computes Bob's rate B(w, q) and Eve's leakage L_E(w, q) (for h_AE(q) > 0, e_J > 0, l = log2(sqrt(e))) as:")
    add_equation(doc, omml_map[eq_texs[2]], 3)
    add_equation(doc, omml_map[eq_texs[3]], 4)
    add_body_para(doc, "The instantaneous secrecy metric is R_s(w, q) = max(0, B(w, q) - L_E(w, q)) in bps/Hz, while Bob's modeled baseline BER term [17] with P_T = 1.0 and noise parameter sigma_B^2 = 1.3213e-13 is:")
    add_equation(doc, omml_map[eq_texs[4]], 5)
    add_body_para(doc, "Using discount factor beta = 0.5 and penalties delta_1 = 3.5 and delta_2 = 0.4, the agent solves the discounted infinite-horizon discrete control problem:")
    add_equation(doc, omml_map[eq_texs[5]], 6)
    add_equation(doc, omml_map[eq_texs[6]], 7)
    add_body_para(doc, "Notice the explicit nonnegative L1 jammer drive cost sum(|w_i|) in (7), preventing negative jammer vectors from turning into artificial energy gain. At high SNR, (5) underflows to 0.0 in IEEE-754 64-bit floating point, which prompted our independent 4-PAM diagnostic.")
    add_body_para(doc, "Finite-Aperture Optical RIS Specular Model: Each of the six square RIS facets (side length 0.15910 m, reflectivity rho = 0.85, tilt capped at 85 degrees) mirrors fixture position S across center M_k with unit normal n_k to form virtual source S'_k:")
    add_equation(doc, omml_map[eq_texs[7]], 8)
    add_body_para(doc, "Projecting rays from S'_k through facet corners onto the z = 0.85 m receiver plane and applying Sutherland\u2013Hodgman polygon clipping [43] against the receiver's effective square aperture yields clipped footprint C_srk. Integrating reflected irradiance over C_srk gives capture integral J_srk, while 3\u00d73 Gauss\u2013Legendre quadrature over mirror tile T_k gives incident fraction F_sk:")
    add_equation(doc, omml_map[eq_texs[8]], 9)
    add_equation(doc, omml_map[eq_texs[9]], 10)
    add_body_para(doc, "Energy conservation caps each tile's passive gain by the minimum of captured and intercepted optical flux:")
    add_equation(doc, omml_map[eq_texs[10]], 11)
    add_body_para(doc, "Codebook q in {0..4} selects: (0) RIS off; (1) all facets aimed Alice\u2192Bob; (2) facets aimed round-robin J1..J4\u2192Eve; (3) split aiming (facets 1\u20133 Alice\u2192Bob, 4\u20136 Jammers\u2192Eve); and (4) flat normal +y.")
    add_body_para(doc, "CNN\u2013DND State & 4-PAM Physical Diagnostic: At slot t, the agent observes the four previous-slot scalars:")
    add_equation(doc, omml_map[eq_texs[11]], 12)
    add_body_para(doc, "Zero-padding 11 historical state-action entries forms an 11\u00d711 tensor mapped through two conv layers (20 filters 3\u00d73, 40 filters 2\u00d72, ReLU) into 2,560 features and two dense layers (2560\u2192180\u2192180) outputting key k_t in R^180 (497,000 total parameters) queried against Gaussian-kernel DND dictionaries [18] via Q-learning updates (step 0.5, SGD lr 0.01, minibatch 4). Separately, to address BER formula asymmetry, equiprobable Gray 4-PAM symbols X in {-A, -A/3, A/3, A} with uniform jammer J ~ U[-A, A] and Gaussian noise yield exact conditional density p_r(y|x) and midpoint BER P_{b,B}:")
    add_equation(doc, omml_map[eq_texs[12]], 13)
    add_equation(doc, omml_map[eq_texs[13]], 14)

    add_heading_2(doc, "4.5 Simulation Parameters and Dataset Generation")
    add_styled_table(
        doc,
        caption_text="Parameters Used in the VLC, Optical RIS, and Matched CNN\u2013DND Simulations",
        seq_num=2,
        headers=["Parameter", "Value", "Parameter", "Value"],
        rows=[
            ["Room dimensions", "5.0 \u00d7 5.0 \u00d7 3.0 m", "RIS panel center", "(2.5, 0.25, 2.6) m"],
            ["Optical bias power / LED", "1.0 W (4 LEDs / fixture)", "RIS facet array & side", "2 \u00d7 3 (6 tiles), 0.1591 m"],
            ["Modulation index & bias", "0.10 (10%), 1.0 A", "Facet reflectivity / max tilt", "0.85 / 85\u00b0"],
            ["LED FoV & semi-angle", "60\u00b0 / 60\u00b0 (n_0 = 1.5)", "BER / L1 penalty weights", "delta_1 = 3.5, delta_2 = 0.4"],
            ["Photodiode area & R_PD", "1.0 cm\u00b2, 0.54 A/W", "History window & CNN input", "m_0 = 11 slots, 11 \u00d7 11"],
            ["Reference noise sigma_B^2", "1.3213 \u00d7 10^-13 W", "CNN total parameters", "497,000 (180-D key)"],
            ["Exploration eps_0 / min / decay", "0.15 / 0.02 / 0.998", "Q step / beta / SGD lr / batch", "0.5 / 0.5 / 0.01 / 4"],
        ],
        col_widths=[1.75, 1.50, 1.75, 1.50],
        font_size=9.0,
    )

    add_heading_2(doc, "4.6 Testing and Evaluation Plan")
    add_body_para(doc, "Each scheme (No RIS, Fixed RIS q=1, Joint RIS/FJ) was trained independently from empty dictionaries across ten seeds (42..51) at three budgets (2,000, 5,000, and 10,000 slots), totaling 90 runs. Immediately after training, exploration was disabled (epsilon = 0), network weights set to eval(), dictionaries frozen, and every model evaluated over 1,000 deterministic slots. Seeds act as independent replicates (n = 10, df = 9). Joint-minus-fixed utility at 10,000 slots serves as the pre-specified primary comparison; secondary contrasts use Holm step-down correction [44] across 18 contrasts and exact 1,024 sign-flip permutation checks.")

    # CHAPTER 5
    add_heading_1(doc, "CHAPTER 5: IMPLEMENTATION", page_break_before=True)
    add_heading_2(doc, "5.1 Development Environment")
    add_body_para(doc, "All modeling, training, statistical verification, and visual inspection pipelines were implemented in Python 3.12 on a 64-bit Windows workstation using PyTorch (CPU execution with single BLAS/Torch thread isolation per worker process, --workers 2, ~400 MB RAM/worker), NumPy, SciPy, and Matplotlib. Interactive 3D geometry visualization runs via Python's built-in HTTP server paired with an offline dependency-free HTML5 Canvas 2D projection client.")

    add_heading_2(doc, "5.2 Implementation of Core Modules")
    add_bullet(doc, "Channel & Optical RIS Physics:", "Direct gains use vectorized cosine power laws in IEEE-754 double precision. Polygon clipping computes convex-quadrilateral intersections between reflected tile frustums and detector squares via Sutherland\u2013Hodgman clipping [43] followed by triangle quadrature, guaranteeing zero non-physical energy gain.")
    add_bullet(doc, "Matched CNN\u2013DND Controller:", "Fixed m_0 = 11 across all schemes guarantees an identical 497,000-parameter FeatureCNN. Both 92-entry and 103-entry histories zero-pad cleanly into 11\u00d711 tensors. DND dictionaries map integer action IDs to normalized key arrays and scalar value estimates updated via Gaussian kernel weighting.")
    add_bullet(doc, "Atomic Experiment Runner:", "Writes JSON metrics and PyTorch weights (.pt + .json) to PID-qualified temporary files renamed atomically via os.replace, preserving protocol version metadata and preventing partial writes.")

    add_heading_2(doc, "5.3 Integration and Automated Quality Checks")
    add_body_para(doc, "Before running the full 90-run study, an automated 98-test suite checked coordinate transformations, Lambertian reciprocity, mirror energy conservation bounds, action-space feasibility (confirming every Fixed-RIS action achieves exact numerical parity in Joint mode to < 4.44e-16), and CNN architecture matching across schemes. After completion, all 90 saved checkpoints were reloaded and replayed greedily across 1,000 slots each (90,000 evaluation slots; 360,000 stored metric values), reproducing every stored score within 10^-10.")

    add_heading_2(doc, "5.4 Interactive 3D Room Visualization Interface")
    add_figure_block(doc, DEMO_FIG, "Interactive 3D optical VLC simulator web interface rendering the 5.0 m \u00d7 5.0 m \u00d7 3.0 m room, four corner jammers, south-wall 6-tile RIS array, and active optical links.", seq_num=3, width_in=5.80)
    add_body_para(doc, "To support interactive inspection during project demonstrations (Figure 3), we built a real-time web interface served locally over HTTP. The Canvas 3D engine projects ceiling fixtures, individual 0.159 m \u00d7 0.159 m RIS mirror normals, user coordinates, and beamformer amplitude states queried directly from the Python channel backend, supporting camera orbiting, preset receiver placements, and DRL slot-replay visualization.")

    add_heading_2(doc, "5.5 Challenges and Engineering Resolutions")
    add_bullet(doc, "Action-Space Architecture Mismatch:", "Default agent code inferred CNN input dimensions dynamically from state size, giving joint control a slightly larger network in early experiments. Fixing cnn_m0 = 11 with zero-padding removed this confound.")
    add_bullet(doc, "BER Underflow & Sign-Inversion Asymmetry:", "The baseline BER formula (5) includes (h_AB + b)^2 rather than symmetric absolute jamming, allowing signed jammer weights to create artificial cancellation bias and numerical underflow. Keeping (5) for main baseline continuity while adding the consistent current-domain 4-PAM diagnostic (13)\u2013(14) separated legacy artifacts from true modulation feasibility.")
    add_bullet(doc, "Concurrency Thrashing During Multi-Seed Execution:", "Unthrottled worker threads caused CPU contention; pinning one thread per worker (--workers 2) yielded steady execution across all 90 runs.")

    # CHAPTER 6
    add_heading_1(doc, "CHAPTER 6: RESULTS AND DISCUSSION", page_break_before=True)
    add_heading_2(doc, "6.1 Experimental Test Setup")
    add_body_para(doc, "Ninety matched training runs (3 schemes \u00d7 3 budgets \u00d7 10 seeds) were evaluated using fresh environment resets, frozen DND tables, and greedy action selection over 1,000 consecutive slots per policy. All reported statistics treat seed averages as independent samples (n = 10) rather than pooling slots.")

    add_heading_2(doc, "6.2 Frozen Evaluation Results Across Budgets")
    add_styled_table(
        doc,
        caption_text="Frozen Evaluation Means \u00b1 Seed-Level Standard Error (n = 10 Seeds per Scheme and Budget)",
        seq_num=3,
        headers=["Budget (Slots)", "Scheme", "Utility \u00b1 SE", "Secrecy (bps/Hz)", "Coverage (%)", "Train Time (s)"],
        rows=[
            ["2,000", "No RIS (q=0)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "28.59", "37.2"],
            ["2,000", "Fixed RIS (q=1)", "0.6178 \u00b1 0.0888", "1.4978 \u00b1 0.0793", "23.58", "41.3"],
            ["2,000", "Joint RIS/FJ", "0.6565 \u00b1 0.0813", "1.4565 \u00b1 0.0604", "4.26", "47.4"],
            ["5,000", "No RIS (q=0)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "34.94", "209.2"],
            ["5,000", "Fixed RIS (q=1)", "0.6396 \u00b1 0.0797", "1.4996 \u00b1 0.0786", "30.43", "207.8"],
            ["5,000", "Joint RIS/FJ", "0.6565 \u00b1 0.0813", "1.4565 \u00b1 0.0604", "6.12", "280.4"],
            ["10,000", "No RIS (q=0)", "0.5005 \u00b1 0.0383", "1.3205 \u00b1 0.0405", "45.36", "1781.7"],
            ["10,000", "Fixed RIS (q=1)", "0.7056 \u00b1 0.0632", "1.5656 \u00b1 0.0766", "41.30", "1608.2"],
            ["10,000", "Joint RIS/FJ", "0.7239 \u00b1 0.0784", "1.4839 \u00b1 0.0598", "9.11", "1632.2"],
        ],
        col_widths=[1.05, 1.35, 1.35, 1.35, 0.70, 0.70],
        right_align_cols={0, 4, 5},
        font_size=9.0,
    )
    add_figure_block(doc, FIGS / "fig1_budget_convergence.png", "Frozen evaluation utility and secrecy rate versus training budget with 95% Student's t confidence intervals across ten matched seeds.", seq_num=4, width_in=6.15)
    add_body_para(doc, "Table 3 and Figure 4 summarize performance across all 90 runs. At 10,000 slots, Fixed RIS (q = 1) reaches utility 0.7056 \u00b1 0.0632 and secrecy 1.5656 \u00b1 0.0766 bps/Hz, while Joint RIS/FJ reaches utility 0.7239 \u00b1 0.0784 and secrecy 1.4839 \u00b1 0.0598 bps/Hz. No RIS plateaus at utility 0.5005 \u00b1 0.0383 and secrecy 1.3205 \u00b1 0.0405 bps/Hz across all three budgets.")
    add_styled_table(
        doc,
        caption_text="Paired Seed-Level Contrasts at 10,000 Slots (n = 10 Seeds, df = 9, Two-Sided Unadjusted p)",
        seq_num=4,
        headers=["Scheme Contrast", "Metric", "Mean Difference", "95% Confidence Interval", "p-value"],
        rows=[
            ["Joint RIS/FJ \u2212 Fixed RIS", "Utility U", "+0.0183", "[\u22120.1677, +0.2043]", "0.82887"],
            ["Joint RIS/FJ \u2212 Fixed RIS", "Secrecy R_s (bps/Hz)", "\u22120.0817", "[\u22120.2996, +0.1362]", "0.41825"],
            ["Fixed RIS \u2212 No RIS", "Utility U", "+0.2051", "[+0.1220, +0.2881]", "0.00034"],
            ["Fixed RIS \u2212 No RIS", "Secrecy R_s (bps/Hz)", "+0.2451", "[+0.0999, +0.3902]", "0.00409"],
            ["Joint RIS/FJ \u2212 No RIS", "Utility U", "+0.2234", "[+0.0394, +0.4074]", "0.02261"],
            ["Joint RIS/FJ \u2212 No RIS", "Secrecy R_s (bps/Hz)", "+0.1634", "[\u22120.0226, +0.3494]", "0.07818"],
        ],
        col_widths=[1.85, 1.30, 1.05, 1.45, 0.85],
        right_align_cols={2, 4},
        font_size=9.0,
    )
    add_figure_block(doc, FIGS / "fig2_budget_paired_differences.png", "Paired seed-level differences (Joint RIS/FJ minus Fixed RIS) with 95% Student's t confidence intervals; zero lies well inside all intervals.", seq_num=5, width_in=5.95)
    add_body_para(doc, "Table 4 and Figure 5 test our primary hypothesis. At 10,000 slots, the paired utility difference (Joint minus Fixed) is +0.0183 (95% CI [\u22120.1677, +0.2043], t = 0.223, p = 0.8289), and the secrecy difference is \u22120.0817 bps/Hz (p = 0.4182). Because confidence intervals span wide negative and positive values, joint control does not improve significantly over fixed Bob alignment, nor are the two guaranteed statistically equivalent. Utility leans slightly positive for joint control only because joint policies converged with lower L1 jammer weight cost (1.90 vs. 2.15), trading secrecy rate for lower amplitude penalty.")

    add_heading_2(doc, "6.3 Statistical Multiplicity, Action Coverage, and Runtime")
    add_styled_table(
        doc,
        caption_text="Post-Hoc Multiplicity Sensitivity at 10,000 Slots Across All 18 Contrasts (Exact 1,024 Sign-Flip Patterns)",
        seq_num=5,
        headers=["Contrast", "Metric", "t-test p", "Holm p", "Sign-flip p", "Holm Sign-flip p"],
        rows=[
            ["Joint \u2212 Fixed RIS", "U", "0.82887", "1.00000", "0.83594", "1.00000"],
            ["Joint \u2212 Fixed RIS", "R_s", "0.41825", "1.00000", "0.41992", "1.00000"],
            ["Fixed \u2212 No RIS", "U", "0.00034", "0.00614", "0.00391", "0.07031"],
            ["Fixed \u2212 No RIS", "R_s", "0.00409", "0.06956", "0.00781", "0.13281"],
            ["Joint \u2212 No RIS", "U", "0.02261", "0.31661", "0.02539", "0.38086"],
            ["Joint \u2212 No RIS", "R_s", "0.07818", "1.00000", "0.08789", "0.99023"],
        ],
        col_widths=[1.75, 0.75, 0.95, 0.95, 1.00, 1.10],
        right_align_cols={2, 3, 4, 5},
        font_size=9.0,
    )
    add_figure_block(doc, FIGS / "fig3_budget_coverage_and_q.png", "Training action-space coverage percentage across budgets (left) and modal RIS state selections during evaluation of Joint RIS/FJ runs (right).", seq_num=6, width_in=6.10)
    add_figure_block(doc, FIGS / "fig4_computational_scaling.png", "Mean wall-clock training runtime per run versus slot budget under shared multi-worker execution.", seq_num=7, width_in=4.40)
    add_body_para(doc, "Table 5 verifies robustness across the full 18-contrast exploratory family: Fixed RIS versus No RIS utility remains significant under Holm-t (p = 0.00614), though Holm sign-flip reaches p = 0.07031. Why joint control falls below Fixed RIS optimality is clarified by enumerating all 3,125 discrete actions in the nominal room: alignment q = 1 already attains both the global finite-grid maximum utility (U* = 0.995914) and maximum secrecy (R_s* = 1.841295 bps/Hz). As shown in Figure 6, by 10,000 slots Joint RIS visits only 284.8 of 3,125 choices (9.11% coverage vs. 41.30% for Fixed RIS), leaving four of ten seeds trapped in suboptimal configurations q in {2, 3, 4}. Figure 7 shows wall-clock runtimes scaled superlinearly with slot count (~1,608 to 1,782 s at 10,000 slots) due to growing DND lookup dictionaries.")

    add_heading_2(doc, "6.4 Spatial Sensitivity, Zero-Shot Transfer, and 4-PAM Checks")
    add_figure_block(doc, FIGS / "fig_spatial_secrecy.png", "Spatial secrecy metric across a 21\u00d721 receiver grid (z = 0.85 m) under Fixed RIS (q = 1) and nominal optimal beamformer w = [0, 0, \u22120.5, 1.0]^T.", seq_num=8, width_in=5.85)
    add_styled_table(
        doc,
        caption_text="Discrete Finite-Grid Oracle Utilities Across Five Spatial Layouts",
        seq_num=6,
        headers=["Room Geometry", "No RIS U*", "Fixed RIS U*", "Joint RIS U*", "Optimal q*"],
        rows=[
            ["Nominal (Bob 1.5,2.5 | Eve 3.8,2.5)", "0.7119", "0.9959", "0.9959", "1"],
            ["Changed positions (Bob 2.0,3.0 | Eve 3.5,1.5)", "0.9550", "1.0418", "1.0418", "1"],
            ["Swapped receivers (Bob \u2194 Eve)", "0.7119", "0.7409", "0.7719", "2"],
            ["Nearby Eve (Bob 1.8,1.6 | Eve 1.9,1.7)", "0.0000", "0.0000", "0.0000", "0"],
            ["Colocated Bob and Eve", "0.0000", "0.0000", "0.0000", "0"],
        ],
        col_widths=[2.50, 1.00, 1.00, 1.00, 1.00],
        right_align_cols={1, 2, 3, 4},
        font_size=9.0,
    )
    add_figure_block(doc, FIGS / "fig_release_geometry_transfer.png", "Zero-shot transfer utility of nominal-trained 10,000-slot policies across altered layouts (left) and optimality gaps versus same-room oracles (right).", seq_num=9, width_in=5.85)
    add_body_para(doc, "Figure 8 and Table 6 show spatial vulnerability: secrecy collapses toward zero whenever Eve approaches Bob closely or enters colocated geometry. Figure 9 tests zero-shot transfer by evaluating the 30 nominal 10,000-slot policies across altered layouts without retraining (200 frozen slots per policy, RIS codebook updated). Performance breaks cleanly across all modes: in changed positions, utility drops to \u22120.7876 to \u22120.5608 (oracle gaps of 1.60 to 1.83); when swapped, none of the policies switches to q* = 2; and under colocation, frozen policies still drive jammer amplitudes resulting in negative utilities (\u22120.86 to \u22120.76) against the zero-jamming oracle.")
    add_styled_table(
        doc,
        caption_text="Current-Domain 4-PAM Finite-Grid Max Secrecy Rate (bits/use) Subject to BER <= 10^-3",
        seq_num=7,
        headers=["Geometry", "Reference SNR (dB)", "No RIS", "Fixed RIS (q=1)", "Joint RIS"],
        rows=[
            ["Nominal", "10", "--", "--", "--"],
            ["Nominal", "20", "1.6586", "1.6638", "1.6673"],
            ["Nominal", "30", "1.6463", "1.6463", "1.6504"],
            ["Changed positions", "10", "--", "--", "--"],
            ["Changed positions", "20", "1.7009", "1.7009", "1.7315"],
            ["Changed positions", "30", "1.6809", "1.6809", "1.7135"],
            ["Colocated", "10", "--", "--", "--"],
            ["Colocated", "20", "0.0000", "0.0000", "0.0000"],
            ["Colocated", "30", "0.0000", "0.0000", "0.0000"],
        ],
        col_widths=[1.80, 1.30, 1.10, 1.20, 1.10],
        right_align_cols={1, 2, 3, 4},
        font_size=9.0,
    )
    add_figure_block(doc, FIGS / "fig_release_calibrated.png", "Current-domain 4-PAM QoS-feasible grid optima across reference SNRs; missing points at 10 dB indicate BER > 10^-3 across all 3,125 actions.", seq_num=10, width_in=5.85)
    add_body_para(doc, "Table 7 and Figure 10 confirm physical feasibility under the consistent 4-PAM channel diagnostic. At 10 dB reference SNR, no candidate action satisfies P_b,B <= 10^-3. At 20 dB and 30 dB, positive QoS-feasible secrecy emerges (1.65 to 1.73 bits/channel use in non-colocated rooms), while colocated users remain identically at 0.0000 bits/use, verifying numerical calibration accuracy.")

    add_heading_2(doc, "6.5 Discussion and Limitations")
    add_body_para(doc, "Five concrete engineering limitations apply to these experiments: (1) all 90 training runs assume stationary coordinates with known eavesdropper geometry; (2) continuous actor-critic action policies [38] and dynamic user tracking were excluded to keep discrete comparison exact; (3) mechanical RIS tilt latency, actuator power consumption, and diffraction fringes around facet edges are idealized; (4) main-loop benchmarks intentionally preserve the baseline BER equation (5) and noise parameter for historical parity, so true modulation QoS must be read alongside the 4-PAM diagnostic; and (5) policies learned in one fixed room cannot transfer zero-shot to arbitrary floor coordinates without retraining or location-conditioned state features.")

    # CHAPTER 7
    add_heading_1(doc, "CHAPTER 7: CONCLUSION AND FUTURE SCOPE", page_break_before=True)
    add_heading_2(doc, "7.1 Conclusion")
    add_body_para(doc, "This project developed and audited a complete simulation testbed for secure indoor Visible Light Communication combining Friendly Jamming and a 6-facet Optical RIS under CNN\u2013DND discrete control. By standardizing network capacity (497,000 parameters, m_0 = 11) and slot budgets across 90 training runs, our comparison demonstrated that activating Bob-aligned Optical RIS yields reliable secrecy and utility gains over an unassisted jammer baseline (+0.2051 utility improvement at 10,000 slots, p = 0.00034). At the same time, enlarging the discrete action space fivefold to jointly control mirror codebooks did not produce a statistically significant advantage over fixed Bob alignment (p = 0.8289), because fixed alignment already contains the nominal global optimum while flat epsilon-greedy search visits less than 10% of the 3,125 joint actions.")

    add_heading_2(doc, "7.2 Major Outcomes")
    add_bullet(doc, "Verified Optical RIS + VLC Channel Simulator:", "Integrated direct Lambertian links with polygon-clipped passive mirror gains backed by 98 passing automated unit tests.")
    add_bullet(doc, "Reproducible 90-Run Matched Dataset:", "Archived trained weights, DND dictionaries, and JSON histories with verified < 10^-10 deterministic replay across 90,000 evaluation slots.")
    add_bullet(doc, "Diagnostic Boundary Clarification:", "Quantified both zero-shot receiver-movement vulnerability and 20\u201330 dB 4-PAM BER feasibility.")
    add_bullet(doc, "Interactive 3D Demonstration Platform:", "Delivered an offline real-time 3D web tool visualizing room geometry, mirror orientations, and live optical beam weights.")

    add_heading_2(doc, "7.3 Future Scope")
    add_bullet(doc, "Factorized & Hierarchical Policy Gradients:", "Decompose jammer weights and RIS codebook updates into a slow outer mirror selector and a fast inner actor-critic jammer policy, eliminating the 5x lookup slowdown and sparse action coverage bottleneck.")
    add_bullet(doc, "Domain Randomization for Spatial Generalization:", "Train location-conditioned DRL policies across randomized Bob and Eve coordinates and noisy CSI observations rather than static room coordinates.")
    add_bullet(doc, "Benchtop Optical Hardware Testbed:", "Connect the discrete controller to physical ceiling LEDs, fast liquid-crystal or micro-servo mirror actuators, and amplified silicon photodiodes to validate real BER margins.")

    # REFERENCES
    add_heading_1(doc, "REFERENCES", page_break_before=True)
    refs = parse_bbl_references()
    for idx, ref in enumerate(refs, start=1):
        p = doc.add_paragraph()
        p.style = doc.styles["Normal"]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.10
        r = p.add_run(f"[{idx}] {ref}")
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)

    # APPENDICES
    add_heading_1(doc, "APPENDICES", page_break_before=True)
    add_heading_2(doc, "APPENDIX A: Coordinate Layout & Optical Calibration Notes")
    add_body_para(doc, "All simulations share a Cartesian coordinate system with origin at the floor corner (0, 0, 0) m, ceiling at z = 3.0 m, and receiver workplane at z = 0.85 m. Central LED Alice rests at (2.50, 2.50, 3.00) m pointing strictly downward along (0, 0, -1). Friendly jammers J1..J4 sit at corners (0.5, 0.5, 3.0), (0.5, 4.5, 3.0), (4.5, 0.5, 3.0), and (4.5, 4.5, 3.0) m. The south-wall 2\u00d73 RIS mirror panel centers at (2.50, 0.25, 2.60) m with facet spacing 0.333 m horizontally and 0.25 m vertically. Each facet side length is 0.9 \u00d7 min(1/3, 0.25) / sqrt(2) = 0.15910 m, guaranteeing collision-free tilt across every orientation up to 85 degrees. During calibrated 4-PAM checks, numerical quadrature of (13) and (14) agreed within 0.0025 against independent 300,000-symbol Monte Carlo trials and integrated within < 10^-8 precision.")

    add_heading_2(doc, "APPENDIX B: Key Project Repository Modules")
    add_bullet(doc, "ris_vlc_env.py / optical_ris.py:", "Implements 3D Lambertian LoS propagation, mirror-array virtual images, Sutherland\u2013Hodgman polygon clipping, 3\u00d73 Gauss\u2013Legendre power-conservation bounds, and environment stepping.")
    add_bullet(doc, "cnn_dnd_agent.py:", "Implements the 497,000-parameter FeatureCNN encoder (11\u00d711 tensor input to 180-D key), Gaussian-kernel DND episodic lookup dictionaries, epsilon-greedy exploration, and PyTorch SGD replay updates.")
    add_bullet(doc, "scripts/run_matched_budget_study.py:", "Orchestrates the 90-run matched study across seeds {42..51} and budgets {2k, 5k, 10k} with worker isolation and atomic .pt/.json checkpoint persistence.")
    add_bullet(doc, "scripts/revise_manuscript_evidence.py & app_server.py:", "Verifies discrete action algebra across all 3,125 actions, computes Holm and sign-flip multiplicity statistics, regenerates evidence plots, and serves the interactive 3D simulator on localhost.")

    add_heading_2(doc, "APPENDIX C: Verification Matrix & Demo User Guide")
    add_styled_table(
        doc,
        caption_text="Automated Verification and Deterministic Audit Matrix",
        seq_num=8,
        headers=["Verification Check", "Scope Covered", "Observed Result"],
        rows=[
            ["Unit Regression Suite", "98 geometry, channel, RIS conservation, and controller tests", "98 / 98 passed (0 failures)"],
            ["Deterministic Policy Replay", "All 90 saved checkpoints \u00d7 1,000 greedy evaluation slots", "360,000 metrics matched within < 10^-10"],
            ["Action Feasibility Invariant", "All 625 Fixed-RIS actions embedded inside Joint RIS space", "Exact numerical match (< 4.44 \u00d7 10^-16)"],
            ["Statistical Multiplicity Suite", "18 paired contrasts across 3 budgets and 1,024 sign-flip permutations", "All Holm & permutation p-values verified"],
            ["Zero-Shot Geometry Transfer", "30 nominal 10k policies across 4 changed geometries (24,000 slots)", "Negative transfer & colocation 0 secrecy confirmed"],
            ["4-PAM Monte Carlo Check", "Current-domain numerical integration vs. 300k-symbol Monte Carlo", "Integration error < 10^-8; MC match < 0.0025"],
        ],
        col_widths=[1.85, 2.55, 2.10],
        font_size=9.0,
    )
    add_body_para(doc, "To run the interactive 3D simulation demo locally, start the Python backend via 'python app_server.py' from the project root and open http://127.0.0.1:8000/demo in a browser. Preset buttons allow switching Bob and Eve positions, manually inspecting discrete codebook states q in {0..4}, replaying trained DRL slots, and verifying live optical gains computed directly from the backend channel model.")


def build_report():
    shutil.copy2(TEMPLATE_DOCX, OUT_DOCX)
    doc = Document(str(OUT_DOCX))
    update_front_matter(doc)
    append_chapters_and_appendices(doc)
    doc.save(str(OUT_DOCX))
    print(f"Saved {OUT_DOCX}")


if __name__ == "__main__":
    build_report()
