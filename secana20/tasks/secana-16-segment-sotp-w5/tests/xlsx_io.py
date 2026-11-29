"""Zero-dependency pure-Python OOXML (.xlsx) reader and writer.

Supports writing multi-sheet styled workbooks compatible with Excel, openpyxl,
pandas, and LibreOffice Calc, and reading arbitrary .xlsx workbooks including
sharedStrings, inlineStr, numeric/boolean cells, and formula cached values.
"""
from __future__ import annotations

from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any
from xml.sax.saxutils import escape as xml_escape
import xml.etree.ElementTree as ET
import zipfile

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def _col_letter(idx_1based: int) -> str:
    chars = []
    n = idx_1based
    while n > 0:
        n, rem = divmod(n - 1, 26)
        chars.append(chr(ord("A") + rem))
    return "".join(reversed(chars))


def _col_index(ref: str) -> int:
    m = re.match(r"([A-Za-z]+)", ref)
    if not m:
        return 0
    val = 0
    for ch in m.group(1).upper():
        val = val * 26 + (ord(ch) - ord("A") + 1)
    return val - 1


def _row_index(ref: str) -> int:
    m = re.search(r"(\d+)$", ref)
    return int(m.group(1)) - 1 if m else 0


def _sheet_xml(rows: list[list[Any]]) -> str:
    col_widths: dict[int, int] = {}
    for row in rows:
        for ci, val in enumerate(row, start=1):
            text = "" if val is None else str(val)
            col_widths[ci] = min(64, max(col_widths.get(ci, 10), len(text) + 3))

    cols_xml = ""
    if col_widths:
        parts = [
            f'<col min="{ci}" max="{ci}" width="{w}" customWidth="1"/>'
            for ci, w in sorted(col_widths.items())
        ]
        cols_xml = "<cols>" + "".join(parts) + "</cols>"

    row_parts = []
    for ri, row in enumerate(rows, start=1):
        cell_parts = []
        style = ' s="1"' if ri == 1 else ""
        for ci, val in enumerate(row, start=1):
            if val is None or val == "":
                continue
            ref = f"{_col_letter(ci)}{ri}"
            if isinstance(val, bool):
                cell_parts.append(f'<c r="{ref}" t="b"{style}><v>{1 if val else 0}</v></c>')
            elif isinstance(val, (int, float)):
                cell_parts.append(f'<c r="{ref}"{style}><v>{val!r}</v></c>')
            else:
                text = xml_escape(str(val))
                cell_parts.append(
                    f'<c r="{ref}" t="inlineStr"{style}><is><t xml:space="preserve">{text}</t></is></c>'
                )
        row_parts.append(f'<row r="{ri}">' + "".join(cell_parts) + "</row>")

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{MAIN_NS}">'
        f"{cols_xml}"
        "<sheetData>" + "".join(row_parts) + "</sheetData>"
        "</worksheet>"
    )


def write_xlsx(path: Path, sheets: list[tuple[str, list[list[Any]]]]) -> None:
    """Write a standards-compliant multi-sheet .xlsx workbook."""
    path.parent.mkdir(parents=True, exist_ok=True)
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<styleSheet xmlns="{MAIN_NS}">'
        '<fonts count="2">'
        '<font><sz val="11"/><name val="Calibri"/></font>'
        '<font><b/><sz val="11"/><name val="Calibri"/></font>'
        "</fonts>"
        '<fills count="2">'
        '<fill><patternFill patternType="none"/></fill>'
        '<fill><patternFill patternType="gray125"/></fill>'
        "</fills>"
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="2">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        "</cellXfs>"
        "</styleSheet>"
    )

    sheet_entries = []
    wb_rels = [
        '<Relationship Id="rIdStyle" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" '
        'Target="styles.xml"/>'
    ]
    content_overrides = [
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]

    for idx, (name, _) in enumerate(sheets, start=1):
        safe_name = xml_escape(name[:31])
        sheet_entries.append(f'<sheet name="{safe_name}" sheetId="{idx}" r:id="rId{idx}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{idx}" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
            f'Target="worksheets/sheet{idx}.xml"/>'
        )
        content_overrides.append(
            f'<Override PartName="/xl/worksheets/sheet{idx}.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{MAIN_NS}" xmlns:r="{REL_NS}">'
        "<sheets>" + "".join(sheet_entries) + "</sheets>"
        "</workbook>"
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">' + "".join(wb_rels) + "</Relationships>"
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{PKG_REL_NS}">'
        '<Relationship Id="rId1" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/>'
        "</Relationships>"
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        + "".join(content_overrides)
        + "</Types>"
    )

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/styles.xml", styles_xml)
        for idx, (_, rows) in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{idx}.xml", _sheet_xml(rows))


