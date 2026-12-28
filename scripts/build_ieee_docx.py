#!/usr/bin/env python3
"""
Builds manuscript/research_draft_v2/main.docx directly from main.tex + main.bbl
in IEEE Transactions two-column journal style:
- Native editable Word OMML equations (via Pandoc LaTeX->OMML, zero image equations)
- Real editable Word tables (Tables I-VI + Algorithm 1) with captions above tables
- Embedded high-res Figures 1-9 with captions below figures
- Working Word cross-references (REF fields + bookmark hyperlinks) for equations,
  figures, tables, algorithm, sections, and compressed IEEE citations [1]-[44]
- Two-column body with continuous 1-column spans for wide figures/tables
"""

from __future__ import annotations

import argparse
import copy
import re
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.opc.packuri import PackURI
from docx.opc.part import XmlPart
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "manuscript" / "research_draft_v2"

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

BOOKMARK_ID = 10


def find_pandoc() -> Path:
    candidates = [
        Path(r"C:\Users\victu\AppData\Local\Pandoc\pandoc.exe"),
        Path(r"C:\Program Files\Pandoc\pandoc.exe"),
    ]
    for c in candidates:
        if c.exists():
            return c
    found = list((ROOT / ".tools").rglob("pandoc.exe")) if (ROOT / ".tools").exists() else []
    if found:
        return found[0]
    raise FileNotFoundError("pandoc.exe not found")


def next_bm_id() -> str:
    global BOOKMARK_ID
    BOOKMARK_ID += 1
    return str(BOOKMARK_ID)


def sanitize_tex_for_pandoc(expr: str) -> str:
    s = expr.strip()
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = s.replace(r"\allowbreak", "")
    s = re.sub(r"\{\\rm\s+([^{}]*)\}", r"\\mathrm{\1}", s)
    s = re.sub(r"\\(mathcal|mathbf)\s*([A-Za-z0-9])", r"\\\1{\2}", s)
    return s.strip()


def normalize_word_display_expr(expr: str) -> str:
    """Unwrap column-forced aligned splits for Eqs. (4) and (5) so Word centers them cleanly on 1 line."""
    s = expr.strip()
    if r"\label{eq:eve}" in s and r"\begin{aligned}" in s:
        return (
            r"L_E(\mathbf{w}, q) = \min\!\left\{\log_2\frac{h_{AE}(q)}{e_J} + "
            r"\frac{e_J}{h_{AE}(q)}\ell,\, \frac{h_{AE}(q)}{e_J}\ell\right\}.\label{eq:eve}"
        )
    if r"\label{eq:ber}" in s and r"\begin{aligned}" in s:
        return (
            r"p_B(\mathbf{w}, q) = \frac{3}{4}\operatorname{erfc}\!\left(\sqrt{"
            r"\frac{2P_T\big(h_{AB}(q)+b\big)^2}{5\sigma_B^2}}\right), \qquad P_T = 1.0,\label{eq:ber}"
        )
    return s


def batch_convert_math(display_exprs: list[str], inline_exprs: list[str]) -> tuple[dict[str, etree._Element], dict[str, etree._Element]]:
    """Convert all display & inline LaTeX math expressions to native Word OMML via Pandoc."""
    pandoc = find_pandoc()
    uniq_disp = list(dict.fromkeys(display_exprs))
    uniq_inl = list(dict.fromkeys(inline_exprs))

    lines = [r"\documentclass{article}", r"\usepackage{amsmath,amssymb}", r"\begin{document}"]
    for i, expr in enumerate(uniq_disp):
        cleaned = sanitize_tex_for_pandoc(expr)
        lines.append(f"DISPSTART{i:04d}DISPEND")
        lines.append(r"\[" + "\n" + cleaned + "\n" + r"\]")
    for i, expr in enumerate(uniq_inl):
        cleaned = sanitize_tex_for_pandoc(expr)
        lines.append(f"INLSTART{i:04d}INLEND ${cleaned}$")
    lines.append(r"\end{document}")

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        tex_path = td_path / "math_batch.tex"
        docx_path = td_path / "math_batch.docx"
        tex_path.write_text("\n\n".join(lines), encoding="utf-8")
        res = subprocess.run(
            [str(pandoc), str(tex_path), "--from=latex", "--to=docx", "-o", str(docx_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        if "Could not convert TeX math" in res.stderr:
            raise RuntimeError(f"Pandoc math conversion warning:\n{res.stderr}")

        with zipfile.ZipFile(docx_path) as zf:
            xml_bytes = zf.read("word/document.xml")

    root = etree.fromstring(xml_bytes)
    body = root.find(f"{{{W_NS}}}body")
    paras = body.findall(f"{{{W_NS}}}p")

    disp_map: dict[str, etree._Element] = {}
    inl_map: dict[str, etree._Element] = {}

    idx = 0
    while idx < len(paras):
        txt = "".join(paras[idx].itertext())
        dm = re.search(r"DISPSTART(\d{4})DISPEND", txt)
        if dm and idx + 1 < len(paras):
            orig = uniq_disp[int(dm.group(1))]
            omath_para = paras[idx + 1].find(f"{{{M_NS}}}oMathPara")
            if omath_para is None:
                omath = paras[idx + 1].find(f"{{{M_NS}}}oMath")
                if omath is not None:
                    omath_para = etree.Element(f"{{{M_NS}}}oMathPara")
                    omath_para.append(copy.deepcopy(omath))
            if omath_para is None:
                raise RuntimeError(f"Missing oMathPara for display expr: {orig}")
            disp_map[orig] = copy.deepcopy(omath_para)
            idx += 2
            continue

        im = re.search(r"INLSTART(\d{4})INLEND", txt)
        if im:
            orig = uniq_inl[int(im.group(1))]
            omath = paras[idx].find(f"{{{M_NS}}}oMath")
            if omath is None:
                # Try oMathPara fallback
                omp = paras[idx].find(f"{{{M_NS}}}oMathPara")
                if omp is not None:
                    omath = omp.find(f"{{{M_NS}}}oMath")
            if omath is None:
                raise RuntimeError(f"Missing oMath for inline expr: {orig}")
            inl_map[orig] = copy.deepcopy(omath)
        idx += 1

    assert len(disp_map) == len(uniq_disp), (len(disp_map), len(uniq_disp))
    assert len(inl_map) == len(uniq_inl), (len(inl_map), len(uniq_inl))
    return disp_map, inl_map


def set_omath_font_size(omath_el: etree._Element, half_pts: int = 19) -> etree._Element:
    """Apply font sizing to OMML runs while preserving strict OOXML element order (m:rPr before w:rPr)."""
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
        sz = rPr.find(f"{{{W_NS}}}sz")
        if sz is None:
            sz = etree.SubElement(rPr, f"{{{W_NS}}}sz")
        sz.set(f"{{{W_NS}}}val", str(half_pts))
        szCs = rPr.find(f"{{{W_NS}}}szCs")
        if szCs is None:
            szCs = etree.SubElement(rPr, f"{{{W_NS}}}szCs")
        szCs.set(f"{{{W_NS}}}val", str(half_pts))
    return el


def style_run(run, size_pt: float = 9.5, bold: bool = False, italic: bool = False, underline: bool = False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    run.underline = underline


def add_bookmark_around_run(paragraph, bm_name: str, text: str, size_pt: float = 9.5, bold: bool = False, italic: bool = False):
    bm_id = next_bm_id()
    b_start = OxmlElement("w:bookmarkStart")
    b_start.set(qn("w:id"), bm_id)
    b_start.set(qn("w:name"), bm_name)
    paragraph._p.append(b_start)

    run = paragraph.add_run(text)
    style_run(run, size_pt=size_pt, bold=bold, italic=italic)

    b_end = OxmlElement("w:bookmarkEnd")
    b_end.set(qn("w:id"), bm_id)
    paragraph._p.append(b_end)
    return run


def add_ref_field(paragraph, bm_name: str, display_text: str, size_pt: float = 9.5, bold: bool = False, italic: bool = False):
    """Insert a genuine Word REF cross-reference field with hyperlink (\\h) and cached display text."""
    r_begin = paragraph.add_run()
    style_run(r_begin, size_pt=size_pt, bold=bold, italic=italic)
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fc_begin)

    r_instr = paragraph.add_run()
    style_run(r_instr, size_pt=size_pt, bold=bold, italic=italic)
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = f" REF {bm_name} \\h "
    r_instr._r.append(it)

    r_sep = paragraph.add_run()
    style_run(r_sep, size_pt=size_pt, bold=bold, italic=italic)
    fc_sep = OxmlElement("w:fldChar")
    fc_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fc_sep)

    r_disp = paragraph.add_run(display_text)
    style_run(r_disp, size_pt=size_pt, bold=bold, italic=italic)

    r_end = paragraph.add_run()
    style_run(r_end, size_pt=size_pt, bold=bold, italic=italic)
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fc_end)


def add_internal_hyperlink(paragraph, anchor: str, display_text: str, size_pt: float = 9.5):
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("w:anchor"), anchor)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(round(size_pt * 2))))
    rPr.append(rFonts)
    rPr.append(sz)
    rPr.append(szCs)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = display_text
    r.append(t)
    hl.append(r)
    paragraph._p.append(hl)


