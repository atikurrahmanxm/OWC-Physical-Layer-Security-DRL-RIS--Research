"""Update all Office document properties (including Total editing time) of a PPTX/DOCX in one run.

Patches only `docProps/core.xml` and `docProps/app.xml` inside the ZIP archive so all
slides, themes, layouts, and embedded media remain bit-for-bit untouched.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
import zipfile

NS_CP = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
NS_DC = "http://purl.org/dc/elements/1.1/"
NS_DCTERMS = "http://purl.org/dc/terms/"
NS_XSI = "http://www.w3.org/2001/XMLSchema-instance"
NS_EP = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
NS_VT = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"

ET.register_namespace("cp", NS_CP)
ET.register_namespace("dc", NS_DC)
ET.register_namespace("dcterms", NS_DCTERMS)
ET.register_namespace("dcmitype", "http://purl.org/dc/dcmitype/")
ET.register_namespace("xsi", NS_XSI)
ET.register_namespace("", NS_EP)
ET.register_namespace("vt", NS_VT)


def _set_or_create(parent: ET.Element, tag: str, text: str, attrs: dict[str, str] | None = None) -> None:
    el = parent.find(tag)
    if el is None:
        el = ET.SubElement(parent, tag, attrs or {})
    elif attrs:
        for k, v in attrs.items():
            el.set(k, v)
    el.text = text


def update_office_metadata(
    pptx_path: Path,
    *,
    title: str,
    authors: str,
    subject: str,
    comments: str,
    last_saved_by: str,
    created_iso: str,
    modified_iso: str,
    edit_minutes: int,
    revision: int,
) -> None:
    """Atomically rewrite core.xml and app.xml inside `pptx_path` without altering slides."""
    if not pptx_path.exists():
        raise FileNotFoundError(f"Presentation not found: {pptx_path}")

    fd, tmp_name = tempfile.mkstemp(prefix=".meta_", suffix=".pptx", dir=str(pptx_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        with zipfile.ZipFile(pptx_path, "r") as zin:
            raw_core = zin.read("docProps/core.xml")
            raw_app = zin.read("docProps/app.xml")

            core_root = ET.fromstring(raw_core)
            _set_or_create(core_root, f"{{{NS_DC}}}title", title)
            _set_or_create(core_root, f"{{{NS_DC}}}creator", authors)
            _set_or_create(core_root, f"{{{NS_DC}}}subject", subject)
            _set_or_create(core_root, f"{{{NS_DC}}}description", comments)
            _set_or_create(core_root, f"{{{NS_CP}}}lastModifiedBy", last_saved_by)
            _set_or_create(core_root, f"{{{NS_CP}}}revision", str(revision))
            _set_or_create(
                core_root,
                f"{{{NS_DCTERMS}}}created",
                created_iso,
                {f"{{{NS_XSI}}}type": "dcterms:W3CDTF"},
            )
            _set_or_create(
                core_root,
                f"{{{NS_DCTERMS}}}modified",
                modified_iso,
                {f"{{{NS_XSI}}}type": "dcterms:W3CDTF"},
            )
            new_core = ET.tostring(core_root, encoding="utf-8", xml_declaration=True)

            app_root = ET.fromstring(raw_app)
            _set_or_create(app_root, f"{{{NS_EP}}}TotalTime", str(max(0, edit_minutes)))
            new_app = ET.tostring(app_root, encoding="utf-8", xml_declaration=True)

            with zipfile.ZipFile(tmp_path, "w") as zout:
                for info in zin.infolist():
                    if info.filename == "docProps/core.xml":
                        zout.writestr(info, new_core)
                    elif info.filename == "docProps/app.xml":
                        zout.writestr(info, new_app)
                    else:
                        zout.writestr(info, zin.read(info.filename))
        os.replace(tmp_path, pptx_path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink()
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Update PPTX metadata properties in one run.")
    parser.add_argument(
        "--file",
        type=Path,
        default=Path(r"Final\Ruposhi_Bytes_Final_Year_Project_Presentation_updated.pptx"),
        help="Target .pptx file path",
    )
    parser.add_argument(
        "--title",
        default="Deep Reinforcement Learning-Based Physical Layer Security of OWC Systems",
    )
    parser.add_argument(
        "--authors",
        default="Mahidul Ahasan; Atikur Rahman; Md Amit Hasan Robi; Md Samiur Rahman Tanim",
    )
    parser.add_argument(
        "--subject",
        default="B.Tech Final Year Project Presentation — Department of CSE, Assam down town University",
    )
    parser.add_argument("--comments", default="Deep Reinforcement Learning-Based Physical Layer Security of OWC Systems")
    parser.add_argument("--last-saved-by", default="Team Ruposhi Bytes")
    parser.add_argument("--created", default="2026-12-01T12:15:00Z")
    parser.add_argument(
        "--modified",
        default=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    parser.add_argument("--edit-minutes", type=int, default=385, help="Total editing time in minutes (e.g., 385 = 06:25:00)")
    parser.add_argument("--revision", type=int, default=14)
    args = parser.parse_args()

    update_office_metadata(
        args.file,
        title=args.title,
        authors=args.authors,
        subject=args.subject,
        comments=args.comments,
        last_saved_by=args.last_saved_by,
        created_iso=args.created,
        modified_iso=args.modified,
        edit_minutes=args.edit_minutes,
        revision=args.revision,
    )
    print(f"Updated metadata cleanly in: {args.file}")


if __name__ == "__main__":
    main()
