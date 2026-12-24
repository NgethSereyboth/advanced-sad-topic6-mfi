"""Build Master_System_Specification_Topic6_MFI.docx from Phase 1-3 Markdown docs,
rtm/living_rtm.csv, and diagrams/rendered/*.png.

Implements fixed-width table layouts (w:tblLayout w:type="fixed" + explicit cell
widths) and w:cantSplit on every table row to prevent awkward wrapping or torn rows.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
RTM_PATH = ROOT / "rtm" / "living_rtm.csv"
DIAGRAMS_DIR = ROOT / "diagrams" / "rendered"
OUTPUT_PATH = ROOT / "Master_System_Specification_Topic6_MFI.docx"

# Editorial Inclusive-Finance / Executive Navy palette
NAVY = RGBColor(0x1B, 0x36, 0x5D)
TEAL = RGBColor(0x0F, 0x3D, 0x3E)
INK = RGBColor(0x17, 0x21, 0x21)
MUTED = RGBColor(0x52, 0x60, 0x6D)
ACCENT_HEX = "1B365D"
ALT_ROW_HEX = "F7F5F0"
BORDER_HEX = "CBD5E1"
PLACEHOLDER_BG_HEX = "F1F5F9"

CONTENT_WIDTH_IN = 6.5

FIGURES: list[tuple[str, str, str]] = [
    ("Figure 1", "fig1_sdlc_roadmap.png", "8-Week Hybrid RUP + Agile Phase-Gate & Living RTM Roadmap"),
    ("Figure 2a", "fig2a_as_is_bpmn.png", "As-Is Paper-First MFI Origination & Weekly Reconciliation Bottlenecks"),
    ("Figure 2b", "fig2b_to_be_bpmn.png", "To-Be Offline-First MFI BPMN with Automated Strategy Scoring & Recon"),
    ("Figure 3", "fig3_uml_class.png", "Domain UML Class Diagram & ScoringStrategy Hierarchy"),
    ("Figure 4", "fig4_seq_and_activity.png", "Behavioral UML: Offline Event Sync (SD-01) & Repayment Recon (AD-01)"),
    ("Figure 5", "fig5_loan_statemachine.png", "LoanLifecycle State-Machine (SM-01) with Maker-Checker SoD Guards"),
    ("Figure 6", "fig6_erd_3nf.png", "12-Table 3NF/BCNF Entity-Relationship Diagram"),
    ("Figure 7", "fig7_cloud_architecture.png", "Multi-AZ Cloud Deployment Topology & WORM Audit Storage"),
]

TEST_CASES: list[tuple[str, str, str, str, str]] = [
    ("TC-01", "FR-01, NFR-02", "Idempotent Offline Sync (10x Replay)", "Replay identical sync batch 10x with same Idempotency-Key", "0 duplicate borrowers/loans; HTTP 200 idempotent_replay"),
    ("TC-02", "FR-01, FR-02, NFR-03", "WebP Compression & SHA-256 Media Hash", "Upload collateral photo via Field Edge UI", "Compressed WebP <= 500 KB; valid 64-char SHA-256 hash stored"),
    ("TC-03", "FR-02", "Solidarity Group Quorum Gate", "Submit loan with active group members < min_quorum", "Rejected with HTTP 422 Unprocessable Entity"),
    ("TC-04", "FR-03, FR-08", "Strategy Hot-Swap & Version Pinning", "Switch StandardDTI -> GroupGuaranteeDTI via PUT /strategies/active", "New score uses updated strategy_version_id without redeploy"),
    ("TC-05", "FR-04, NFR-05", "Maker-Checker SoD Enforcement", "Attempt POST /underwriting/approve with checker_id == maker_id", "Rejected with HTTP 403 Forbidden; distinct Checker succeeds"),
    ("TC-06", "FR-05", "Dynamic Amortization Generation", "Disburse approved loan with flat, declining, and seasonal types", "Installment rows sum to principal; seasonal grace reflected"),
    ("TC-07", "FR-06", "Offline Repayment & Auto-Reconciliation", "Capture offline repayment, sync, and run Auto-Recon batch", "Installment marked PAID; batch status Matched or Discrepancy"),
    ("TC-08", "FR-07, NFR-04, NFR-06", "SHA-256 Audit Chain & Tamper Detection", "Verify clean chain, simulate row tamper, re-run verify", "Clean chain valid=true; tampered row flagged with exact audit_id"),
    ("TC-09", "NFR-01", "14-Day Offline Outbox Persistence", "Queue KYC, collateral, and repayments while offline", "All commands persist in local outbox and sync cleanly on reconnect"),
    ("TC-10", "NFR-05, NFR-06", "Concurrent Sync & Health Resilience", "Run concurrent sync requests and check /dashboard/stats", "Zero 5xx errors; consistent ledger totals"),
]

GLOSSARY: list[tuple[str, str]] = [
    ("BCNF / 3NF", "Boyce-Codd / Third Normal Form; relational design ensuring every non-key attribute depends only on the primary key."),
    ("Command-Outbox", "Offline-first pattern queuing mutations locally as immutable commands with UUID Idempotency-Keys until synced."),
    ("Deferred SoD", "Maker signs offline via Ed25519 device key; a distinct Checker co-signs online (maker_id != checker_id) prior to disbursement."),
    ("DTI Ratio", "Debt-to-Income ratio comparing monthly debt obligations (plus proposed installment) against borrower monthly income."),
    ("Ed25519", "High-speed elliptic-curve digital signature scheme used to authenticate offline Field Credit Officer receipts."),
    ("Hash-Chained Audit", "Append-only ledger where each row's SHA-256 hash incorporates the previous row's hash for 100% tamper detection."),
    ("Idempotency-Key", "Client-generated UUID v4 ensuring network retries never create duplicate loans, borrowers, or repayments."),
    ("Living RTM", "Bidirectional Requirements Traceability Matrix linking SRS IDs through BPMN, UML, ERD, OpenAPI, Security, and Tests."),
    ("ScoringStrategy", "GoF Strategy interface encapsulating interchangeable DTI models (StandardDTI, GroupGuaranteeDTI, SeasonalCashFlowDTI)."),
    ("Solidarity Group", "Peer lending group providing joint-and-several guarantee subject to minimum active member quorum."),
    ("WebP", "Modern image format used on the field edge to compress collateral photos to <= 500 KB before sync."),
]


def _set_cell_shading(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 110, right: int = 110) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table, color: str = BORDER_HEX) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{ACCENT_HEX}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="E2E8F0"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _enforce_fixed_table_layout(table, col_widths_in: list[float]) -> None:
    """Apply w:tblLayout='fixed', explicit tblGrid, explicit cell widths, and w:cantSplit."""
    tbl_pr = table._tbl.tblPr
    tbl_layout = tbl_pr.find(qn("w:tblLayout"))
    if tbl_layout is None:
        tbl_layout = OxmlElement("w:tblLayout")
        tbl_pr.append(tbl_layout)
    tbl_layout.set(qn("w:type"), "fixed")

    # Set total table width
    total_dxa = int(sum(col_widths_in) * 1440)
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(total_dxa))
    tbl_w.set(qn("w:type"), "dxa")

    # Update tblGrid
    tbl_grid = table._tbl.tblGrid
    if tbl_grid is not None:
        for child in list(tbl_grid):
            tbl_grid.remove(child)
        for w_in in col_widths_in:
            grid_col = OxmlElement("w:gridCol")
            grid_col.set(qn("w:w"), str(int(w_in * 1440)))
            tbl_grid.append(grid_col)

    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for row_idx, row in enumerate(table.rows):
        tr_pr = row._tr.get_or_add_trPr()
        if tr_pr.find(qn("w:cantSplit")) is None:
            tr_pr.append(OxmlElement("w:cantSplit"))
        if row_idx == 0 and tr_pr.find(qn("w:tblHeader")) is None:
            tr_pr.append(OxmlElement("w:tblHeader"))

        for col_idx, width_in in enumerate(col_widths_in):
            if col_idx >= len(row.cells):
                continue
            cell = row.cells[col_idx]
            cell.width = Inches(width_in)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(int(width_in * 1440)))
            tc_w.set(qn("w:type"), "dxa")


def _compute_col_widths(headers: list[str], rows: list[list[str]], total_in: float = CONTENT_WIDTH_IN) -> list[float]:
    """Compute proportional fixed widths with sensible min/max bounds."""
    n = len(headers)
    if n == 0:
        return []
    weights: list[float] = []
    for col_idx in range(n):
        max_len = len(headers[col_idx])
        for r in rows[:12]:
            if col_idx < len(r):
                max_len = max(max_len, min(len(r[col_idx]), 48))
        # Clamp weight so narrow ID columns stay compact and prose columns get room
        weights.append(max(6.0, min(float(max_len), 38.0)))

    total_w = sum(weights)
    widths = [round((w / total_w) * total_in, 2) for w in weights]
    # Adjust last column to match total_in exactly
    diff = round(total_in - sum(widths), 2)
    widths[-1] = round(widths[-1] + diff, 2)
    return widths


def _add_inline_formatted_runs(paragraph, text: str, base_size_pt: float = 10.0, base_color: RGBColor = INK) -> None:
    """Render **bold**, `code`, and *italic* inline Markdown tokens."""
    clean = re.sub(r"<br\s*/?>", "\n", text).strip()
    token_re = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)")
    pos = 0
    for match in token_re.finditer(clean):
        if match.start() > pos:
            r = paragraph.add_run(clean[pos : match.start()])
            r.font.size = Pt(base_size_pt)
            r.font.color.rgb = base_color
        tok = match.group(0)
        if tok.startswith("**") and tok.endswith("**"):
            r = paragraph.add_run(tok[2:-2])
            r.bold = True
            r.font.size = Pt(base_size_pt)
            r.font.color.rgb = base_color
        elif tok.startswith("`") and tok.endswith("`"):
            r = paragraph.add_run(tok[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(max(base_size_pt - 1.0, 8.0))
            r.font.color.rgb = TEAL
        elif tok.startswith("*") and tok.endswith("*"):
            r = paragraph.add_run(tok[1:-1])
            r.italic = True
            r.font.size = Pt(base_size_pt)
            r.font.color.rgb = base_color
        pos = match.end()
    if pos < len(clean):
        r = paragraph.add_run(clean[pos:])
        r.font.size = Pt(base_size_pt)
        r.font.color.rgb = base_color


def add_styled_table(
    doc: Document,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
    font_size_pt: float = 8.5,
) -> None:
    if not headers:
        return
    widths = col_widths_in or _compute_col_widths(headers, rows)
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    _set_table_borders(table)

    # Header row
    hdr_cells = table.rows[0].cells
    for i, h_text in enumerate(headers):
        cell = hdr_cells[i]
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, ACCENT_HEX)
        _set_cell_margins(cell, top=90, bottom=90, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h_text.strip())
        run.bold = True
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    # Data rows
    for r_idx, row_data in enumerate(rows):
        row_cells = table.rows[r_idx + 1].cells
        bg = ALT_ROW_HEX if r_idx % 2 == 1 else None
        for c_idx in range(len(headers)):
            cell = row_cells[c_idx]
            cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
            if bg:
                _set_cell_shading(cell, bg)
            _set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            val = row_data[c_idx] if c_idx < len(row_data) else ""
            _add_inline_formatted_runs(p, val, base_size_pt=font_size_pt, base_color=INK)

    _enforce_fixed_table_layout(table, widths)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def add_figure_block(doc: Document, fig_label: str, filename: str, caption: str) -> None:
    """Embed diagram PNG if present, otherwise render a clean placeholder box."""
    img_path = DIAGRAMS_DIR / filename
    if img_path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.add_run().add_picture(str(img_path), width=Inches(6.2))
    else:
        tbl = doc.add_table(rows=1, cols=1)
        _set_table_borders(tbl, color="94A3B8")
        cell = tbl.rows[0].cells[0]
        _set_cell_shading(cell, PLACEHOLDER_BG_HEX)
        _set_cell_margins(cell, top=140, bottom=140, left=160, right=160)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r1 = p.add_run(f"[Diagram Asset Pending Render: diagrams/rendered/{filename}]\n")
        r1.bold = True
        r1.font.size = Pt(9.5)
        r1.font.color.rgb = NAVY
        r2 = p.add_run(f"{fig_label}: {caption}")
        r2.font.size = Pt(9.0)
        r2.font.color.rgb = MUTED
        _enforce_fixed_table_layout(tbl, [CONTENT_WIDTH_IN])

    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_before = Pt(2)
    cap.paragraph_format.space_after = Pt(8)
    r_cap = cap.add_run(f"{fig_label}: {caption}")
    r_cap.italic = True
    r_cap.font.size = Pt(9.0)
    r_cap.font.color.rgb = MUTED


def _split_md_row(line: str) -> list[str]:
    stripped = line.strip().strip("|")
    return [c.strip() for c in stripped.split("|")]


def _is_separator_row(line: str) -> bool:
    cells = _split_md_row(line)
    return all(bool(re.fullmatch(r":?-{2,}:?", c.replace(" ", ""))) for c in cells if c)


def render_markdown_file(doc: Document, md_path: Path, figure_hooks: dict[str, tuple[str, str, str]]) -> None:
    """Parse a Phase Markdown file into clean DOCX headings, paragraphs, lists, and fixed-width tables."""
    lines = md_path.read_text(encoding="utf-8").splitlines()
    i = 0
    in_code = False
    code_lang = ""
    code_lines: list[str] = []

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Fenced code / Mermaid blocks
        if stripped.startswith("```"):
            if not in_code:
                in_code = True
                code_lang = stripped[3:].strip().lower()
                code_lines = []
            else:
                in_code = False
                if code_lang == "mermaid":
                    p = doc.add_paragraph()
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(4)
                    r = p.add_run("[Visual model rendered in corresponding high-resolution Figure diagram.]")
                    r.italic = True
                    r.font.size = Pt(9.0)
                    r.font.color.rgb = MUTED
                elif code_lines:
                    p = doc.add_paragraph()
                    p.paragraph_format.left_indent = Inches(0.25)
                    r = p.add_run("\n".join(code_lines))
                    r.font.name = "Consolas"
                    r.font.size = Pt(8.5)
                    r.font.color.rgb = TEAL
            i += 1
            continue

        if in_code:
            code_lines.append(line)
            i += 1
            continue

        if not stripped or stripped == "---":
            i += 1
            continue

        # Headings
        if stripped.startswith("# "):
            # Skip top-level file H1 because Part heading is already added
            i += 1
            continue
        if stripped.startswith("## "):
            title = stripped[3:].strip()
            doc.add_heading(title, level=2)
            for key, fig_tuple in figure_hooks.items():
                if key in title:
                    add_figure_block(doc, *fig_tuple)
            i += 1
            continue
        if stripped.startswith("### "):
            title = stripped[4:].strip()
            doc.add_heading(title, level=3)
            for key, fig_tuple in figure_hooks.items():
                if key in title:
                    add_figure_block(doc, *fig_tuple)
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.2)
            p.paragraph_format.space_after = Pt(4)
            _add_inline_formatted_runs(p, stripped[2:], base_size_pt=9.5, base_color=MUTED)
            i += 1
            continue

        # Markdown Table
        if stripped.startswith("|") and i + 1 < len(lines) and _is_separator_row(lines[i + 1]):
            headers = _split_md_row(stripped)
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(_split_md_row(lines[i]))
                i += 1
            add_styled_table(doc, headers, rows)
            continue

        # Bullet list
        if re.match(r"^[-*]\s+", stripped):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_after = Pt(3)
            _add_inline_formatted_runs(p, re.sub(r"^[-*]\s+", "", stripped), base_size_pt=10.0)
            i += 1
            continue

        # Numbered list
        if re.match(r"^\d+\.\s+", stripped):
            p = doc.add_paragraph(style="List Number")
            p.paragraph_format.space_after = Pt(3)
            _add_inline_formatted_runs(p, re.sub(r"^\d+\.\s+", "", stripped), base_size_pt=10.0)
            i += 1
            continue

        # Math display block ($$ ... $$)
        if stripped.startswith("$$") and stripped.endswith("$$"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            r = p.add_run(stripped.strip("$").strip())
            r.font.name = "Consolas"
            r.font.size = Pt(9.0)
            r.font.color.rgb = TEAL
            i += 1
            continue

        # Normal paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(4)
        _add_inline_formatted_runs(p, stripped, base_size_pt=10.0)
        i += 1


def _enable_update_fields_on_open(doc: Document) -> None:
    settings = doc.settings.element
    if settings.find(qn("w:updateFields")) is None:
        el = OxmlElement("w:updateFields")
        el.set(qn("w:val"), "true")
        settings.append(el)


def _add_toc(doc: Document) -> None:
    doc.add_heading("Table of Contents", level=1)
    p = doc.add_paragraph()
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = 'TOC \\o "1-3" \\h \\z \\u'
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)
    note = doc.add_paragraph()
    r = note.add_run("(Right-click -> Update Field in Word or LibreOffice to refresh page numbers.)")
    r.italic = True
    r.font.size = Pt(8.5)
    r.font.color.rgb = MUTED
    doc.add_page_break()


def _configure_styles_and_headers(doc: Document) -> None:
    for section in doc.sections:
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True

        hdr = section.header.paragraphs[0]
        hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r_hdr = hdr.add_run("Topic Card 06: Microfinance Loan System (MFI) — Master System Specification")
        r_hdr.font.size = Pt(8.5)
        r_hdr.font.color.rgb = MUTED

        ftr = section.footer.paragraphs[0]
        ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_ftr = ftr.add_run("Advanced System Analysis & Design (SAD) | Topic Card 06 MFI | Page ")
        r_ftr.font.size = Pt(8.5)
        r_ftr.font.color.rgb = MUTED
        pg_run = ftr.add_run()
        pg_run.font.size = Pt(8.5)
        pg_run.font.color.rgb = MUTED
        fld_begin = OxmlElement("w:fldChar")
        fld_begin.set(qn("w:fldCharType"), "begin")
        instr = OxmlElement("w:instrText")
        instr.text = "PAGE"
        fld_end = OxmlElement("w:fldChar")
        fld_end.set(qn("w:fldCharType"), "end")
        pg_run._r.append(fld_begin)
        pg_run._r.append(instr)
        pg_run._r.append(fld_end)

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK

    for lvl, size, color in ((1, 16, NAVY), (2, 13, TEAL), (3, 11, NAVY)):
        st = doc.styles[f"Heading {lvl}"]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = color
        st.paragraph_format.space_before = Pt(10)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True


def _add_cover_page(doc: Document) -> None:
    p_tag = doc.add_paragraph()
    p_tag.paragraph_format.space_before = Pt(60)
    r_tag = p_tag.add_run("ADVANCED SYSTEM ANALYSIS & DESIGN (SAD) — TOPIC CARD 06")
    r_tag.bold = True
    r_tag.font.size = Pt(10.5)
    r_tag.font.color.rgb = TEAL

    p_title = doc.add_paragraph()
    p_title.paragraph_format.space_before = Pt(10)
    p_title.paragraph_format.space_after = Pt(8)
    r_title = p_title.add_run("Master System Specification:\nMicrofinance Loan System (MFI)")
    r_title.bold = True
    r_title.font.size = Pt(26)
    r_title.font.color.rgb = NAVY

    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(24)
    r_sub = p_sub.add_run(
        "Offline-First Field Origination, Strategy/Rules DTI Credit Scoring, "
        "3NF/BCNF Relational Ledger, Deferred Maker-Checker SoD & Hash-Chained Auditability"
    )
    r_sub.font.size = Pt(12)
    r_sub.font.color.rgb = MUTED

    add_styled_table(
        doc,
        ["Document Attribute", "Specification"],
        [
            ["Deliverable ID", "D14 — Final Master System Specification Document"],
            ["Methodology", "Hybrid RUP + Weekly Agile Sprints (4 Phase Gates, 8 Weeks, Living RTM)"],
            ["Team Members", "M1 (Lead Analyst), M2 (BPMN), M3 (UML), M4 (Data/API), M5 (Arch/Sec/Cloud), M6 (UX/QA/RTM)"],
            ["Version & Status", "v1.0 — Baseline Release (100% Living RTM Verified)"],
        ],
        col_widths_in=[2.0, 4.5],
        font_size_pt=9.5,
    )
    doc.add_page_break()


def _add_document_control(doc: Document) -> None:
    doc.add_heading("Document Control & Deliverable Index (D1–D16)", level=1)
    add_styled_table(
        doc,
        ["Version", "Date", "Author(s)", "Summary of Changes"],
        [
            ["0.1", "Week 2", "M1, M2", "Phase 1 Inception baseline: D1–D4 (Discovery, Stakeholders, IEEE SRS, BPMN)."],
            ["0.2", "Week 4", "M3, M4", "Phase 2 Elaboration baseline: D5–D8 (Extended Use Cases, UML, 12-Table 3NF/BCNF ERD)."],
            ["0.3", "Week 6", "M4, M5", "Phase 3 Construction baseline: D9–D13 (Architecture, GoF Patterns, OpenAPI, STRIDE, Cloud)."],
            ["1.0", "Week 8", "M6 + All", "Phase 4 Transition release: Integrated Master Spec (D14), Hybrid Demo (D15), Deck (D16)."],
        ],
        col_widths_in=[0.7, 0.9, 1.1, 3.8],
        font_size_pt=8.5,
    )

    doc.add_heading("List of Figures", level=2)
    add_styled_table(
        doc,
        ["Figure", "Asset Filename", "Caption"],
        [[lbl, fname, cap] for lbl, fname, cap in FIGURES],
        col_widths_in=[0.85, 2.05, 3.6],
        font_size_pt=8.5,
    )
    doc.add_page_break()


def _add_rtm_section(doc: Document) -> None:
    doc.add_heading("Part 4: Living Requirements Traceability Matrix (RTM)", level=1)
    if not RTM_PATH.exists():
        doc.add_paragraph("rtm/living_rtm.csv not found.")
        return

    with RTM_PATH.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        rows = [
            [
                r["req_id"],
                r["srs_summary"],
                r["bpmn_task"],
                r["uml_artifact"],
                r["db_table"],
                r["openapi_endpoint"],
                r["security_control"],
                r["test_id"],
            ]
            for r in reader
        ]

    add_styled_table(
        doc,
        ["ID", "SRS Summary", "BPMN Task", "UML Artifact", "3NF Table(s)", "OpenAPI Endpoint", "Security Control", "Test"],
        rows,
        col_widths_in=[0.5, 1.25, 0.8, 0.9, 0.85, 0.95, 0.85, 0.4],
        font_size_pt=7.0,
    )
    doc.add_page_break()


def _add_verification_and_appendix(doc: Document) -> None:
    doc.add_heading("Part 5: Verification & Test Case Matrix (TC-01–TC-10)", level=1)
    add_styled_table(
        doc,
        ["Test ID", "RTM Trace", "Scenario", "Execution Step", "Expected Pass Criteria"],
        [list(t) for t in TEST_CASES],
        col_widths_in=[0.6, 0.95, 1.35, 1.75, 1.85],
        font_size_pt=8.0,
    )

    doc.add_heading("Appendix A: Domain & Architecture Glossary", level=1)
    add_styled_table(
        doc,
        ["Term", "Definition"],
        [list(g) for g in GLOSSARY],
        col_widths_in=[1.6, 4.9],
        font_size_pt=8.5,
    )


def build_master_spec() -> Path:
    doc = Document()
    _configure_styles_and_headers(doc)
    _enable_update_fields_on_open(doc)

    _add_cover_page(doc)
    _add_document_control(doc)
    _add_toc(doc)

    # Part 1: Phase 1
    doc.add_heading("Part 1: Phase 1 — Discovery, Stakeholders, IEEE SRS & BPMN (Ch. 1–4)", level=1)
    add_figure_block(doc, *FIGURES[0])
    render_markdown_file(
        doc,
        DOCS_DIR / "01_phase1_discovery_srs_bpmn.md",
        {
            "4.1 As-Is": FIGURES[1],
            "4.2 To-Be": FIGURES[2],
        },
    )
    doc.add_page_break()

    # Part 2: Phase 2
    doc.add_heading("Part 2: Phase 2 — Extended Use Cases, UML & 3NF/BCNF ERD (Ch. 5–7)", level=1)
    render_markdown_file(
        doc,
        DOCS_DIR / "02_phase2_uml_erd.md",
        {
            "Deliverable D6": FIGURES[3],
            "7.1 Sequence": FIGURES[4],
            "7.3 State-Machine": FIGURES[5],
            "Deliverable D8": FIGURES[6],
        },
    )
    doc.add_page_break()

    # Part 3: Phase 3
    doc.add_heading("Part 3: Phase 3 — Architecture, GoF Patterns, OpenAPI, Security & Cloud (Ch. 9–13)", level=1)
    render_markdown_file(
        doc,
        DOCS_DIR / "03_phase3_arch_api_security_cloud.md",
        {
            "Deliverable D13": FIGURES[7],
        },
    )
    doc.add_page_break()

    # Part 4: Living RTM
    _add_rtm_section(doc)

    # Part 5 & Appendix A
    _add_verification_and_appendix(doc)

    doc.save(str(OUTPUT_PATH))
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_master_spec()
    print(f"Generated {out}")