def add_external_hyperlink(paragraph, url: str, display_text: str, size_pt: float = 8.0):
    r_id = paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(size_pt * 2))))
    szCs = OxmlElement("w:szCs")
    szCs.set(qn("w:val"), str(int(round(size_pt * 2))))
    rPr.append(rFonts)
    rPr.append(sz)
    rPr.append(szCs)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = display_text
    r.append(t)
    hl.append(r)
    paragraph._p.append(hl)


def compress_citation_runs(nums: list[int]) -> list[tuple[str, int | None]]:
    """Format sorted/unsorted citation numbers into IEEE range tokens with bookmark anchors."""
    ordered = sorted(set(nums))
    tokens: list[tuple[str, int | None]] = [("[", None)]
    i = 0
    while i < len(ordered):
        if i > 0:
            tokens.append(("], [", None))
        start = ordered[i]
        end = start
        while i + 1 < len(ordered) and ordered[i + 1] == end + 1:
            end = ordered[i + 1]
            i += 1
        if end - start >= 2:
            tokens.append((str(start), start))
            tokens.append(("]–[", None))
            tokens.append((str(end), end))
        elif end == start + 1:
            tokens.append((str(start), start))
            tokens.append(("], [", None))
            tokens.append((str(end), end))
        else:
            tokens.append((str(start), start))
        i += 1
    tokens.append(("]", None))
    return tokens


def emit_rich_tex(
    paragraph,
    tex_text: str,
    inl_map: dict[str, etree._Element],
    key_to_num: dict[str, int],
    ref_map: dict[str, tuple[str, str]],
    size_pt: float = 9.5,
    bold: bool = False,
    italic: bool = False,
    uppercase_plain: bool = False,
):
    """Emit inline text with native OMML math, clickable citations, and Word REF cross-references."""
    t = tex_text.strip()
    t = re.sub(r"\\IEEEPARstart\{([^}]*)\}\{([^}]*)\}", r"\1\2", t)
    t = re.sub(r"\\mbox\{([^}]*)\}", r"\1", t)
    t = t.replace("---", "—").replace("--", "–").replace(r"\ ", " ").replace("~", " ")
    t = t.replace(r"\%", "%").replace(r"\&", "&").replace(r"\,", " ")
    # Keep hyphenated single-letter statistical terms ($p$-values, $t$-test) flush without OMML padding
    t = re.sub(r"\$([A-Za-z])\$(-[A-Za-z]+)", r"\\emph{\1}\2", t)

    pattern = re.compile(
        r"(\$[^$]+\$|\\cite\{[^}]+\}|\\eqref\{[^}]+\}|\\ref\{[^}]+\}|\\textbf\{[^}]+\}|\\emph\{[^}]+\}|\\mathrm\{[^}]+\})"
    )
    half_pts = int(round(size_pt * 2))
    pos = 0
    for m in pattern.finditer(t):
        if m.start() > pos:
            plain = t[pos:m.start()]
            if uppercase_plain:
                plain = plain.upper()
            if plain:
                r = paragraph.add_run(plain)
                style_run(r, size_pt=size_pt, bold=bold, italic=italic)
        tok = m.group(0)
        if tok.startswith("$") and tok.endswith("$"):
            expr = tok[1:-1]
            omath = set_omath_font_size(inl_map[expr], half_pts=half_pts)
            paragraph._p.append(omath)
        elif tok.startswith(r"\cite{"):
            keys = [k.strip() for k in tok[6:-1].split(",")]
            nums = [key_to_num[k] for k in keys if k in key_to_num]
            for txt_part, target_num in compress_citation_runs(nums):
                if target_num is not None:
                    add_internal_hyperlink(paragraph, f"bm_ref_{target_num}", txt_part, size_pt=size_pt)
                else:
                    r = paragraph.add_run(txt_part)
                    style_run(r, size_pt=size_pt, bold=bold, italic=italic)
        elif tok.startswith(r"\eqref{"):
            lbl = tok[7:-1].strip()
            bm_name, disp = ref_map[lbl]
            r_open = paragraph.add_run("(")
            style_run(r_open, size_pt=size_pt, bold=bold, italic=italic)
            add_ref_field(paragraph, bm_name, disp, size_pt=size_pt, bold=bold, italic=italic)
            r_close = paragraph.add_run(")")
            style_run(r_close, size_pt=size_pt, bold=bold, italic=italic)
        elif tok.startswith(r"\ref{"):
            lbl = tok[5:-1].strip()
            bm_name, disp = ref_map[lbl]
            add_ref_field(paragraph, bm_name, disp, size_pt=size_pt, bold=bold, italic=italic)
        elif tok.startswith(r"\textbf{"):
            inner = tok[8:-1]
            emit_rich_tex(paragraph, inner, inl_map, key_to_num, ref_map, size_pt=size_pt, bold=True, italic=italic)
        elif tok.startswith(r"\emph{"):
            inner = tok[6:-1]
            emit_rich_tex(paragraph, inner, inl_map, key_to_num, ref_map, size_pt=size_pt, bold=bold, italic=True)
        elif tok.startswith(r"\mathrm{"):
            inner = tok[8:-1]
            r = paragraph.add_run(inner)
            style_run(r, size_pt=size_pt, bold=bold, italic=italic)
        pos = m.end()

    if pos < len(t):
        tail = t[pos:]
        if uppercase_plain:
            tail = tail.upper()
        if tail:
            r = paragraph.add_run(tail)
            style_run(r, size_pt=size_pt, bold=bold, italic=italic)