def _parse_xlsx_raw(path: Path) -> tuple[dict[str, list[list[Any]]], bool]:
    """Return ({sheet_name: rows}, has_uncached_formula)."""
    ns = {"m": MAIN_NS, "r": REL_NS}
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            sst_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in sst_root.findall("m:si", ns):
                parts = [t.text or "" for t in si.iter(f"{{{MAIN_NS}}}t")]
                shared_strings.append("".join(parts))

        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rel_map: dict[str, str] = {}
        if "xl/_rels/workbook.xml.rels" in names:
            rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
            for rel in rels_root:
                rid = rel.attrib.get("Id")
                target = rel.attrib.get("Target", "")
                if rid:
                    target = target.lstrip("/")
                    if not target.startswith("xl/"):
                        target = "xl/" + target
                    rel_map[rid] = target

        out: dict[str, list[list[Any]]] = {}
        has_uncached_formula = False
        sheets_el = wb_root.find("m:sheets", ns)
        if sheets_el is None:
            return out, False

        for sheet_el in sheets_el.findall("m:sheet", ns):
            sname = sheet_el.attrib.get("name", "Sheet")
            rid = sheet_el.attrib.get(f"{{{REL_NS}}}id")
            target = rel_map.get(rid or "", "")
            if target not in names:
                continue
            ws_root = ET.fromstring(zf.read(target))
            grid: dict[int, dict[int, Any]] = {}
            max_row = -1
            max_col = -1
            for row_el in ws_root.findall(".//m:sheetData/m:row", ns):
                r_attr = row_el.attrib.get("r")
                fallback_r = int(r_attr) - 1 if r_attr and r_attr.isdigit() else max_row + 1
                next_c = 0
                for c_el in row_el.findall("m:c", ns):
                    ref = c_el.attrib.get("r", "")
                    ri = _row_index(ref) if ref else fallback_r
                    ci = _col_index(ref) if ref else next_c
                    next_c = ci + 1
                    ctype = c_el.attrib.get("t", "")
                    f_el = c_el.find("m:f", ns)
                    v_el = c_el.find("m:v", ns)
                    val: Any = None
                    if f_el is not None and (v_el is None or v_el.text in (None, "")):
                        has_uncached_formula = True
                    if ctype == "inlineStr":
                        val = "".join(t.text or "" for t in c_el.iter(f"{{{MAIN_NS}}}t"))
                    elif ctype == "s":
                        if v_el is not None and v_el.text is not None:
                            idx = int(v_el.text)
                            val = shared_strings[idx] if 0 <= idx < len(shared_strings) else ""
                    elif ctype == "b":
                        if v_el is not None and v_el.text is not None:
                            val = v_el.text.strip() in ("1", "true", "TRUE")
                    elif ctype == "str":
                        val = v_el.text if v_el is not None else ""
                    elif ctype == "e":
                        val = v_el.text if v_el is not None else "#ERR!"
                    else:
                        if v_el is not None and v_el.text is not None:
                            raw = v_el.text.strip()
                            try:
                                num = float(raw)
                                val = int(num) if num.is_integer() and "." not in raw and "e" not in raw.lower() else num
                            except ValueError:
                                val = raw
                    if val is not None:
                        grid.setdefault(ri, {})[ci] = val
                        max_row = max(max_row, ri)
                        max_col = max(max_col, ci)
            rows: list[list[Any]] = []
            for ri in range(max_row + 1):
                rdict = grid.get(ri, {})
                rows.append([rdict.get(ci) for ci in range(max_col + 1)])
            out[sname] = rows
        return out, has_uncached_formula


def read_xlsx(path: Path, recalc_if_needed: bool = True) -> dict[str, list[list[Any]]]:
    """Read an .xlsx workbook into {sheet_name: list[list[Any]]}.

    If any formula cell has no cached value and LibreOffice (`soffice`/`libreoffice`)
    is available, recalculates formulas into a temporary copy automatically.
    """
    sheets, uncached = _parse_xlsx_raw(path)
    if uncached and recalc_if_needed:
        office = shutil.which("soffice") or shutil.which("libreoffice")
        if office:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_dir = Path(tmp)
                src = tmp_dir / "input.xlsx"
                shutil.copyfile(path, src)
                res = subprocess.run(
                    [office, "--headless", "--convert-to", "xlsx", "--outdir", str(tmp_dir / "out"), str(src)],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                recalc_path = tmp_dir / "out" / "input.xlsx"
                if res.returncode == 0 and recalc_path.exists():
                    sheets, _ = _parse_xlsx_raw(recalc_path)
    return sheets