def add_page_number_field(paragraph, size_pt: float = 8.5):
    r_begin = paragraph.add_run()
    style_run(r_begin, size_pt=size_pt)
    fc_begin = OxmlElement("w:fldChar")
    fc_begin.set(qn("w:fldCharType"), "begin")
    r_begin._r.append(fc_begin)

    r_instr = paragraph.add_run()
    style_run(r_instr, size_pt=size_pt)
    it = OxmlElement("w:instrText")
    it.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    it.text = " PAGE "
    r_instr._r.append(it)

    r_sep = paragraph.add_run()
    style_run(r_sep, size_pt=size_pt)
    fc_sep = OxmlElement("w:fldChar")
    fc_sep.set(qn("w:fldCharType"), "separate")
    r_sep._r.append(fc_sep)

    r_disp = paragraph.add_run("1")
    style_run(r_disp, size_pt=size_pt)

    r_end = paragraph.add_run()
    style_run(r_end, size_pt=size_pt)
    fc_end = OxmlElement("w:fldChar")
    fc_end.set(qn("w:fldCharType"), "end")
    r_end._r.append(fc_end)


def add_author_footer(section):
    """Put IEEE author affiliation, supervisor note, and Page 1 top-right page number."""
    section.different_first_page_header_footer = True
    section.header_distance = Inches(0.38)
    section.footer_distance = Inches(0.45)

    for hdr in (section.first_page_header, section.header):
        hp = hdr.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hp.paragraph_format.space_before = Pt(0)
        hp.paragraph_format.space_after = Pt(0)
        add_page_number_field(hp, size_pt=8.5)

    footer = section.first_page_footer
    p1 = footer.paragraphs[0]
    p1.paragraph_format.space_before = Pt(4)
    p1.paragraph_format.space_after = Pt(1)
    p1.paragraph_format.first_line_indent = Inches(0.12)
    pPr = p1._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="4" w:color="000000"/>'
        f"</w:pBdr>"
    )
    pPr.append(pBdr)
    r1 = p1.add_run(
        "A. Rahman, M. S. R. Tanim, M. Ahasan, and M. A. H. Robi are with the Department of Computer Science and Engineering, "
        "Assam down town University, Guwahati 781026, Assam, India (e-mail: "
        "atikurrahmanxm@gmail.com, msrtanim@gmail.com, mahidulahasan135@gmail.com, mdamithasanrobi10@gmail.com)."
    )
    style_run(r1, size_pt=8.0)

    p2 = footer.add_paragraph()
    p2.paragraph_format.space_before = Pt(0)
    p2.paragraph_format.space_after = Pt(0)
    p2.paragraph_format.first_line_indent = Inches(0.12)
    r2 = p2.add_run("Supervisor: Dr. Rima Deka, Faculty of Computer Science & Engineering, Assam down town University.")
    style_run(r2, size_pt=8.0)


def set_cols(section, num_cols: int):
    sectPr = section._sectPr
    cols = sectPr.xpath("./w:cols")
    cols_el = cols[0] if cols else OxmlElement("w:cols")
    if not cols:
        sectPr.append(cols_el)
    cols_el.set(qn("w:num"), str(num_cols))
    cols_el.set(qn("w:space"), "240")  # ~0.167 inch matching IEEEtran


def setup_page(section, num_cols: int = 1, suppress_footer: bool = True, margin_v: float = 0.68, margin_h: float = 0.625):
    section.page_width = Inches(8.5)
    section.page_height = Inches(11.0)
    section.top_margin = Inches(margin_v)
    section.bottom_margin = Inches(margin_v)
    section.left_margin = Inches(margin_h)
    section.right_margin = Inches(margin_h)
    section.header_distance = Inches(0.38)
    section.footer_distance = Inches(0.45)
    set_cols(section, num_cols)
    if suppress_footer:
        section.different_first_page_header_footer = False
        section.header.is_linked_to_previous = True
        section.footer.is_linked_to_previous = False
        section.first_page_footer.is_linked_to_previous = False


def set_cell_borders(cell, top=None, bottom=None):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="{top or "none"}" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:bottom w:val="{bottom or "none"}" w:sz="6" w:space="0" w:color="000000"/>'
        f'<w:left w:val="none"/><w:right w:val="none"/>'
        f"</w:tcBorders>"
    )
    tcPr.append(tcBorders)


def set_row_cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:cantSplit"))


def parse_bbl(bbl_path: Path):
    txt = bbl_path.read_text(encoding="utf-8")
    parts = re.split(r"\\bibitem\{([^}]+)\}", txt)
    key_to_num = {}
    entries = []
    idx = 1
    for i in range(1, len(parts), 2):
        key = parts[i].strip()
        raw = parts[i + 1].split(r"\end{thebibliography}")[0]
        clean = raw.replace("\n", " ")
        clean = re.sub(r"\\BIBentryALTinterwordspacing|\\BIBentrySTDinterwordspacing", "", clean)
        clean = re.sub(r"\\hskip[^\\]*\\relax\s*", " ", clean)
        clean = clean.replace("------,", "A. Mostafa and L. Lampe,")
        clean = re.sub(r"\\url\{([^}]*)\}", r"@@URLSTART@@\1@@URLEND@@", clean)
        clean = re.sub(r"\\emph\{\{([^{}]*)\}\}", r"@@ITSTART@@\1@@ITEND@@", clean)
        clean = re.sub(r"\\emph\{([^{}]*)\}", r"@@ITSTART@@\1@@ITEND@@", clean)
        clean = re.sub(r"\\textit\{\{([^{}]*)\}\}", r"@@ITSTART@@\1@@ITEND@@", clean)
        clean = re.sub(r"\\textit\{([^{}]*)\}", r"@@ITSTART@@\1@@ITEND@@", clean)
        clean = clean.replace("``", "“").replace("''", "”").replace("---", "—").replace("--", "–")
        clean = clean.replace(r"\&", "&").replace(r"\%", "%").replace("~", " ").replace(r"\,", " ")
        clean = clean.replace(r"\'e", "é").replace(r"\`e", "è").replace(r"\`a", "à").replace(r"\~a", "ã")
        clean = re.sub(r"\{([^{}]*)\}", r"\1", clean)
        clean = re.sub(r"\{([^{}]*)\}", r"\1", clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        key_to_num[key] = idx
        entries.append((idx, clean))
        idx += 1
    return key_to_num, entries


def parse_tex_rows(filename: str) -> list[list[str]]:
    txt = (BASE / filename).read_text(encoding="utf-8")
    rows = []
    for line in txt.splitlines():
        line = line.strip()
        if not line or line.startswith("\\bottomrule") or line.startswith("\\midrule") or line.startswith("\\toprule"):
            continue
        line = line.rstrip("\\").strip()
        cells = [c.strip() for c in line.split("&")]
        rows.append(cells)
    return rows


def set_fixed_table_widths(tbl, col_widths_in: list[float]):
    total_dxa = int(round(sum(col_widths_in) * 1440))
    tblPr = tbl._tbl.tblPr
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.insert(0, tblW)
    tblW.set(qn("w:w"), str(total_dxa))
    tblW.set(qn("w:type"), "dxa")

    tblLayout = tblPr.find(qn("w:tblLayout"))
    if tblLayout is None:
        tblLayout = OxmlElement("w:tblLayout")
        tblPr.append(tblLayout)
    tblLayout.set(qn("w:type"), "fixed")

    gridCols = tbl._tbl.tblGrid.findall(qn("w:gridCol"))
    for j, w_in in enumerate(col_widths_in):
        dxa = int(round(w_in * 1440))
        if j < len(gridCols):
            gridCols[j].set(qn("w:w"), str(dxa))
        for row in tbl.rows:
            tcPr = row.cells[j]._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn("w:tcW"))
            if tcW is None:
                tcW = OxmlElement("w:tcW")
                tcPr.insert(0, tcW)
            tcW.set(qn("w:w"), str(dxa))
            tcW.set(qn("w:type"), "dxa")


def add_equation_row(
    doc: Document,
    omath_para: etree._Element,
    eq_num: int | None,
    bm_name: str | None,
):
    if eq_num is None:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p._p.append(set_omath_font_size(omath_para, half_pts=17))
        return

    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    set_fixed_table_widths(tbl, [3.10, 0.38])
    set_row_cant_split(tbl.rows[0])
    c0, c1 = tbl.rows[0].cells[0], tbl.rows[0].cells[1]
    set_cell_borders(c0)
    set_cell_borders(c1)

    p0 = c0.paragraphs[0]
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(2)
    p0.paragraph_format.space_after = Pt(2)
    p0._p.append(set_omath_font_size(omath_para, half_pts=17))

    p1 = c1.paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p1.paragraph_format.space_before = Pt(2)
    p1.paragraph_format.space_after = Pt(2)
    r_open = p1.add_run("(")
    style_run(r_open, size_pt=9.5)
    add_bookmark_around_run(p1, bm_name, str(eq_num), size_pt=9.5)
    r_close = p1.add_run(")")
    style_run(r_close, size_pt=9.5)


def add_ieee_table(
    doc: Document,
    roman_num: str,
    bm_name: str,
    caption_tex: str,
    headers: list[str],
    rows: list[list[str]],
    inl_map: dict[str, etree._Element],
    key_to_num: dict[str, int],
    ref_map: dict[str, tuple[str, str]],
    col_widths: list[float] | None = None,
    font_size: float = 8.0,
):
    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_before = Pt(6)
    p_lbl.paragraph_format.space_after = Pt(1)
    p_lbl.paragraph_format.keep_with_next = True
    r_t = p_lbl.add_run("TABLE ")
    style_run(r_t, size_pt=8.5, bold=True)
    add_bookmark_around_run(p_lbl, bm_name, roman_num, size_pt=8.5, bold=True)

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    emit_rich_tex(p_cap, caption_tex, inl_map, key_to_num, ref_map, size_pt=8.0, uppercase_plain=True)

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    if len(headers) == 2:
        tblPr.append(
            parse_xml(
                f'<w:tblCellMar {nsdecls("w")}>'
                f'<w:left w:w="40" w:type="dxa"/><w:right w:w="40" w:type="dxa"/>'
                f'</w:tblCellMar>'
            )
        )
    if col_widths:
        set_fixed_table_widths(tbl, col_widths)
    tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    for j, h in enumerate(headers):
        cell = tbl.rows[0].cells[j]
        if col_widths:
            cell.width = Inches(col_widths[j])
        set_cell_borders(cell, top="single", bottom="single")
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.keep_with_next = True
        if len(headers) == 2:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif "Scheme" in headers:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 1 else WD_ALIGN_PARAGRAPH.RIGHT
        elif "Metric" in headers:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in (0, 1) else WD_ALIGN_PARAGRAPH.RIGHT
        elif "SNR" in " ".join(headers):
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in (0, 1) else WD_ALIGN_PARAGRAPH.RIGHT
        else:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.RIGHT
        emit_rich_tex(p, h, inl_map, key_to_num, ref_map, size_pt=font_size, bold=True)

    keep_whole = len(rows) <= 12
    for i, row in enumerate(rows):
        is_last = i == len(rows) - 1
        set_row_cant_split(tbl.rows[i + 1])
        for j, val in enumerate(row):
            cell = tbl.rows[i + 1].cells[j]
            if col_widths:
                cell.width = Inches(col_widths[j])
            set_cell_borders(cell, top="none", bottom="single" if is_last else "none")
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0.4 if len(headers) == 2 else 1.0)
            p.paragraph_format.space_after = Pt(0.4 if len(headers) == 2 else 1.0)
            if keep_whole and not is_last:
                p.paragraph_format.keep_with_next = True
            if len(headers) == 2:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                if j == 1 and "$" in val:
                    # Zero-width space ensures Word renders pure-OMML cells (60°, 85°, 11x11) flush-left
                    r_zw = p.add_run("\u200b")
                    style_run(r_zw, size_pt=font_size)
            elif "Scheme" in headers:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 1 else WD_ALIGN_PARAGRAPH.RIGHT
            elif "Metric" in headers or "SNR" in " ".join(headers):
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j in (0, 1) else WD_ALIGN_PARAGRAPH.RIGHT
            else:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.RIGHT
            emit_rich_tex(p, val, inl_map, key_to_num, ref_map, size_pt=font_size)


def add_ieee_figure(
    doc: Document,
    filename: str,
    fig_num: str,
    bm_name: str,
    caption_tex: str,
    width_in: float,
    inl_map: dict[str, etree._Element],
    key_to_num: dict[str, int],
    ref_map: dict[str, tuple[str, str]],
):
    fp = BASE / "figures" / filename
    if not fp.exists():
        raise FileNotFoundError(fp)
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(fp), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_after = Pt(5)
    r_f = p_cap.add_run("Fig. ")
    style_run(r_f, size_pt=8.5)
    add_bookmark_around_run(p_cap, bm_name, fig_num, size_pt=8.5)
    r_dot = p_cap.add_run(". ")
    style_run(r_dot, size_pt=8.5)
    emit_rich_tex(p_cap, caption_tex, inl_map, key_to_num, ref_map, size_pt=8.5)


def extract_balanced_arg(block: str, cmd: str) -> str | None:
    m = re.search(r"\\" + re.escape(cmd) + r"\s*\{", block)
    if not m:
        return None
    i = m.end()
    depth = 1
    while i < len(block) and depth > 0:
        if block[i] == "\\" and i + 1 < len(block):
            i += 2
            continue
        if block[i] == "{":
            depth += 1
        elif block[i] == "}":
            depth -= 1
            if depth == 0:
                return block[m.end():i].strip()
        i += 1
    return None


def main():
    parser = argparse.ArgumentParser(description="Build IEEEtran two-column editable DOCX from LaTeX + BBL.")
    parser.add_argument("--stem", default="main", help="Base filename stem inside manuscript/research_draft_v2 (default: main)")
    args = parser.parse_args()
    stem = args.stem

    key_to_num, bbl_entries = parse_bbl(BASE / f"{stem}.bbl")
    tex = (BASE / f"{stem}.tex").read_text(encoding="utf-8")

    # Expand \input{...} so all table rows are scanned for inline math too
    def expand_input(m):
        p = BASE / m.group(1)
        if not p.suffix:
            p = p.with_suffix(".tex")
        return p.read_text(encoding="utf-8")

    expanded_tex = re.sub(r"\\input\{([^}]+)\}", expand_input, tex)

    ref_map = {
        "fig:system": ("bm_fig_system", "1"),
        "fig:controller": ("bm_fig_controller", "2"),
        "fig:budget": ("bm_fig_budget", "3"),
        "fig:paired": ("bm_fig_paired", "4"),
        "fig:coverage": ("bm_fig_coverage", "5"),
        "fig:time": ("bm_fig_time", "6"),
        "fig:spatial": ("bm_fig_spatial", "7"),
        "fig:transfer": ("bm_fig_transfer", "8"),
        "fig:calibrated": ("bm_fig_calibrated", "9"),
        "tab:params": ("bm_tab_params", "I"),
        "tab:results": ("bm_tab_results", "II"),
        "tab:paired": ("bm_tab_paired", "III"),
        "tab:robustness": ("bm_tab_robustness", "IV"),
        "tab:geometryoracle": ("bm_tab_geometryoracle", "V"),
        "tab:calibrated": ("bm_tab_calibrated", "VI"),
        "alg:protocol": ("bm_alg_protocol", "1"),
        "eq:los": ("bm_eq_los", "1"),
        "eq:effective": ("bm_eq_effective", "2"),
        "eq:bob": ("bm_eq_bob", "3"),
        "eq:eve": ("bm_eq_eve", "4"),
        "eq:ber": ("bm_eq_ber", "5"),
        "eq:opt": ("bm_eq_opt", "6"),
        "eq:utility": ("bm_eq_utility", "7"),
        "eq:image": ("bm_eq_image", "8"),
        "eq:aperture": ("bm_eq_aperture", "9"),
        "eq:intercept": ("bm_eq_intercept", "10"),
        "eq:bound": ("bm_eq_bound", "11"),
        "eq:state": ("bm_eq_state", "12"),
        "eq:diagnosticdensity": ("bm_eq_diagnosticdensity", "13"),
        "eq:diagnosticber": ("bm_eq_diagnosticber", "14"),
        "sec:supp": ("bm_sec_supp", "VII"),
    }
    if stem == "evaluation":
        ref_map = {}
        rom_list = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII"]
        fc, tc, ec, sc = 0, 0, 0, 0
        for blk_m in re.finditer(
            r"(\\section\*?\{[^}]+\}|\\begin\{equation\}.*?\\end\{equation\}|"
            r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}|\\begin\{table\*?\}.*?\\end\{table\*?\})",
            tex,
            flags=re.S,
        ):
            btxt = blk_m.group(0)
            lm = re.search(r"\\label\{([^}]+)\}", btxt)
            if btxt.startswith(r"\section") and not btxt.startswith(r"\section*"):
                sc += 1
                if lm:
                    ref_map[lm.group(1)] = (f"bm_sec_{sc}", rom_list[sc - 1])
            elif btxt.startswith(r"\begin{figure"):
                fc += 1
                if lm:
                    ref_map[lm.group(1)] = (f"bm_fig_{fc}", str(fc))
            elif btxt.startswith(r"\begin{table"):
                tc += 1
                if lm:
                    ref_map[lm.group(1)] = (f"bm_tab_{tc}", rom_list[tc - 1])
            elif btxt.startswith(r"\begin{equation"):
                ec += 1
                if lm:
                    ref_map[lm.group(1)] = (f"bm_eq_{ec}", str(ec))

    # Collect every display & inline math expression across expanded TeX
    disp_exprs = []
    for m in re.finditer(r"\\begin\{equation\}(.*?)\\end\{equation\}|\\\[(.*?)\\\]", expanded_tex, re.S):
        raw_d = (m.group(1) or m.group(2)).strip()
        disp_exprs.append(normalize_word_display_expr(raw_d) if stem == "new_test" else raw_d)
    inl_exprs = [m.group(1) for m in re.finditer(r"\$([^$]+)\$", expanded_tex)]
    # Also add \textbf{...} or extra inline math in Algorithm 1 or Table I
    disp_map, inl_map = batch_convert_math(disp_exprs, inl_exprs)

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(9.5)

    # Enable automatic field updating prompt in Word if desired, while pre-populating cached values
    setup_page(doc.sections[0], num_cols=1, suppress_footer=False)

    p_t = doc.add_paragraph()
    p_t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_t.paragraph_format.space_after = Pt(6)
    title_m = extract_balanced_arg(tex, "title") if stem == "evaluation" else None
    rt = p_t.add_run(
        title_m
        or "Fixed vs. Joint Optical RIS and Friendly Jamming Control in Secure Visible Light Communication: An Empirical Training-Budget Study"
    )
    style_run(rt, size_pt=20.0 if stem in ("new_test", "evaluation") else 18.0)

    p_a = doc.add_paragraph()
    p_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_a.paragraph_format.space_after = Pt(4)
    ra = p_a.add_run("Atikur Rahman, Md Samiur Rahman Tanim, Mahidul Ahasan, and Md Amit Hasan Robi")
    style_run(ra, size_pt=10.5)
    add_author_footer(doc.sections[0])

    sec_2col = doc.add_section(WD_SECTION.CONTINUOUS)
    setup_page(sec_2col, num_cols=2)

    body_tex = tex.split(r"\begin{abstract}")[1].split(r"\bibliographystyle")[0]
    abs_txt, rest_tex = body_tex.split(r"\end{abstract}")

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.10
    rp_abs = p_abs.add_run("Abstract—")
    style_run(rp_abs, size_pt=9.0, bold=True, italic=True)
    emit_rich_tex(p_abs, abs_txt, inl_map, key_to_num, ref_map, size_pt=9.0, bold=True)

    kw_m = re.search(r"\\begin\{IEEEkeywords\}(.*?)\\end\{IEEEkeywords\}", rest_tex, re.S)
    if kw_m:
        p_kw = doc.add_paragraph()
        p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_kw.paragraph_format.space_after = Pt(6)
        p_kw.paragraph_format.line_spacing = 1.10
        rp_kw = p_kw.add_run("Index Terms—")
        style_run(rp_kw, size_pt=9.0, bold=True, italic=True)
        emit_rich_tex(p_kw, kw_m.group(1), inl_map, key_to_num, ref_map, size_pt=9.0, bold=True)
        rest_tex = rest_tex[kw_m.end():]

    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]
    sec_idx = 0
    sub_idx = 0
    eq_counter = 1

    token_re = re.compile(
        r"(\\section\*?\{[^}]+\}|\\subsection\{[^}]+\}|\\begin\{equation\}.*?\\end\{equation\}|\\\[.*?\\\]|"
        r"\\begin\{algorithm\}.*?\\end\{algorithm\}|\\begin\{figure\*?\}.*?\\end\{figure\*?\}|\\begin\{table\*?\}.*?\\end\{table\*?\})",
        flags=re.S,
    )
    tokens = token_re.split(rest_tex)

    if stem == "new_test":
        # Reorder only non-inline floats so Word flow matches new_test.pdf page positions cleanly
        float_by_label = {}
        filtered_tokens = []
        for tok in tokens:
            ts = tok.strip()
            if ts.startswith((r"\begin{figure", r"\begin{table")):
                lm = re.search(r"\\label\{([^}]+)\}", ts)
                if lm and lm.group(1) in ("fig:system", "fig:controller", "tab:params"):
                    float_by_label[lm.group(1)] = ts
                    continue
            filtered_tokens.append(tok)

        rebuilt = []
        for tok in filtered_tokens:
            ts = tok.strip()
            if ts.startswith(r"\begin{equation}") and r"\label{eq:effective}" in ts:
                for k in ("fig:system", "fig:controller", "tab:params"):
                    if k in float_by_label:
                        rebuilt.append(float_by_label.pop(k))
            rebuilt.append(tok)
        tokens = rebuilt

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
                rnum = roman[sec_idx]
                sec_idx += 1
                if rnum == "VII":
                    add_bookmark_around_run(p_h, "bm_sec_supp", rnum, size_pt=10.0, bold=False)
                    rh = p_h.add_run(f". {title_s.upper()}")
                    style_run(rh, size_pt=10.0)
                else:
                    rh = p_h.add_run(f"{rnum}. {title_s.upper()}")
                    style_run(rh, size_pt=10.0)
            else:
                rh = p_h.add_run(title_s.upper())
                style_run(rh, size_pt=10.0)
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
            style_run(rsh, size_pt=9.5, italic=True)
            continue

        if t.startswith(r"\begin{equation}"):
            raw_inner = re.sub(r"\\begin\{equation\}|\\end\{equation\}", "", t, flags=re.S).strip()
            lookup_inner = normalize_word_display_expr(raw_inner) if stem == "new_test" else raw_inner
            lbl_m = re.search(r"\\label\{([^}]+)\}", raw_inner)
            bm_name = ref_map[lbl_m.group(1)][0] if lbl_m and lbl_m.group(1) in ref_map else None
            add_equation_row(doc, disp_map[lookup_inner], eq_counter, bm_name)
            eq_counter += 1
            continue

        if t.startswith(r"\[") and t.endswith(r"\]"):
            raw_inner = t[2:-2].strip()
            add_equation_row(doc, disp_map[raw_inner], None, None)
            continue

        if t.startswith(r"\begin{algorithm}"):
            tbl = doc.add_table(rows=2, cols=1)
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            tbl.autofit = False
            c_head, c_body = tbl.rows[0].cells[0], tbl.rows[1].cells[0]
            c_head.width = Inches(3.48)
            c_body.width = Inches(3.48)
            set_cell_borders(c_head, top="single", bottom="single")
            set_cell_borders(c_body, top="none", bottom="single")
            set_row_cant_split(tbl.rows[0])
            set_row_cant_split(tbl.rows[1])

            ph = c_head.paragraphs[0]
            ph.paragraph_format.space_before = Pt(2)
            ph.paragraph_format.space_after = Pt(2)
            ph.paragraph_format.keep_with_next = True
            r_alg = ph.add_run("Algorithm ")
            style_run(r_alg, size_pt=8.5, bold=True)
            add_bookmark_around_run(ph, "bm_alg_protocol", "1", size_pt=8.5, bold=True)
            r_alg2 = ph.add_run(": Matched CNN-DND Training & Frozen Eval.")
            style_run(r_alg2, size_pt=8.5, bold=True)

            # Parse algorithm body lines directly from TeX
            body_m = re.search(r"\\midrule(.*?)\\bottomrule", t, flags=re.S)
            alg_lines = [ln.strip().rstrip("\\").strip() for ln in body_m.group(1).splitlines() if ln.strip()]
            for idx_ln, ln in enumerate(alg_lines):
                ln_clean = ln.replace(r"\quad ", "  ").replace(r"\quad", "  ")
                p_ln = c_body.paragraphs[0] if idx_ln == 0 else c_body.add_paragraph()
                p_ln.paragraph_format.space_before = Pt(0.5)
                p_ln.paragraph_format.space_after = Pt(1.0)
                p_ln.paragraph_format.line_spacing = 1.08
                emit_rich_tex(p_ln, ln_clean, inl_map, key_to_num, ref_map, size_pt=8.0)
            continue

        if t.startswith(r"\begin{figure*}"):
            img_m = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([^}]+)\}", t)
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            cap_tex = extract_balanced_arg(t, "caption") or ""
            if img_m and lbl_m:
                png_name = img_m.group(1).replace(".pdf", ".png")
                bm_name, fnum = ref_map[lbl_m.group(1)]
                s1 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s1, num_cols=1)
                wide_w = 6.1
                if stem == "new_test":
                    if fnum == "2":
                        wide_w = 5.45
                    elif fnum in ("3", "4", "5"):
                        wide_w = 5.45
                    elif fnum in ("7", "8", "9"):
                        wide_w = 4.55
                add_ieee_figure(doc, png_name, fnum, bm_name, cap_tex, width_in=wide_w, inl_map=inl_map, key_to_num=key_to_num, ref_map=ref_map)
                s2 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s2, num_cols=2)
            continue

        if t.startswith(r"\begin{figure}"):
            img_m = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([^}]+)\}", t)
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            cap_tex = extract_balanced_arg(t, "caption") or ""
            if img_m and lbl_m:
                png_name = img_m.group(1).replace(".pdf", ".png")
                bm_name, fnum = ref_map[lbl_m.group(1)]
                col_w = 2.75 if (stem == "new_test" and fnum == "6") else 3.35
                add_ieee_figure(doc, png_name, fnum, bm_name, cap_tex, width_in=col_w, inl_map=inl_map, key_to_num=key_to_num, ref_map=ref_map)
            continue

        if t.startswith(r"\begin{table}") and not t.startswith(r"\begin{table*}"):
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            cap_tex = extract_balanced_arg(t, "caption") or ""
            bm_name, tnum = ref_map[lbl_m.group(1)]
            hdr_m = re.search(r"\\toprule\s*(.*?)\\\\", t, flags=re.S)
            headers = [h.strip() for h in re.split(r"(?<!\\)&", hdr_m.group(1))]
            inp_m = re.search(r"\\input\{([^}]+)\}", t)
            if inp_m:
                rows = parse_tex_rows(inp_m.group(1))
            else:
                body_m = re.search(r"\\midrule(.*?)\\bottomrule", t, flags=re.S)
                rows = []
                for ln in body_m.group(1).splitlines():
                    ln = ln.strip()
                    if "&" in ln and not ln.startswith(r"\addlinespace"):
                        ln = ln.rstrip("\\").strip()
                        rows.append([c.strip() for c in re.split(r"(?<!\\)&", ln)])
            if len(headers) == 2:
                widths = [1.56, 1.92]
            elif len(headers) == 5:
                widths = [0.76, 0.72, 0.56, 0.84, 0.56] if "SNR" in " ".join(headers) else [1.18, 0.58, 0.58, 0.58, 0.50]
            elif len(headers) == 3:
                widths = [0.92, 1.30, 1.26]
            else:
                widths = None
            if False and stem == "new_test" and tnum == "VI":
                s1 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s1, num_cols=1)
                add_ieee_table(doc, tnum, bm_name, cap_tex, headers, rows, inl_map, key_to_num, ref_map, col_widths=[1.05, 0.80, 0.75, 0.95, 0.75], font_size=8.0)
                s2 = doc.add_section(WD_SECTION.CONTINUOUS)
                setup_page(s2, num_cols=2)
            else:
                t_fs = 7.4 if len(headers) == 2 else (7.5 if len(headers) >= 5 else 8.0)
                add_ieee_table(doc, tnum, bm_name, cap_tex, headers, rows, inl_map, key_to_num, ref_map, col_widths=widths, font_size=t_fs)
            continue

        if t.startswith(r"\begin{table*}"):
            lbl_m = re.search(r"\\label\{([^}]+)\}", t)
            cap_tex = extract_balanced_arg(t, "caption") or ""
            bm_name, tnum = ref_map[lbl_m.group(1)]
            hdr_m = re.search(r"\\toprule\s*(.*?)\\\\", t, flags=re.S)
            headers = [h.strip() for h in re.split(r"(?<!\\)&", hdr_m.group(1))]
            inp_m = re.search(r"\\input\{([^}]+)\}", t)
            if inp_m:
                rows = parse_tex_rows(inp_m.group(1))
            else:
                body_m = re.search(r"\\midrule(.*?)\\bottomrule", t, flags=re.S)
                rows = []
                for ln in body_m.group(1).splitlines():
                    ln = ln.strip()
                    if "&" in ln and not ln.startswith(r"\addlinespace"):
                        ln = ln.rstrip("\\").strip()
                        rows.append([c.strip() for c in re.split(r"(?<!\\)&", ln)])
            s1 = doc.add_section(WD_SECTION.CONTINUOUS)
            setup_page(s1, num_cols=1)
            wide_widths = None
            if len(headers) == 6 and "Contrast" in headers:
                wide_widths = [1.95, 0.60, 1.15, 1.10, 1.15, 1.30]
            elif len(headers) == 5 and "Contrast" in headers:
                wide_widths = [1.95, 0.65, 1.25, 2.35, 1.05]
            elif len(headers) == 6 and "Slots" in headers:
                wide_widths = [0.65, 1.20, 1.50, 1.90, 1.05, 0.95]
            elif len(headers) == 4 and "Study" in " ".join(headers):
                wide_widths = [1.45, 1.65, 2.05, 2.10]
            elif len(headers) == 9:
                wide_widths = [0.70, 0.95, 0.78, 0.78, 0.78, 0.78, 0.85, 0.55, 1.08]
            elif len(headers) == 4:
                wide_widths = [1.40, 1.95, 1.95, 1.95]
            elif len(headers) == 3:
                wide_widths = [1.65, 2.95, 2.65]
            add_ieee_table(doc, tnum, bm_name, cap_tex, headers, rows, inl_map, key_to_num, ref_map, col_widths=wide_widths, font_size=8.0 if len(headers) >= 7 else 8.5)
            s2 = doc.add_section(WD_SECTION.CONTINUOUS)
            setup_page(s2, num_cols=2)
            continue

        # Ordinary prose paragraphs
        t_clean = re.sub(r"\\label\{[^}]*\}|\\clearpage|\\FloatBarrier", "", t)
        for para in re.split(r"\n\s*\n", t_clean):
            para = para.strip()
            if not para:
                continue
            dc_m = re.match(r"\\IEEEPARstart\{([^}]+)\}\{([^}]+)\}(.*)", para, flags=re.S)
            if dc_m:
                init_ch, rest_w, rest_p = dc_m.group(1), dc_m.group(2), dc_m.group(3)
                p_dc = doc.add_paragraph()
                p_dc.paragraph_format.space_before = Pt(0)
                p_dc.paragraph_format.space_after = Pt(0)
                pPr = p_dc._p.get_or_add_pPr()
                pPr.append(
                    parse_xml(
                        f'<w:framePr {nsdecls("w")} w:dropCap="drop" w:lines="2" w:wrap="around" '
                        f'w:vAnchor="text" w:hAnchor="text" w:hSpace="50"/>'
                    )
                )
                rdc = p_dc.add_run(init_ch)
                style_run(rdc, size_pt=24.0, bold=False)

                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(3.5)
                p.paragraph_format.line_spacing = 1.08
                p.paragraph_format.first_line_indent = Inches(0.0)
                emit_rich_tex(p, rest_w + rest_p, inl_map, key_to_num, ref_map, size_pt=9.5)
                continue

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(3.5 if stem == "new_test" else 4.0)
            p.paragraph_format.line_spacing = 1.07 if stem == "new_test" else 1.10
            p.paragraph_format.first_line_indent = Inches(0.16)
            emit_rich_tex(p, para, inl_map, key_to_num, ref_map, size_pt=9.5)

    # References section
    p_ref_h = doc.add_paragraph()
    p_ref_h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_ref_h.paragraph_format.space_before = Pt(8)
    p_ref_h.paragraph_format.space_after = Pt(4)
    p_ref_h.paragraph_format.keep_with_next = True
    rh = p_ref_h.add_run("REFERENCES")
    style_run(rh, size_pt=10.0)

    for idx, entry in bbl_entries:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.22)
        p.paragraph_format.first_line_indent = Inches(-0.22)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.1 if stem == "new_test" else 1.8)
        p.paragraph_format.line_spacing = 1.02 if stem == "new_test" else 1.05

        r_lb = p.add_run("[")
        style_run(r_lb, size_pt=8.0)
        add_bookmark_around_run(p, f"bm_ref_{idx}", str(idx), size_pt=8.0)
        r_rb = p.add_run("] ")
        style_run(r_rb, size_pt=8.0)

        # Link any @@URLSTART@@...@@URLEND@@ and italicize @@ITSTART@@...@@ITEND@@ inside entry
        rich_parts = re.split(r"(@@URLSTART@@.*?@@URLEND@@|@@ITSTART@@.*?@@ITEND@@)", entry)
        for part in rich_parts:
            if part.startswith("@@URLSTART@@") and part.endswith("@@URLEND@@"):
                url = part[12:-10]
                add_external_hyperlink(p, url, url, size_pt=8.0)
            elif part.startswith("@@ITSTART@@") and part.endswith("@@ITEND@@"):
                it_txt = part[11:-9]
                r = p.add_run(it_txt)
                style_run(r, size_pt=8.0, italic=True)
            elif part:
                r = p.add_run(part)
                style_run(r, size_pt=8.0)

    out_docx = BASE / f"{stem}.docx"
    doc.save(str(out_docx))

    # Quick self-check on saved XML
    with zipfile.ZipFile(out_docx) as zf:
        doc_xml = ET.fromstring(zf.read("word/document.xml"))
        ns = {"m": M_NS, "w": W_NS, "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture"}
        omath_paras = len(doc_xml.findall(".//m:oMathPara", ns))
        omaths = len(doc_xml.findall(".//m:oMath", ns))
        pics = len(doc_xml.findall(".//pic:pic", ns))
        bms = len(doc_xml.findall(".//w:bookmarkStart", ns))
        instrs = len(doc_xml.findall(".//w:instrText", ns))
        links = len(doc_xml.findall(".//w:hyperlink", ns))
        print(
            f"Built native editable DOCX: {out_docx} ({out_docx.stat().st_size} bytes)\n"
            f"  oMathPara={omath_paras}, total_oMath={omaths}, embedded_figures={pics}, "
            f"tables={len(doc.tables)}, bookmarks={bms}, REF_fields={instrs}, hyperlinks={links}"
        )


if __name__ == "__main__":
    main()
