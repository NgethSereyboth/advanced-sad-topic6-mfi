"""Build the 15-Minute Executive Defense Presentation for Topic Card 06 (MFI).

Generates `presentation/MFI_Topic6_Executive_Defense.pptx` (20 slides:
15 main slides matching the 14:30 time budget + 5 backup Q&A slides)
with full speaker notes, handoffs, Light-Mode App Peek View, and native
Microsoft PowerPoint slide transitions & staggered entrance animations.
"""

from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"

# ---------------------------------------------------------------------------
# Paths & Theme Palette
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
OUTPUT_PATH = SCRIPT_DIR / "MFI_Topic6_Executive_Defense.pptx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)        # #1B365D Deep Navy
SLATE = RGBColor(0x2C, 0x52, 0x82)       # #2C5282 Slate
STONE = RGBColor(0xF7, 0xF5, 0xF0)       # #F7F5F0 Warm Stone
TERRACOTTA = RGBColor(0xC2, 0x6D, 0x1F)  # #C26D1F Terracotta Accent
EMERALD = RGBColor(0x04, 0x78, 0x57)     # #047857 Emerald
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)     # #B91C1C Crimson

WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1A, 0x20, 0x2C)
MUTED = RGBColor(0x4A, 0x55, 0x68)
BORDER = RGBColor(0xD6, 0xD3, 0xCD)
LIGHT_NAVY = RGBColor(0xEB, 0xF1, 0xF8)
LIGHT_EMERALD = RGBColor(0xEC, 0xFD, 0xF5)
LIGHT_CRIMSON = RGBColor(0xFE, 0xF2, 0xF2)
LIGHT_AMBER = RGBColor(0xFF, 0xF7, 0xED)

FONT_FAMILY = "Calibri"
TOTAL_SLIDES = 20


# ---------------------------------------------------------------------------
# Layout & Drawing Helpers
# ---------------------------------------------------------------------------
def set_slide_bg(slide, color=STONE):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded:
        shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shape.line.color.rgb = border_color
        shape.line.width = Pt(border_pt)
    else:
        shape.line.fill.background()
    return shape


def add_pill(slide, left, top, width, height, text, fill_color, text_color=WHITE, font_size=11):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    shape.adjustments[0] = 0.5
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill_color
    shape.line.fill.background()
    tf = shape.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(6)
    tf.margin_top = tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(font_size)
    run.font.bold = True
    run.font.color.rgb = text_color
    return shape


def add_textbox(slide, left, top, width, height, text, font_size=12, bold=False, color=INK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = FONT_FAMILY
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items, font_size=11.5, color=INK, space_after=5):
    """Add bullet items. Each item may be a str or (bold_lead, body_text) tuple."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)

    for idx, item in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15

        bullet_run = p.add_run()
        bullet_run.text = "• "
        bullet_run.font.name = FONT_FAMILY
        bullet_run.font.size = Pt(font_size)
        bullet_run.font.bold = True
        bullet_run.font.color.rgb = TERRACOTTA

        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_FAMILY
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = NAVY

            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT_FAMILY
            r2.font.size = Pt(font_size)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = item
            r.font.name = FONT_FAMILY
            r.font.size = Pt(font_size)
            r.font.color.rgb = color
    return tb


def add_card(
    slide,
    left,
    top,
    width,
    height,
    title=None,
    title_color=NAVY,
    fill_color=WHITE,
    border_color=BORDER,
    accent_color=None,
    title_size=13,
):
    add_rect(slide, left, top, width, height, fill_color, border_color=border_color, border_pt=1.0, rounded=True)
    if accent_color is not None:
        add_rect(slide, left, top, 0.08, height, accent_color, border_color=None, rounded=False)
    if title:
        tx_left = left + (0.18 if accent_color else 0.14)
        add_textbox(slide, tx_left, top + 0.08, width - 0.28, 0.32, title, font_size=title_size, bold=True, color=title_color)


def add_table(slide, left, top, width, height, headers, rows, col_widths=None, header_bg=NAVY, font_size=10):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    table_shape = slide.shapes.add_table(n_rows, n_cols, Inches(left), Inches(top), Inches(width), Inches(height))
    table = table_shape.table

    if col_widths:
        for i, w in enumerate(col_widths):
            table.columns[i].width = Inches(w)

    for c_idx, h in enumerate(headers):
        cell = table.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Pt(6)
        cell.margin_top = cell.margin_bottom = Pt(4)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        run = p.add_run()
        run.text = h
        run.font.name = FONT_FAMILY
        run.font.size = Pt(font_size)
        run.font.bold = True
        run.font.color.rgb = WHITE

    for r_idx, row in enumerate(rows):
        bg_color = WHITE if r_idx % 2 == 0 else STONE
        for c_idx, val in enumerate(row):
            cell = table.cell(r_idx + 1, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg_color
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Pt(6)
            cell.margin_top = cell.margin_bottom = Pt(3)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT_FAMILY
            run.font.size = Pt(font_size)
            run.font.bold = (c_idx == 0)
            run.font.color.rgb = NAVY if c_idx == 0 else INK
    return table_shape


def add_header(slide, title, subtitle, speaker_badge, time_pill, is_backup=False):
    set_slide_bg(slide, STONE)
    # Top navy bar
    add_rect(slide, 0, 0, 13.333, 0.88, NAVY)
    # Terracotta accent stripe
    add_rect(slide, 0, 0.88, 13.333, 0.04, TERRACOTTA)

    add_textbox(slide, 0.45, 0.10, 9.8, 0.42, title, font_size=21, bold=True, color=WHITE)
    add_textbox(slide, 0.45, 0.50, 9.8, 0.30, subtitle, font_size=11.5, bold=False, color=RGBColor(0xCB, 0xD5, 0xE1))

    badge_color = SLATE if is_backup else TERRACOTTA
    pill_color = SLATE if is_backup else EMERALD
    add_pill(slide, 10.65, 0.22, 1.15, 0.40, speaker_badge, badge_color, WHITE, font_size=11.5)
    add_pill(slide, 11.90, 0.22, 1.00, 0.40, time_pill, pill_color, WHITE, font_size=11.5)


def add_footer(slide, slide_num, section_label=""):
    add_rect(slide, 0.45, 7.08, 12.433, 0.015, BORDER)
    add_textbox(
        slide,
        0.45,
        7.12,
        5.5,
        0.28,
        "Topic Card 06: Offline-First Microfinance Loan System (MFI)",
        font_size=9.5,
        color=MUTED,
    )
    if section_label:
        add_textbox(slide, 5.5, 7.12, 4.5, 0.28, section_label, font_size=9.5, color=SLATE, align=PP_ALIGN.CENTER)
    add_textbox(
        slide,
        11.2,
        7.12,
        1.68,
        0.28,
        f"Slide {slide_num} / {TOTAL_SLIDES}",
        font_size=9.5,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
    )


def add_diagram_box(slide, left, top, width, height, candidate_paths, caption, placeholder_title, placeholder_bullets):
    """Embed the first existing PNG from candidate_paths, or draw a clean placeholder box."""
    add_rect(slide, left, top, width, height, WHITE, border_color=BORDER, border_pt=1.2, rounded=True)

    found_path = None
    for rel in candidate_paths:
        p = REPO_ROOT / rel
        if p.exists() and p.is_file():
            found_path = p
            break

    if found_path is not None:
        pad = 0.10
        cap_h = 0.30
        img_box_w = width - 2 * pad
        img_box_h = height - 2 * pad - cap_h
        # Add picture scaled to fit within box while preserving aspect ratio
        pic = slide.shapes.add_picture(str(found_path), Inches(left + pad), Inches(top + pad))
        ratio_w = img_box_w / (pic.width / 914400)
        ratio_h = img_box_h / (pic.height / 914400)
        scale = min(ratio_w, ratio_h)
        new_w = (pic.width / 914400) * scale
        new_h = (pic.height / 914400) * scale
        pic.width = Inches(new_w)
        pic.height = Inches(new_h)
        pic.left = Inches(left + pad + (img_box_w - new_w) / 2)
        pic.top = Inches(top + pad + (img_box_h - new_h) / 2)
        add_textbox(
            slide,
            left + pad,
            top + height - cap_h - 0.04,
            width - 2 * pad,
            cap_h,
            f"{caption} ({found_path.name})",
            font_size=9.5,
            bold=True,
            color=SLATE,
            align=PP_ALIGN.CENTER,
        )
    else:
        # Clean placeholder box when PNG hasn't been rendered/merged yet
        add_rect(slide, left + 0.12, top + 0.12, width - 0.24, height - 0.50, LIGHT_NAVY, border_color=SLATE, border_pt=1.5, rounded=True)
        add_pill(slide, left + 0.28, top + 0.26, 1.55, 0.28, "DIAGRAM SLOT", SLATE, WHITE, font_size=9.5)
        add_textbox(slide, left + 1.95, top + 0.26, width - 2.25, 0.30, placeholder_title, font_size=12.5, bold=True, color=NAVY)
        add_textbox(
            slide,
            left + 0.28,
            top + 0.62,
            width - 0.56,
            0.28,
            f"Expected asset: {candidate_paths[0]}",
            font_size=9.5,
            bold=False,
            color=TERRACOTTA,
        )
        add_bullets(slide, left + 0.28, top + 0.94, width - 0.56, height - 1.45, placeholder_bullets, font_size=10.5, color=INK, space_after=4)
        add_textbox(
            slide,
            left + 0.12,
            top + height - 0.34,
            width - 0.24,
            0.28,
            caption,
            font_size=9.5,
            bold=True,
            color=SLATE,
            align=PP_ALIGN.CENTER,
        )


def add_notes(slide, text):
    notes_slide = slide.notes_slide
    notes_slide.notes_text_frame.text = text.strip()


# ---------------------------------------------------------------------------
# Slide Builders (1–14 Main + 15–19 Backup Q&A)
# ---------------------------------------------------------------------------
def build_slide_01(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, NAVY)

    # Top accent bar & badges
    add_rect(slide, 0, 0, 13.333, 0.10, TERRACOTTA)
    add_pill(slide, 0.60, 0.38, 2.50, 0.34, "TOPIC CARD 06  |  PURE MFI", SLATE, WHITE, font_size=10.5)
    add_pill(slide, 10.65, 0.38, 1.15, 0.36, "M1", TERRACOTTA, WHITE, font_size=11.5)
    add_pill(slide, 11.90, 0.38, 1.00, 0.36, "0:30", EMERALD, WHITE, font_size=11.5)

    # Main title & subtitle
    add_textbox(
        slide,
        0.60,
        0.92,
        12.1,
        0.90,
        "Offline-First Microfinance Loan System (MFI)",
        font_size=34,
        bold=True,
        color=WHITE,
    )
    add_textbox(
        slide,
        0.60,
        1.78,
        12.1,
        0.55,
        "Executive SAD Defense — 16 Deliverables across Hybrid RUP + Weekly Agile Sprints (8 Weeks, 4 Phase Gates)",
        font_size=15,
        color=RGBColor(0xCB, 0xD5, 0xE1),
    )

    # 3 Core Pillars strip
    pillars = [
        ("Pillar 1: Offline-First Edge Sync", "Append-only SQLite/SQLCipher event log, WebP collateral <=500 KB, idempotent REST sync."),
        ("Pillar 2: Data & BPMN Modeling", "Automated underwriting BPMN, 12-table 3NF/BCNF ERD, group guarantees & dynamic amortization."),
        ("Pillar 3: Patterns & Compliance", "Strategy/Rules DTI scoring, deferred Ed25519 Maker-Checker SoD, hash-chained Central Bank audit."),
    ]
    for idx, (ptitle, pdesc) in enumerate(pillars):
        x = 0.60 + idx * 4.10
        add_card(slide, x, 2.50, 3.92, 1.25, title=ptitle, title_color=NAVY, fill_color=STONE, border_color=BORDER, accent_color=TERRACOTTA, title_size=12)
        add_textbox(slide, x + 0.18, 2.92, 3.60, 0.72, pdesc, font_size=10.5, color=INK)

    # 6-Member Team Role Allocation Table
    add_textbox(slide, 0.60, 3.95, 12.1, 0.32, "6-Member Team Role Allocation & Presentation Ownership", font_size=13, bold=True, color=WHITE)
    headers = ["Member", "Role Title", "Chapter & Deliverable Ownership", "Defense Slot"]
    rows = [
        ["M1", "Lead Systems Analyst", "Ch. 1–3: Problem, Iceberg/5 Whys, Rich Picture, Stakeholders, IEEE SRS (D1–D3)", "Slides 1–4 (3:30)"],
        ["M2", "Business Process Architect", "Ch. 4: As-Is Bottlenecks & To-Be Automated Underwriting BPMN (D4)", "Slides 5–6 (2:30)"],
        ["M3", "UML & Behavioral Modeler", "Ch. 5–6: Extended Use Cases, UML Class, Sequence, Activity, State-Machine (D5–D7)", "Slides 7–8 (1:30)"],
        ["M4", "Data & API Integration Engineer", "Ch. 7 & 11: 12-Table 3NF/BCNF ERD, Data Dictionary & OpenAPI Contracts (D8, D11)", "Slide 9 (1:30)"],
        ["M5", "Solutions, Security & Cloud Architect", "Ch. 9–13: Edge-Sync Arch, GoF Patterns, STRIDE/SoD, Multi-AZ Cloud (D9–D10, D12–D13)", "Slides 10–12 (3:00)"],
        ["M6", "UX, Prototype & QA/RTM Lead", "Phase 4: Living RTM, Weekly 10-Min Gates, Hybrid Demo & Deck (D14–D16)", "Slides 13–15 (2:30)"],
    ]
    add_table(slide, 0.60, 4.30, 12.13, 2.55, headers, rows, col_widths=[0.85, 2.65, 6.93, 1.70], header_bg=SLATE, font_size=10)

    add_textbox(slide, 0.60, 7.05, 12.1, 0.30, "Target Pacing: 14:30 Presentation + 0:30 Buffer  |  Slide 1 / 20", font_size=10, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.RIGHT)

    add_notes(
        slide,
        """[0:00 - 0:30 | Speaker: M1 — Lead Systems Analyst]
Good morning, panel. We are presenting Topic Card 06: our Offline-First Microfinance Loan System (MFI), engineered across an 8-week Hybrid RUP and Weekly Agile cadence covering all 16 SAD deliverables.
Our solution targets three core pillars: resilient offline-first edge synchronization for rural field officers, 3NF/BCNF relational integrity with automated BPMN underwriting, and Strategy/Rules credit scoring backed by cryptographic Maker-Checker Segregation of Duties.
As shown on screen, each of our six specialists—M1 through M6—owns a distinct vertical slice of the SDLC and will walk you through our 14-minute-30-second defense, ending with a live 3-Act hybrid prototype demonstration.
Let's begin with the rural microfinance problem context and root-cause analysis.""",
    )


def build_slide_02(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Pain Points, Root-Cause Analysis & Rich Picture",
        "Ch. 1 (D1): Why paper-based rural MFI lending fails borrowers and branches",
        "M1",
        "1:00",
    )

    # Left: 3 Core Pain Points + Iceberg/5 Whys
    add_card(slide, 0.45, 1.12, 6.10, 2.55, title="3 Critical Rural MFI Pain Points (Visible Symptoms)", title_color=CRIMSON, accent_color=CRIMSON)
    add_bullets(
        slide,
        0.65,
        1.52,
        5.75,
        2.05,
        [
            ("10-Day Approval Delay:", "Field officers collect paper KYC & physical photos, then manually re-enter data at branches."),
            ("Inconsistent DTI Scoring:", "Branch underwriters apply ad-hoc spreadsheets, causing credit-risk drift across regions."),
            ("Manual Weekly Reconciliation:", "Field repayment receipts are reconciled manually every Friday, hiding cash discrepancies."),
        ],
        font_size=11,
    )

    add_card(slide, 0.45, 3.82, 6.10, 3.08, title="Iceberg Model & 5 Whys Root-Cause Chain", title_color=NAVY, accent_color=SLATE)
    add_bullets(
        slide,
        0.65,
        4.22,
        5.75,
        2.58,
        [
            ("Event (Tip):", "10-day loan turnaround & frequent duplicate/lost rural applications."),
            ("Pattern:", "Offline 3G blackouts force paper workarounds and batched end-of-week branch trips."),
            ("Structure (Why 1–3):", "No encrypted edge cache, no idempotent sync, and no centralized scoring rules engine."),
            ("Mental Model (Why 4–5):", "Legacy assumption that branch connectivity is required for KYC, scoring, and SoD."),
            ("Root Fix:", "Decouple capture from connectivity via append-only event logs + deferred SoD."),
        ],
        font_size=10.5,
        space_after=4,
    )

    # Right: Rich Picture diagram or placeholder
    add_diagram_box(
        slide,
        6.75,
        1.12,
        6.13,
        5.78,
        ["diagrams/rendered/fig1_rich_picture.png", "diagrams/rendered/rich_picture.png"],
        "D1 Rich Picture: Rural Field Reality vs. Digital MFI Target",
        "Rich Picture: 6 Stakeholders & Offline Friction Zones",
        [
            ("Rural Borrowers & Solidarity Groups:", "Need fast working capital without 3 branch trips."),
            ("Field Credit Officers (3G Dead Zones):", "Carry paper forms + unverified camera photos."),
            ("Branch Underwriters & Risk Committee:", "Overwhelmed by manual re-entry & inconsistent DTI."),
            ("Finance/Treasury & Central Bank:", "Lack real-time recon & tamper-evident audit trails."),
        ],
    )

    add_footer(slide, 2, "Phase 1: Discovery & Problem Analysis (D1)")

    add_notes(
        slide,
        """[0:30 - 1:30 | Speaker: M1 — Lead Systems Analyst]
Rural microfinance branches face three acute operational bottlenecks: a 10-day approval delay caused by paper KYC and manual branch re-entry, inconsistent Debt-to-Income scoring across branches, and manual end-of-week repayment reconciliation.
Applying the Iceberg Model and 5 Whys reveals that the root cause is not staff inefficiency—it is a structural assumption that underwriting requires continuous branch connectivity. Because rural 3G drops frequently, field officers fall back to paper, creating duplicate records and un-auditable spreadsheet scoring.
Our Rich Picture maps these friction zones across rural borrowers, field officers, branch underwriters, treasury, and regulators, pointing directly to an offline-first edge architecture.
Next, I'll examine how our six stakeholder groups shape the system's governance.""",
    )


def build_slide_03(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Stakeholder Power-Interest Matrix (Topic Card 06)",
        "Ch. 2 (D2): Governance & engagement strategy across all 6 Card 06 actors",
        "M1",
        "1:00",
    )

    # 2x2 Power-Interest Quadrant
    quads = [
        (0.45, 1.12, "HIGH POWER / LOW INTEREST — Keep Satisfied", SLATE, LIGHT_NAVY, [
            ("Central Bank Regulators:", "Mandate immutable audit logs, SoD, and rule-version traceability; periodic audit exports."),
        ]),
        (4.15, 1.12, "HIGH POWER / HIGH INTEREST — Manage Closely", CRIMSON, LIGHT_CRIMSON, [
            ("Risk & Credit Committee:", "Own DTI scoring policy, grey-zone escalations, and Maker-Checker governance."),
            ("Finance / Treasury Team:", "Execute disbursements, dynamic amortization, and automated daily reconciliation."),
            ("Branch Underwriters:", "Perform authoritative DTI review and Checker co-sign before fund release."),
        ]),
        (0.45, 4.08, "LOW POWER / LOW INTEREST — Monitor", MUTED, WHITE, [
            ("External IT / Cloud Ops (Secondary):", "Monitor multi-AZ uptime, backup health, and TLS/KMS key rotation."),
        ]),
        (4.15, 4.08, "LOW POWER / HIGH INTEREST — Keep Informed", EMERALD, LIGHT_EMERALD, [
            ("Field Credit Officers:", "Daily primary users; need <=500 KB WebP capture, instant edge DTI pre-qual, 1-tap sync."),
            ("Rural Borrowers & Solidarity Groups:", "Need transparent schedules, group quorum clarity, and <48h turnaround."),
        ]),
    ]
    for x, y, title, tcolor, bg, bullets in quads:
        add_card(slide, x, y, 3.55, 2.80, title=title, title_color=tcolor, fill_color=bg, border_color=BORDER, accent_color=tcolor, title_size=10.5)
        add_bullets(slide, x + 0.18, y + 0.48, 3.25, 2.22, bullets, font_size=10.5, space_after=5)

    # Right panel: Engagement & Conflict Resolution Summary
    add_card(slide, 7.90, 1.12, 4.98, 5.76, title="Stakeholder Alignment & Design Drivers", title_color=NAVY, fill_color=WHITE, accent_color=TERRACOTTA, title_size=13)
    headers = ["Stakeholder", "Primary Goal", "System Mechanism"]
    rows = [
        ["Rural Borrowers", "Fast, fair credit", "Digital KYC + <48h SLA"],
        ["Field Officers", "Zero double-entry", "Offline SQLCipher + 1-tap sync"],
        ["Underwriters", "Consistent risk", "Strategy DTI + 403 SoD guard"],
        ["Risk Committee", "Policy control", "Hot-swap Strategy versioning"],
        ["Finance/Treasury", "Zero recon drift", "Auto-recon batch engine"],
        ["Central Bank", "Tamper-proof audit", "SHA-256 chained audit_logs"],
    ]
    add_table(slide, 8.08, 1.60, 4.64, 3.45, headers, rows, col_widths=[1.40, 1.45, 1.79], header_bg=NAVY, font_size=9.5)
    add_bullets(
        slide,
        8.08,
        5.20,
        4.64,
        1.55,
        [
            ("Key Tension Resolved:", "Field Officers want speed; Regulators & Risk want strict SoD."),
            ("Resolution:", "Deferred cryptographic SoD—fast offline Maker capture + mandatory online Checker co-sign."),
        ],
        font_size=10.5,
        space_after=4,
    )

    add_footer(slide, 3, "Phase 1: Stakeholder Analysis (D2)")

    add_notes(
        slide,
        """[1:30 - 2:30 | Speaker: M1 — Lead Systems Analyst]
Slide 3 maps all six Topic Card 06 stakeholders on a Power-Interest Matrix.
In the Manage Closely quadrant sit the Risk & Credit Committee, Finance/Treasury, and Branch Underwriters—who govern DTI policy, Maker-Checker approvals, and disbursements. Central Bank Regulators hold high power with periodic audit interest, requiring tamper-evident hash-chained logs. Meanwhile, Field Credit Officers and Rural Borrowers have high daily interest and drive our offline UX and sub-48-hour SLA.
The central stakeholder tension is speed versus compliance: field officers need instant offline capture, while regulators forbid single-user loan approval. We resolve this with deferred cryptographic Segregation of Duties.
Now let's translate these stakeholder needs into formal MoSCoW functional and non-functional requirements.""",
    )


def build_slide_04(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "IEEE SRS: MoSCoW Functional & Measurable Non-Functional Requirements",
        "Ch. 3 (D3): Baseline scope locked at Phase Gate 1 and traced in rtm/living_rtm.csv",
        "M1",
        "1:00",
    )

    # Left: FR-01..FR-08 MoSCoW Table
    add_card(slide, 0.45, 1.12, 7.35, 5.76, title="Functional Requirements (FR-01 .. FR-08)", title_color=NAVY, accent_color=NAVY)
    fr_headers = ["ID", "Requirement", "Priority", "RTM Anchor"]
    fr_rows = [
        ["FR-01", "Offline KYC & WebP Collateral Capture (<=500 KB)", "Must", "T-01 / TC-01"],
        ["FR-02", "Solidarity Group Guarantee & Quorum Enforcement", "Must", "T-02 / TC-02"],
        ["FR-03", "Configurable Strategy/Rules DTI Credit Scoring", "Must", "T-03 / TC-03"],
        ["FR-04", "Automated Underwriting & Maker-Checker SoD (403)", "Must", "T-04 / TC-04"],
        ["FR-05", "Dynamic Amortization & Loan Disbursement", "Must", "T-05 / TC-05"],
        ["FR-06", "Offline Repayment Capture & Auto-Reconciliation", "Must", "T-06 / TC-06"],
        ["FR-07", "Hash-Chained Audit Export & Tamper Verification", "Must", "T-07 / TC-07"],
        ["FR-08", "SMS / Push Repayment Reminders & Offline Receipt", "Should", "Phase 4 Ext."],
    ]
    add_table(slide, 0.62, 1.56, 7.02, 5.10, fr_headers, fr_rows, col_widths=[0.75, 4.17, 0.85, 1.25], header_bg=NAVY, font_size=10)

    # Right: NFR-01..NFR-06 Measurable Targets
    add_card(slide, 8.00, 1.12, 4.88, 5.76, title="Measurable Non-Functional Targets (NFR-01 .. NFR-06)", title_color=EMERALD, accent_color=EMERALD)
    nfr_headers = ["ID", "Quality Attribute", "Measurable Target"]
    nfr_rows = [
        ["NFR-01", "Audit Integrity", "100% SHA-256 hash-chained; 0 undetected tampers"],
        ["NFR-02", "Offline Endurance", ">= 14 days local SQLCipher operation without 3G"],
        ["NFR-03", "Idempotent Sync", "0 duplicate loans across 100x retry replay"],
        ["NFR-04", "Media Efficiency", "WebP collateral <= 500 KB/app; 3NF URI+hash only"],
        ["NFR-05", "SoD Enforcement", "0 Maker=Checker bypasses (HTTP 403 enforced)"],
        ["NFR-06", "Approval Latency", "< 48h end-to-end SLA (down from 10 days)"],
    ]
    add_table(slide, 8.16, 1.56, 4.56, 3.85, nfr_headers, nfr_rows, col_widths=[0.80, 1.35, 2.41], header_bg=EMERALD, font_size=9.5)

    add_card(slide, 8.16, 5.55, 4.56, 1.15, title="Scope Guardrail (Assumptions & Constraints)", title_color=TERRACOTTA, fill_color=LIGHT_AMBER, accent_color=TERRACOTTA, title_size=10.5)
    add_textbox(
        slide,
        8.32,
        5.92,
        4.28,
        0.70,
        "Pure MFI scope; 8-week schedule protected by MoSCoW freeze after Week 6 and mandatory 10-min weekly RTM gates.",
        font_size=9.8,
        color=INK,
    )

    add_footer(slide, 4, "Phase 1: IEEE SRS & Requirements Baseline (D3)")

    add_notes(
        slide,
        """[2:30 - 3:30 | Speaker: M1 — Lead Systems Analyst]
Our IEEE SRS locks seven Must-Have functional requirements—FR-01 through FR-07—covering offline KYC and collateral capture, solidarity group quorum checks, Strategy DTI scoring, Maker-Checker SoD, dynamic amortization, automated repayment reconciliation, and Central Bank audit export, plus FR-08 as a Should-Have.
Every NFR has a hard verification threshold: 14 days of offline endurance, zero duplicates across 100x sync replays, WebP payloads under 500 kilobytes, zero SoD bypasses, and a reduction in approval turnaround from 10 days to under 48 hours.
With our requirements baselined, I'll hand over to M2 to walk through our As-Is bottlenecks and To-Be BPMN process re-engineering.""",
    )


def build_slide_05(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "As-Is BPMN: Manual Bottlenecks & Red Failure Zones",
        "Ch. 4 (D4): Visualizing why paper handoffs create a 10-day approval lag",
        "M2",
        "1:15",
    )

    # Left: As-Is BPMN Diagram
    add_diagram_box(
        slide,
        0.45,
        1.12,
        8.35,
        5.76,
        ["diagrams/rendered/fig2a_as_is_bpmn.png"],
        "Figure 2a: As-Is MFI Loan Process (Red Bottleneck Callouts)",
        "As-Is BPMN (Pools: Borrower, Field Officer, Branch, Finance)",
        [
            ("Red Bottleneck #1 (Paper Re-Entry):", "Field Officer collects paper KYC -> travels to branch -> manual re-entry (+5–10 days)."),
            ("Red Bottleneck #2 (DTI Drift):", "Branch Underwriter scores DTI in local spreadsheets -> inconsistent branch decisions."),
            ("Red Bottleneck #3 (Weekly Recon):", "Field repayments held until Friday -> manual ledger matching & missing receipt disputes."),
        ],
    )

    # Right: Bottleneck Impact Cards
    add_card(slide, 9.00, 1.12, 3.88, 1.80, title="Bottleneck 1: Paper Re-Entry", title_color=CRIMSON, fill_color=LIGHT_CRIMSON, accent_color=CRIMSON, title_size=12)
    add_bullets(
        slide,
        9.18,
        1.52,
        3.56,
        1.30,
        [
            ("Root Delay:", "10-day average approval cycle."),
            ("Error Rate:", "Manual transcription typos & lost physical photos."),
        ],
        font_size=10.5,
    )

    add_card(slide, 9.00, 3.08, 3.88, 1.80, title="Bottleneck 2: Ad-Hoc DTI", title_color=CRIMSON, fill_color=LIGHT_CRIMSON, accent_color=CRIMSON, title_size=12)
    add_bullets(
        slide,
        9.18,
        3.48,
        3.56,
        1.30,
        [
            ("Policy Drift:", "No versioned rules; branch-level subjectivity."),
            ("Audit Gap:", "Cannot reproduce why a loan was approved 6 months ago."),
        ],
        font_size=10.5,
    )

    add_card(slide, 9.00, 5.04, 3.88, 1.84, title="Bottleneck 3: Friday Recon", title_color=CRIMSON, fill_color=LIGHT_CRIMSON, accent_color=CRIMSON, title_size=12)
    add_bullets(
        slide,
        9.18,
        5.44,
        3.56,
        1.34,
        [
            ("Batch Lag:", "5–7 day blind spot in portfolio arrears."),
            ("Discrepancies:", "Manual cash-to-ledger matching by Finance."),
        ],
        font_size=10.5,
    )

    add_footer(slide, 5, "Phase 1: As-Is Business Process Analysis (D4)")

    add_notes(
        slide,
        """[3:30 - 4:45 | Speaker: M2 — Business Process Architect]
Thank you, M1. Slide 5 presents our As-Is BPMN across four swimlanes: Rural Borrower, Field Credit Officer, Branch Underwriter, and Finance/Treasury.
We highlighted three red bottleneck zones. First, paper KYC and physical collateral photos force a physical trip back to the branch for manual re-entry, driving the 10-day approval delay. Second, branch underwriters calculate DTI using inconsistent local spreadsheets with zero rule-version traceability. Third, field repayments sit unrecorded in the central ledger until manual Friday reconciliation.
Now let's look at how our To-Be BPMN eliminates every one of these manual handoffs.""",
    )


def build_slide_06(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "To-Be BPMN: Automated Gateways & KPI Transformation",
        "Ch. 4 (D4): Edge-sync capture, Strategy XOR gateways & automated reconciliation",
        "M2",
        "1:15",
    )

    # Left: To-Be BPMN Diagram
    add_diagram_box(
        slide,
        0.45,
        1.12,
        8.35,
        5.76,
        ["diagrams/rendered/fig2b_to_be_bpmn.png"],
        "Figure 2b: To-Be Automated MFI Process (Green Automation Gateways)",
        "To-Be BPMN (Edge Sync + Strategy Gateways + Auto-Recon)",
        [
            ("Green Gateway #1 (Offline Edge):", "T-01/T-02 capture KYC, WebP photo & group quorum locally; instant edge DTI pre-qual."),
            ("Green Gateway #2 (Strategy XOR):", "T-03/T-04 run versioned Strategy DTI; auto-approve low risk or escalate Maker-Checker."),
            ("Green Gateway #3 (Auto-Recon):", "T-06/T-07 match offline repayment receipts against dynamic schedules automatically."),
        ],
    )

    # Right: KPI Delta Table & Highlights
    add_card(slide, 9.00, 1.12, 3.88, 3.55, title="As-Is vs. To-Be KPI Delta", title_color=EMERALD, fill_color=WHITE, accent_color=EMERALD, title_size=12.5)
    kpi_headers = ["Metric", "As-Is", "To-Be"]
    kpi_rows = [
        ["Approval SLA", "10 Days", "< 48 Hours (-80%)"],
        ["Data Re-Entry", "100% Manual", "0% (Idempotent Sync)"],
        ["DTI Consistency", "Ad-hoc", "100% Version-Pinned"],
        ["Repayment Recon", "Weekly Manual", "Real-Time Auto-Match"],
        ["Audit Trail", "Paper / Logs", "SHA-256 Hash Chain"],
    ]
    add_table(slide, 9.15, 1.58, 3.58, 2.90, kpi_headers, kpi_rows, col_widths=[1.25, 0.95, 1.38], header_bg=EMERALD, font_size=9.5)

    add_card(slide, 9.00, 4.84, 3.88, 2.04, title="BPMN Quality & Gateways", title_color=NAVY, fill_color=LIGHT_EMERALD, accent_color=EMERALD, title_size=12)
    add_bullets(
        slide,
        9.18,
        5.24,
        3.56,
        1.55,
        [
            ("XOR Policy Gate:", "Cleanly routes low-risk vs. grey-zone loans to Risk Committee."),
            ("Event-Based Sync:", "Timer/signal boundary events handle 3G retries without duplicate bookings."),
        ],
        font_size=10.5,
    )

    add_footer(slide, 6, "Phase 1: To-Be Process Re-Engineering (D4)")

    add_notes(
        slide,
        """[4:45 - 6:00 | Speaker: M2 — Business Process Architect]
In our To-Be BPMN, green automation gateways replace every red bottleneck.
Field Credit Officers capture KYC, solidarity group consent, and compressed WebP collateral photos offline, receiving instant edge DTI pre-qualification. Upon connectivity, the sync engine replays append-only events idempotently, executes the authoritative Strategy DTI model, and routes loans through an XOR policy gateway—auto-approving low-risk loans or escalating grey-zone cases for Maker-Checker review. Finally, field repayments auto-reconcile against dynamic amortization schedules.
This cuts approval turnaround by 80%—from 10 days to under 48 hours—and eliminates manual Friday reconciliation.
I'll now pass to M3 to present our UML domain and behavioral models.""",
    )


def build_slide_07(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "UML Class Diagram & Strategy/Rules Scoring Design",
        "Ch. 5–6 (D5–D6): Domain entities, composition & pluggable ScoringStrategy",
        "M3",
        "0:45",
    )

    add_diagram_box(
        slide,
        0.45,
        1.12,
        8.25,
        5.76,
        ["diagrams/rendered/fig3_uml_class.png"],
        "Figure 3: UML Class Diagram with ScoringStrategy Interface",
        "UML Class Diagram (Core Domain + Strategy Pattern)",
        [
            ("Aggregates & Composition:", "Borrower -> SolidarityGroup (quorum), LoanApplication *-- CollateralAsset & AmortizationSchedule."),
            ("Strategy Interface:", "<<interface>> ScoringStrategy implemented by StandardDTI, GroupGuaranteeDTI, SeasonalCashFlowDTI."),
            ("Audit & Sync:", "OfflineEventLog & AuditLogEntry capture idempotency_key and sha256_hash."),
        ],
    )

    add_card(slide, 8.90, 1.12, 3.98, 2.75, title="Extended Use Cases (D5)", title_color=NAVY, accent_color=SLATE, title_size=12)
    add_bullets(
        slide,
        9.08,
        1.52,
        3.64,
        2.25,
        [
            ("UC-01:", "Offline Origination & Idempotent Sync."),
            ("UC-02:", "Solidarity Group Quorum Attestation."),
            ("UC-03:", "Strategy DTI Appraisal & SoD Approval."),
            ("UC-04:", "Offline Repayment & Auto-Reconciliation."),
        ],
        font_size=10.5,
    )

    add_card(slide, 8.90, 4.02, 3.98, 2.86, title="Why Composition & Strategy?", title_color=TERRACOTTA, fill_color=LIGHT_AMBER, accent_color=TERRACOTTA, title_size=12)
    add_bullets(
        slide,
        9.08,
        4.42,
        3.64,
        2.35,
        [
            ("Zero Branch Drift:", "ScoringStrategy decouples DTI math from LoanApplication."),
            ("Hot-Swappable:", "Risk Committee activates new rule versions without app redeployment."),
            ("Strong Ownership:", "CollateralAsset and AmortizationSchedule are composed under LoanApplication."),
        ],
        font_size=10.5,
    )

    add_footer(slide, 7, "Phase 2: Domain Modeling & Class Design (D5–D6)")

    add_notes(
        slide,
        """[6:00 - 6:45 | Speaker: M3 — UML & Behavioral Modeler]
Thank you, M2. Slide 7 shows our UML Class Diagram grounded in four fully dressed Extended Use Cases—UC-01 through UC-04.
At the center is LoanApplication, composed with CollateralAsset and AmortizationSchedule, and linked to SolidarityGroup to enforce minimum guarantor quorum.
Crucially, credit appraisal delegates to the ScoringStrategy interface, realized by StandardDTI, GroupGuaranteeDTI, and SeasonalCashFlowDTI. This lets the Risk & Credit Committee swap or version scoring models without touching mobile client code.
Next, let's see how loan states and Segregation of Duties are enforced dynamically.""",
    )


def build_slide_08(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Loan Lifecycle State-Machine & Maker-Checker SoD",
        "Ch. 6 (D7): Guarded state transitions preventing premature disbursement or self-approval",
        "M3",
        "0:45",
    )

    add_diagram_box(
        slide,
        0.45,
        1.12,
        8.25,
        5.76,
        ["diagrams/rendered/fig5_loan_statemachine.png"],
        "Figure 5: Loan Lifecycle State-Machine (SM-01) with SoD Guards",
        "State-Machine SM-01: Draft -> PendingSync -> Scored -> Approved -> Disbursed -> Active -> Closed",
        [
            ("Offline States:", "DraftOffline -> QueuedForSync (Ed25519 Maker signature attached)."),
            ("Underwriting Gate:", "Scored -> AutoApproved (low risk) OR PendingChecker (grey zone / high value)."),
            ("SoD Guard:", "[maker_id != checker_id AND quorum_met] required before Disbursed transition."),
        ],
    )

    add_card(slide, 8.90, 1.12, 3.98, 2.85, title="Critical Transition Guards", title_color=CRIMSON, fill_color=LIGHT_CRIMSON, accent_color=CRIMSON, title_size=12)
    add_bullets(
        slide,
        9.08,
        1.52,
        3.64,
        2.35,
        [
            ("Quorum Guard:", "Cannot leave DraftOffline if solidarity group members < minimum quorum."),
            ("Maker-Checker Guard:", "maker_id != checker_id enforced at state transition; same-user returns HTTP 403."),
            ("Idempotent Sync:", "Duplicate SyncEvent transitions are safely no-oped."),
        ],
        font_size=10.5,
    )

    add_card(slide, 8.90, 4.12, 3.98, 2.76, title="Behavioral Suite Alignment (D7)", title_color=NAVY, accent_color=EMERALD, title_size=12)
    add_bullets(
        slide,
        9.08,
        4.52,
        3.64,
        2.25,
        [
            ("SD-01 (Sequence):", "Proves 10x offline event replay yields 1 loan record."),
            ("AD-01 (Activity):", "Models parallel repayment matching & discrepancy flagging."),
            ("100% Traceability:", "Every state maps to tbl_loans.status and OpenAPI endpoints."),
        ],
        font_size=10.5,
    )

    add_footer(slide, 8, "Phase 2: Behavioral UML Suite (D7)")

    add_notes(
        slide,
        """[6:45 - 7:30 | Speaker: M3 — UML & Behavioral Modeler]
Slide 8 zooms into our Loan Lifecycle State-Machine, SM-01, which works alongside our Sequence and Activity diagrams.
A loan originates in DraftOffline with the Field Officer's Ed25519 Maker signature and cannot advance unless solidarity group quorum is met. Once synced and scored, low-risk loans below policy threshold transition to AutoApproved, while grey-zone or high-value loans enter PendingChecker.
Transitioning to Disbursed is strictly guarded by maker_id != checker_id—any same-user approval attempt is rejected with HTTP 403.
I'll now hand over to M4 to show how these domain invariants are persisted in our 3NF/BCNF database.""",
    )


def build_slide_09(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Core 3NF/BCNF ERD Zoom-In: Guarantees, Collateral & Schedules",
        "Ch. 7 (D8): 12-table normalized schema eliminating media bloat and update anomalies",
        "M4",
        "1:30",
    )

    add_diagram_box(
        slide,
        0.45,
        1.12,
        8.25,
        5.76,
        ["diagrams/rendered/zoom_erd_guarantees.png", "diagrams/rendered/fig6_erd_3nf.png"],
        "Figure 6 (Zoom-In): 3NF/BCNF Core Entities — Group Guarantees, Collateral & Amortization",
        "3NF/BCNF ERD Zoom-In (12 Tables Total)",
        [
            ("Borrower & Group:", "tbl_borrowers <-> tbl_group_guarantees (joint-and-several liability & quorum)."),
            ("Collateral Media:", "tbl_collateral_assets stores object URI + sha256_hash (WebP stays in object store)."),
            ("Scoring & Schedules:", "tbl_credit_scores pins strategy_version_id; tbl_amortization_schedules links to tbl_disbursements."),
            ("Audit & Recon:", "tbl_repayments, tbl_recon_batches, and hash-chained tbl_audit_logs."),
        ],
    )

    add_card(slide, 8.90, 1.12, 3.98, 3.05, title="3NF / BCNF Verification Proof", title_color=NAVY, accent_color=NAVY, title_size=12)
    add_bullets(
        slide,
        9.08,
        1.52,
        3.64,
        2.55,
        [
            ("1NF (Atomic):", "No repeating group arrays; tbl_group_guarantees resolves M:N borrower-group links."),
            ("2NF (Full Key):", "Every non-key attribute in tbl_amortization_schedules depends on full composite/surrogate PK."),
            ("3NF/BCNF:", "Scoring rule metadata isolated in tbl_loan_strategies—zero transitive dependencies."),
        ],
        font_size=10.5,
    )

    add_card(slide, 8.90, 4.32, 3.98, 2.56, title="Media & Audit Integrity", title_color=EMERALD, fill_color=LIGHT_EMERALD, accent_color=EMERALD, title_size=12)
    add_bullets(
        slide,
        9.08,
        4.72,
        3.64,
        2.05,
        [
            ("Zero DB Bloat:", "WebP photos (<=500 KB) live in object storage; DB stores only URI + SHA-256."),
            ("Hash-Chained Ledger:", "tbl_audit_logs links prev_hash -> row_hash for Central Bank tamper detection."),
        ],
        font_size=10.5,
    )

    add_footer(slide, 9, "Phase 2: 3NF/BCNF Database Design (D8)")

    add_notes(
        slide,
        """[7:30 - 9:00 | Speaker: M4 — Data & API Integration Engineer]
Thank you, M3. Slide 9 zooms into the core of our 12-table 3NF/BCNF Entity-Relationship Diagram.
We separated solidarity group attestations into tbl_group_guarantees to enforce joint-and-several liability and quorum without repeating columns. Scoring rule definitions live in tbl_loan_strategies and are pinned by version ID inside tbl_credit_scores, eliminating transitive dependencies and guaranteeing 100% score reproducibility.
To prevent relational database bloat from rural collateral photos, we compress images to WebP on the edge, store them in immutable object storage, and persist only the object URI and SHA-256 integrity hash in tbl_collateral_assets. Finally, tbl_amortization_schedules, tbl_repayments, tbl_recon_batches, and hash-chained tbl_audit_logs close the financial loop.
I'll now hand over to M5 for system architecture, design patterns, security, and cloud topology.""",
    )


def build_slide_10(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Edge-Sync System Architecture & Trade-Off Decisions",
        "Ch. 9 (D9): Offline-first mobile edge paired with idempotent REST sync & modular backend",
        "M5",
        "1:00",
    )

    # Top: 3-Tier Edge-to-Core Flow Boxes
    tiers = [
        (0.45, "1. Field Edge (Offline-First)", SLATE, [
            "SQLite/SQLCipher encrypted store",
            "Append-only Outbox Event Log",
            "HTML5 Canvas WebP (<=500 KB)",
            "Edge Strategy DTI Pre-Qual",
            "Ed25519 Device Maker Signature",
        ]),
        (4.70, "2. Idempotent Sync Gateway", TERRACOTTA, [
            "REST /api/v1/mfi/sync/events",
            "UUID Idempotency-Key deduplication",
            "SHA-256 payload & photo verify",
            "Conflict queue for stale versions",
            "TLS 1.3 mutual/token auth",
        ]),
        (8.95, "3. Modular MFI Core Services", NAVY, [
            "Underwriting & Strategy Engine",
            "Maker-Checker SoD Enforcer",
            "Dynamic Amortization Calculator",
            "Auto-Reconciliation Batch Engine",
            "Hash-Chained Central Bank Audit",
        ]),
    ]
    for x, title, color, bullets in tiers:
        add_card(slide, x, 1.12, 3.93, 2.75, title=title, title_color=color, fill_color=WHITE, accent_color=color, title_size=12.5)
        add_bullets(slide, x + 0.18, 1.54, 3.60, 2.22, bullets, font_size=10.5, space_after=4)

    # Bottom: Architecture Trade-Off Matrix
    add_card(slide, 0.45, 4.05, 12.43, 2.83, title="Key Architectural Trade-Offs (Justified for Rural MFI)", title_color=NAVY, accent_color=EMERALD, title_size=12.5)
    to_headers = ["Decision", "Chosen Option", "Rejected Alternative", "Rationale"]
    to_rows = [
        ["Offline Sync Model", "Append-only Event Log + UUID Idempotency", "Two-Way CRDT / Full DB Replication", "Simpler conflict semantics, 0 duplicate loans on flaky 3G retries"],
        ["Media Storage", "Edge WebP + Object Store + DB SHA-256 URI", "Base64 BLOBs inside PostgreSQL", "Keeps sync payload <= 500 KB and preserves 3NF/BCNF performance"],
        ["Backend Style", "Modular Monolith (Clean Domain Seams)", "Premature Microservices Mesh", "Fits 8-week delivery, ACID transactions across loans/schedules/audit"],
    ]
    add_table(slide, 0.62, 4.48, 12.10, 2.22, to_headers, to_rows, col_widths=[2.00, 3.15, 2.65, 4.30], header_bg=NAVY, font_size=10)

    add_footer(slide, 10, "Phase 3: System Architecture & Trade-Offs (D9)")

    add_notes(
        slide,
        """[9:00 - 10:00 | Speaker: M5 — Solutions, Security & Cloud Architect]
Thank you, M4. Slide 10 outlines our three-tier Edge-Sync Architecture.
On the left, the Field Officer's device operates fully offline using an encrypted SQLCipher store and an append-only event outbox, signing actions with an Ed25519 key. When 3G returns, the Sync Gateway validates UUID idempotency keys and SHA-256 media hashes before handing events to our modular MFI core services.
We made three deliberate trade-offs: append-only idempotent events over complex CRDTs to guarantee zero duplicate loans; WebP object storage over database BLOBs; and a modular monolith over microservices so loan approval, schedule generation, and audit logging share ACID transactions.
Next, let's examine our GoF design patterns and OpenAPI contracts.""",
    )


def build_slide_11(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "GoF Design Patterns & REST/OpenAPI 3.0 Contracts",
        "Ch. 10–11 (D10–D11): Maintainable extensibility & contract-first sync/ledger APIs",
        "M5",
        "1:00",
    )

    # Left: 4 GoF Patterns
    add_card(slide, 0.45, 1.12, 6.05, 5.76, title="4 Core GoF Design Patterns (D10)", title_color=NAVY, accent_color=TERRACOTTA, title_size=13)
    patterns = [
        ("Strategy Pattern (ScoringStrategy):", "Encapsulates StandardDTI, GroupGuaranteeDTI, and SeasonalCashFlowDTI; hot-swappable via PUT /strategies/active."),
        ("Observer Pattern (Audit & Alerts):", "Decouples LoanApproved and RepaymentMatched domain events from hash-chained audit logging and notifications."),
        ("Factory Pattern (AmortizationFactory):", "Instantiates flat, declining-balance, or seasonal repayment schedules from disbursed loan terms."),
        ("Command / Outbox Pattern (OfflineSync):", "Serializes offline mutations as immutable SyncEvent commands with Idempotency-Key for safe replay."),
    ]
    add_bullets(slide, 0.65, 1.60, 5.68, 5.10, patterns, font_size=11, space_after=10)

    # Right: OpenAPI 3.0 Endpoints Table
    add_card(slide, 6.70, 1.12, 6.18, 5.76, title="OpenAPI 3.0 Contract Surface (/api/v1/mfi/*)", title_color=SLATE, accent_color=SLATE, title_size=13)
    api_headers = ["Method & Endpoint", "Purpose & Contract Guard"]
    api_rows = [
        ["POST /sync/events", "Idempotent batch sync (Idempotency-Key + SHA-256)"],
        ["PUT /strategies/active", "Hot-swap DTI Strategy & pin version ID"],
        ["POST /underwriting/score", "Authoritative DTI score using active Strategy"],
        ["POST /underwriting/approve", "Checker co-sign; HTTP 403 if maker_id == checker_id"],
        ["POST /loans/{id}/disburse", "Release funds + generate dynamic amortization"],
        ["POST /repayments/capture", "Capture repayment & run auto-reconciliation batch"],
        ["GET /audit/export", "Export hash-chained ledger + verify chain integrity"],
    ]
    add_table(slide, 6.88, 1.60, 5.82, 4.10, api_headers, api_rows, col_widths=[2.45, 3.37], header_bg=SLATE, font_size=9.8)

    add_card(slide, 6.88, 5.82, 5.82, 0.90, title="Required Security Headers", title_color=EMERALD, fill_color=LIGHT_EMERALD, accent_color=EMERALD, title_size=10.5)
    add_textbox(slide, 7.05, 6.18, 5.50, 0.45, "X-User-Role  |  X-User-Id  |  Idempotency-Key  |  X-Device-Signature", font_size=10.5, bold=True, color=INK)

    add_footer(slide, 11, "Phase 3: Design Patterns & OpenAPI Contracts (D10–D11)")

    add_notes(
        slide,
        """[10:00 - 11:00 | Speaker: M5 — Solutions, Security & Cloud Architect]
Slide 11 connects our GoF design patterns directly to our OpenAPI 3.0 contracts.
We apply four patterns: Strategy for hot-swappable DTI scoring models, Observer to trigger hash-chained audit entries on every state change, Factory to build flat, declining, or seasonal amortization schedules, and Command-Outbox to serialize offline mutations safely.
On the right, our seven core REST endpoints under /api/v1/mfi enforce strict contract headers—X-User-Role, X-User-Id, Idempotency-Key, and X-Device-Signature—ensuring every API call is both idempotent and attributable.
Next, let's review our STRIDE security controls and Multi-AZ cloud deployment.""",
    )


def build_slide_12(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "STRIDE Security, Deferred SoD & Multi-AZ Cloud Topology",
        "Ch. 12–13 (D12–D13): Defense-in-depth from SQLCipher edge to immutable audit storage",
        "M5",
        "1:00",
    )

    # Left: STRIDE & RBAC/SoD Summary
    add_card(slide, 0.45, 1.12, 5.35, 5.76, title="STRIDE Mitigations & RBAC SoD Matrix (D12)", title_color=CRIMSON, accent_color=CRIMSON, title_size=12.5)
    stride_headers = ["Threat", "MFI Attack Vector", "Control Implemented"]
    stride_rows = [
        ["Spoofing", "Stolen field tablet", "Ed25519 device key + RBAC"],
        ["Tampering", "Altered offline photo/log", "SHA-256 hash + hash-chained DB"],
        ["Repudiation", "Denied approval/receipt", "Non-repudiable Maker+Checker sigs"],
        ["Info Disclosure", "Lost device / 3G sniff", "SQLCipher AES-256 + TLS 1.3"],
        ["DoS / Replay", "Flaky 3G sync storm", "UUID Idempotency-Key + rate limit"],
        ["Elev. Privilege", "Same-user self-approval", "DB/API SoD: maker_id != checker_id"],
    ]
    add_table(slide, 0.62, 1.56, 5.02, 3.65, stride_headers, stride_rows, col_widths=[1.25, 1.65, 2.12], header_bg=CRIMSON, font_size=9.5)

    add_card(slide, 0.62, 5.35, 5.02, 1.38, title="Central Bank Audit Guarantee", title_color=NAVY, fill_color=LIGHT_NAVY, accent_color=NAVY, title_size=11)
    add_textbox(
        slide,
        0.78,
        5.72,
        4.70,
        0.92,
        "Every ledger mutation computes row_hash = SHA256(prev_hash || payload). Any row alteration breaks the chain and is flagged immediately.",
        font_size=10,
        color=INK,
    )

    # Right: Cloud Architecture Diagram
    add_diagram_box(
        slide,
        6.00,
        1.12,
        6.88,
        5.76,
        ["diagrams/rendered/fig7_cloud_architecture.png"],
        "Figure 7: Multi-AZ Cloud Deployment Topology (D13)",
        "Multi-AZ Cloud Topology (Active-Active API + Standby DB)",
        [
            ("Edge & WAF:", "TLS 1.3 termination, rate limiting, and API Gateway."),
            ("App Tier (AZ-1 & AZ-2):", "Stateless containerized FastAPI/Uvicorn workers behind ALB."),
            ("Data Tier:", "Managed PostgreSQL Primary (AZ-1) + Sync Standby (AZ-2) + WORM Object Store for WebP & Audit Exports."),
        ],
    )

    add_footer(slide, 12, "Phase 3: Security & Cloud Deployment (D12–D13)")

    add_notes(
        slide,
        """[11:00 - 12:00 | Speaker: M5 — Solutions, Security & Cloud Architect]
Slide 12 summarizes our STRIDE threat model and Multi-AZ Cloud Topology.
To counter spoofing, tampering, and privilege escalation, field devices use SQLCipher AES-256 encryption and Ed25519 Maker signatures, while the server enforces maker_id != checker_id and chains every financial event into an immutable SHA-256 audit log.
Our Multi-AZ deployment places stateless API containers behind a TLS 1.3 WAF and load balancer across two availability zones, backed by a synchronous-standby PostgreSQL cluster and immutable object storage for WebP collateral and Central Bank audit exports.
I'll now hand over to M6 for our live 3-Act Hybrid Demo and Living RTM verification.""",
    )


def build_slide_13(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Live Hybrid Demo (\"MFI Loan in 3 Acts\") & 100% Living RTM",
        "Phase 4 (D14–D15): End-to-end verification across TC-01..TC-10 & rtm/living_rtm.csv",
        "M6",
        "1:00",
    )

    # Top: 3 Acts Storyboard
    acts = [
        (0.45, "Act 1: Offline Field Edge (0:40)", TERRACOTTA, [
            "Toggle Offline Mode; capture KYC & Group Quorum (4/3).",
            "Compress collateral photo to WebP <=500 KB + SHA-256.",
            "Sync Queue & Replay 10x -> 0 duplicates (TC-01, TC-02).",
        ]),
        (4.70, "Act 2: Strategy & SoD (0:40)", SLATE, [
            "Hot-swap ScoringStrategy (GroupGuaranteeDTI) (TC-03).",
            "Same-user Maker+Checker -> HTTP 403 SoD block (TC-04).",
            "Checker co-signs -> Disburse & Dynamic Schedule (TC-05).",
        ]),
        (8.95, "Act 3: Auto-Recon & Audit (0:40)", EMERALD, [
            "Capture offline repayment & run Auto-Recon (TC-06).",
            "Verify SHA-256 hash chain across tbl_audit_logs (TC-07).",
            "Simulate Tamper Attack -> instant chain break alert (TC-08..10).",
        ]),
    ]
    for x, title, color, bullets in acts:
        add_card(slide, x, 1.12, 3.93, 2.35, title=title, title_color=color, fill_color=WHITE, accent_color=color, title_size=12)
        add_bullets(slide, x + 0.18, 1.54, 3.60, 1.85, bullets, font_size=10.2, space_after=4)

    # Bottom: TC-01..TC-10 & RTM Coverage Table
    add_card(slide, 0.45, 3.62, 12.43, 3.26, title="Living RTM & Automated Test Coverage (TC-01 .. TC-10 = 100% Verified)", title_color=NAVY, accent_color=NAVY, title_size=12)
    tc_headers = ["Test ID", "SRS / Control", "Verified Behavior (Pytest + Live Prototype)", "Status"]
    tc_rows = [
        ["TC-01 / TC-02", "FR-01, FR-02 / CTRL-01..02", "10x idempotent sync replay -> 0 duplicates; group quorum < min -> HTTP 422", "PASS (Act 1)"],
        ["TC-03 / TC-04", "FR-03, FR-04 / CTRL-03..04", "Hot-swap Strategy DTI without deploy; same-user Maker+Checker -> HTTP 403", "PASS (Act 2)"],
        ["TC-05 / TC-06", "FR-05, FR-06 / CTRL-05..06", "Dynamic flat/declining/seasonal schedule; offline repayment auto-reconciles", "PASS (Act 2–3)"],
        ["TC-07 / TC-08", "NFR-01 / CTRL-07", "SHA-256 hash chain intact; simulated DB tamper detected immediately", "PASS (Act 3)"],
        ["TC-09 / TC-10", "NFR-03, NFR-04 / CTRL-01", "WebP payload <= 500 KB check; 100% bidirectional RTM closure in living_rtm.csv", "PASS (Gate 4)"],
    ]
    add_table(slide, 0.62, 4.06, 12.10, 2.65, tc_headers, tc_rows, col_widths=[1.45, 2.35, 6.90, 1.40], header_bg=NAVY, font_size=9.8)

    add_footer(slide, 13, "Phase 4: Live Hybrid Demo & RTM Verification (D14–D15)")

    add_notes(
        slide,
        """[12:00 - 14:00 | Speaker: M6 — UX, Prototype & QA/RTM Lead]
Thank you, M5. I will now run our live Hybrid Demo—"MFI Loan in 3 Acts"—running on our FastAPI backend and Offline-First web client.
In Act 1, we switch to Offline Mode, capture borrower KYC, verify solidarity group quorum, compress a collateral photo to WebP under 500 kilobytes with a live SHA-256 hash, and hit "Replay Same Sync 10x"—proving zero duplicate bookings.
In Act 2, we hot-swap the ScoringStrategy, demonstrate a live HTTP 403 Segregation of Duties block when the Maker tries to self-approve, then switch to Checker to disburse and generate a dynamic amortization schedule.
In Act 3, we capture an offline repayment, run automated reconciliation, and trigger a simulated tamper attack on tbl_audit_logs—proving our SHA-256 hash chain catches it instantly. All ten test cases, TC-01 through TC-10, trace 100% in rtm/living_rtm.csv.""",
    )


def build_slide_14_app_peek(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(
        slide,
        "Prototype Peek View: Live Offline-First Operations Console",
        "Phase 4 (D15): Real FastAPI + SQLite 3NF application captures showing Act 1 Edge Sync & Act 2 SoD Control",
        "M6",
        "1:00",
    )

    add_diagram_box(
        slide,
        0.45,
        1.12,
        6.10,
        4.75,
        ["presentation/screenshots/app_01_field_edge_light.png"],
        "Act 1 Peek: Field Edge Origination, WebP <=500 KB + SHA-256 & Outbox",
        "Act 1: Field Edge Console",
        [
            "Offline KYC capture with 5/3 solidarity group quorum validation.",
            "HTML5 Canvas WebP compression (12.3 KB) + live SHA-256 digest.",
        ],
    )
    add_diagram_box(
        slide,
        6.78,
        1.12,
        6.10,
        4.75,
        ["presentation/screenshots/app_02_underwriting_sod_light.png"],
        "Act 2 Peek: Strategy Hot-Swap & Live HTTP 403 Maker-Checker SoD",
        "Act 2: Underwriting & SoD Workbench",
        [
            "Hot-swappable Strategy/Rules scoring without redeploy.",
            "Real HTTP 403 Forbidden block when Maker attempts Checker approval.",
        ],
    )

    add_card(
        slide,
        0.45,
        6.00,
        12.43,
        0.92,
        title="Verified Live Implementation Metrics (FastAPI + 12-Table 3NF SQLite + Editorial Web Client)",
        title_color=EMERALD,
        fill_color=LIGHT_EMERALD,
        accent_color=EMERALD,
        title_size=11.5,
    )
    add_textbox(
        slide,
        0.65,
        6.40,
        12.05,
        0.42,
        "10 / 10 pytest E2E Tests PASS  |  14 / 14 Living RTM Rows Verified  |  15 / 15 OpenAPI Endpoints Live  |  0 Duplicate Syncs on 10x Replay",
        font_size=10.5,
        bold=True,
        color=INK,
    )

    add_footer(slide, 14, "Phase 4: Prototype Peek View (D15)")
    add_notes(
        slide,
        """[13:00 - 14:00 | Speaker: M6 — UX, Prototype & QA/RTM Lead]
Slide 14 gives a direct peek into our running Phase 4 prototype.
On the left, Act 1 shows our Field Edge workspace: solidarity group quorum is validated at 5 of 3, a 980-kilobyte collateral photo is compressed to 12.3 kilobytes in WebP with a live SHA-256 digest, and the origination event is queued and synced idempotently.
On the right, Act 2 shows our Underwriting & Maker-Checker workbench, where a same-user approval attempt immediately triggers an HTTP 403 Segregation of Duties block—backed by 10 out of 10 passing pytest tests and 100% Living RTM coverage.
Let's close with our key impact summary.""",
    )


def build_slide_15(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    set_slide_bg(slide, NAVY)
    add_rect(slide, 0, 0, 13.333, 0.10, TERRACOTTA)

    add_pill(slide, 0.60, 0.35, 2.70, 0.34, "DEFENSE SUMMARY  |  14:30 TOTAL", SLATE, WHITE, font_size=10.5)
    add_pill(slide, 10.65, 0.35, 1.15, 0.36, "M6", TERRACOTTA, WHITE, font_size=11.5)
    add_pill(slide, 11.90, 0.35, 1.00, 0.36, "0:30", EMERALD, WHITE, font_size=11.5)

    add_textbox(slide, 0.60, 0.90, 12.1, 0.65, "Key Impact Takeaways & Q&A Handoff", font_size=30, bold=True, color=WHITE)
    add_textbox(slide, 0.60, 1.55, 12.1, 0.40, "Delivering resilient rural microfinance without sacrificing Central Bank compliance", font_size=14, color=RGBColor(0xCB, 0xD5, 0xE1))

    impacts = [
        ("80% Faster Approval", "10-day paper delay -> <48h digital SLA via offline SQLCipher edge capture & idempotent sync.", EMERALD),
        ("100% Scoring Consistency", "Version-pinned Strategy/Rules DTI eliminates branch drift & guarantees audit reproducibility.", TERRACOTTA),
        ("Zero Reconciliation Blind Spots", "Automated repayment matching replaces manual Friday branch reconciliation.", SLATE),
        ("Cryptographic Compliance", "Deferred Ed25519 Maker-Checker SoD + SHA-256 hash-chained audit_logs.", CRIMSON),
    ]
    for idx, (title, desc, color) in enumerate(impacts):
        col = idx % 2
        row = idx // 2
        x = 0.60 + col * 6.18
        y = 2.15 + row * 1.65
        add_card(slide, x, y, 5.95, 1.45, title=title, title_color=color, fill_color=STONE, border_color=BORDER, accent_color=color, title_size=14)
        add_textbox(slide, x + 0.20, y + 0.52, 5.55, 0.80, desc, font_size=11.5, color=INK)

    add_card(slide, 0.60, 5.60, 12.13, 1.15, title="Ready for 5-Minute Panel Q&A (Backup Slides 16–20 Available)", title_color=NAVY, fill_color=LIGHT_AMBER, accent_color=TERRACOTTA, title_size=13)
    add_textbox(
        slide,
        0.80,
        6.02,
        11.75,
        0.60,
        "Topics covered in Backup Deck: [S16] Idempotent Sync  •  [S17] Strategy Versioning  •  [S18] Deferred Offline SoD  •  [S19] WebP vs 3NF  •  [S20] 8-Week Gate Governance",
        font_size=11,
        bold=True,
        color=INK,
    )

    add_textbox(slide, 0.60, 7.05, 12.1, 0.30, "Thank You  |  14:30 Elapsed  |  Slide 15 / 20", font_size=10, color=RGBColor(0xCB, 0xD5, 0xE1), align=PP_ALIGN.RIGHT)

    add_notes(
        slide,
        """[14:00 - 14:30 | Speaker: M6 — UX, Prototype & QA/RTM Lead]
To summarize: our Topic Card 06 MFI architecture cuts rural loan approval turnaround by 80%—from 10 days to under 48 hours—eliminates branch DTI scoring drift through version-pinned Strategy rules, automates field repayment reconciliation, and enforces cryptographic Maker-Checker Segregation of Duties with a tamper-evident SHA-256 audit chain.
All 16 deliverables are complete and 100% traced in our Living RTM. We are right at 14 minutes and 30 seconds, and our team is ready for your questions.""",
    )


def build_backup_slide(prs, slide_num, q_badge, title, subtitle, question_text, left_title, left_bullets, right_title, right_bullets, notes_text):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_header(slide, title, subtitle, "BACKUP", q_badge, is_backup=True)

    # Question banner
    add_card(slide, 0.45, 1.12, 12.43, 0.92, title=f"Panel Question: {question_text}", title_color=NAVY, fill_color=LIGHT_AMBER, accent_color=TERRACOTTA, title_size=12.5)

    # Two-column defense answer
    add_card(slide, 0.45, 2.20, 6.08, 4.68, title=left_title, title_color=NAVY, fill_color=WHITE, accent_color=SLATE, title_size=13)
    add_bullets(slide, 0.65, 2.68, 5.70, 4.05, left_bullets, font_size=11.5, space_after=8)

    add_card(slide, 6.80, 2.20, 6.08, 4.68, title=right_title, title_color=EMERALD, fill_color=WHITE, accent_color=EMERALD, title_size=13)
    add_bullets(slide, 7.00, 2.68, 5.70, 4.05, right_bullets, font_size=11.5, space_after=8)

    add_footer(slide, slide_num, f"Q&A Backup Defense ({q_badge})")
    add_notes(slide, notes_text)


def build_all_backup_slides(prs):
    build_backup_slide(
        prs,
        16,
        "Q&A 1",
        "Backup Q1: Idempotent Sync on Flaky Rural 3G",
        "Defending FR-01 & NFR-03 (0 duplicate loans across 100x retry replay)",
        "\"How do you prevent duplicate loans when a field officer syncs twice on flaky rural 3G?\"",
        "Mechanism: Append-Only Outbox + UUID Keys",
        [
            ("Client UUID Idempotency-Key:", "Generated once at offline form creation and persisted in local SQLite/SQLCipher."),
            ("Append-Only Event Log:", "Mutations are immutable SyncEvent records, never mutable REST overwrites."),
            ("SHA-256 Payload Hash:", "Server verifies payload integrity and detects conflicting edits on the same key."),
        ],
        "Verification & Conflict Handling",
        [
            ("Server Deduplication:", "UNIQUE constraint on idempotency_key returns HTTP 200 cached result on retries."),
            ("TC-01 Proof:", "Live demo 'Replay Same Sync 10x' & pytest 100x replay test yield 0 duplicate loans."),
            ("Conflict Queue:", "True semantic conflicts route to Branch Underwriter queue (MTTR <= 15 min)."),
        ],
        "[Backup Q1 | Lead: M4 / M5]\nEvery offline action is written to an append-only event log with a client-generated UUID idempotency key and SHA-256 payload hash. Replaying the same sync batch 10 or 100 times returns the original result and produces exactly one loan record.",
    )

    build_backup_slide(
        prs,
        17,
        "Q&A 2",
        "Backup Q2: Strategy Pattern & Rule Versioning",
        "Defending FR-03 & CTRL-03 (100% score reproducibility for Central Bank audits)",
        "\"Why use the Strategy Pattern for credit scoring instead of hardcoding DTI rules?\"",
        "Architecture: ScoringStrategy Interface",
        [
            ("Decoupled Algorithms:", "StandardDTI, GroupGuaranteeDTI, and SeasonalCashFlowDTI implement one interface."),
            ("Zero Redeployment:", "Risk & Credit Committee hot-swaps active strategy via PUT /api/v1/mfi/strategies/active."),
            ("Edge Cache Sync:", "Mobile clients pull latest active ruleset version on every sync handshake."),
        ],
        "Regulatory Auditability",
        [
            ("Rule Version Pinning:", "tbl_credit_scores stores exact strategy_version_id alongside the DTI score."),
            ("Historical Replay:", "Central Bank auditors can verify why any historical loan passed or failed."),
            ("TC-03 Proof:", "Live demo swaps Strategy live and immediately changes underwriting DTI output."),
        ],
        "[Backup Q2 | Lead: M3 / M5]\nBranches previously scored DTI inconsistently. The Strategy/Rules pattern lets the Risk & Credit Committee swap or version scoring models centrally without redeploying the mobile app, while pinning the exact rule version ID on every loan for Central Bank audits.",
    )

    build_backup_slide(
        prs,
        18,
        "Q&A 3",
        "Backup Q3: Deferred Cryptographic Maker-Checker SoD",
        "Defending FR-04 & NFR-05 (0 SoD bypasses even with offline origination)",
        "\"How can Maker-Checker Segregation of Duties work if the Field Officer is offline?\"",
        "Offline Maker -> Online Checker",
        [
            ("Offline Maker Sign:", "Field Officer signs origination locally using their Ed25519 device key."),
            ("Non-Repudiation:", "X-Device-Signature binds borrower KYC, collateral hash, and officer ID."),
            ("Mandatory Online Gate:", "Loan enters PendingChecker; no offline client can self-transition to Disbursed."),
        ],
        "Enforcement & Verification",
        [
            ("Dual-Layer Guard:", "Both FastAPI dependency and DB constraint enforce maker_id != checker_id."),
            ("Fail-Closed HTTP 403:", "Attempting Checker approval as the same Maker returns HTTP 403 Forbidden."),
            ("TC-04 Proof:", "Demonstrated live in Act 2 and covered by negative security tests."),
        ],
        "[Backup Q3 | Lead: M5]\nWe use deferred cryptographic SoD: the Field Officer signs locally with their Ed25519 device key as Maker, and a separate Branch Underwriter or Risk Committee member co-signs online as Checker (maker_id != checker_id) before disbursement.",
    )

    build_backup_slide(
        prs,
        19,
        "Q&A 4",
        "Backup Q4: WebP Collateral Media vs. 3NF Integrity",
        "Defending NFR-04 & D8 (<= 500 KB payload while preserving 3NF/BCNF)",
        "\"How do you store collateral photos without bloating the 3NF relational database?\"",
        "Edge Compression & Object Storage",
        [
            ("HTML5 Canvas WebP:", "Client compresses geotagged collateral photos to WebP <= 500 KB before queuing."),
            ("Immutable Object Store:", "Binary media uploads to WORM-enabled object storage, never PostgreSQL."),
            ("3G Bandwidth Savings:", "80–90% smaller payloads compared to raw JPEG mobile camera uploads."),
        ],
        "3NF Relational Reference",
        [
            ("Metadata-Only Table:", "tbl_collateral_assets stores object_uri, mime_type, size_bytes, and sha256_hash."),
            ("Tamper Detection:", "Sync gateway verifies uploaded WebP bytes match the offline-computed SHA-256."),
            ("BCNF Clean:", "Zero large binary BLOBs in transactional tables; fast backups and queries."),
        ],
        "[Backup Q4 | Lead: M4]\nPhotos are compressed to WebP under 500 kilobytes on the edge and uploaded to immutable object storage; the 3NF tbl_collateral_assets table stores only the object URI, metadata, and SHA-256 integrity hash.",
    )

    build_backup_slide(
        prs,
        20,
        "Q&A 5",
        "Backup Q5: 8-Week Hybrid RUP + Agile Gate Governance",
        "Defending SDLC Methodology & 100% Living RTM Closure",
        "\"How did a 6-person team stay aligned over a compressed 8-week schedule?\"",
        "4 RUP Phase Gates + 8 Weekly Sprints",
        [
            ("Structured Gates:", "Inception (Wk 2), Elaboration (Wk 4), Construction (Wk 6), Transition (Wk 8)."),
            ("10-Min Weekly Protocol:", "Fixed 3-3-3-1 agenda: 3m RTM delta, 3m live artifact, 3m blockers, 1m DoR."),
            ("Scope Freeze:", "Strict MoSCoW prioritization with Must-Have freeze after Week 6."),
        ],
        "Living RTM Single Source of Truth",
        [
            ("Bidirectional Trace:", "SRS -> BPMN -> UML -> 3NF Table -> OpenAPI -> Security Control -> Test Case."),
            ("24-Hour Rule:", "Any SRS change updates rtm/living_rtm.csv within 24h; unlinked PRs blocked."),
            ("Automated Check:", "rtm/verify_rtm.py confirms 100% closure across FR-01..FR-07 & NFR-01..NFR-06."),
        ],
        "[Backup Q5 | Lead: M6]\nWe paired 4 RUP phase gates with 1-week Agile sprints and a mandatory 10-minute weekly gate review anchored by rtm/living_rtm.csv, ensuring every SRS requirement traced cleanly through BPMN, UML, ERD, and the live demo.",
    )


def apply_pptx_transitions_and_animations(prs):
    """Attach native PowerPoint <p:transition> and staggered <p:timing> animations."""
    push_slides = {2, 5, 7, 10, 13, 15}
    wipe_slides = {6, 8, 9, 12, 14}

    for slide_num, slide in enumerate(prs.slides, start=1):
        sld = slide._element
        for tag in ("p:transition", "p:timing"):
            el = sld.find(qn(tag))
            if el is not None:
                sld.remove(el)

        # 1. Native <p:transition>
        trans = etree.Element(f"{{{P_NS}}}transition")
        trans.set("spd", "med")
        if slide_num in push_slides:
            child = etree.SubElement(trans, f"{{{P_NS}}}push")
            child.set("dir", "l")
        elif slide_num in wipe_slides:
            child = etree.SubElement(trans, f"{{{P_NS}}}wipe")
            child.set("dir", "r")
        else:
            etree.SubElement(trans, f"{{{P_NS}}}fade")
        sld.append(trans)

        # 2. Pick up to 8 substantive content shapes (excluding header/footer/background)
        candidates = []
        for sh in slide.shapes:
            top_in = sh.top / 914400.0
            bot_in = (sh.top + sh.height) / 914400.0
            w_in = sh.width / 914400.0
            h_in = sh.height / 914400.0
            if top_in >= 0.95 and bot_in <= 7.00 and w_in < 13.0 and (w_in * h_in) >= 1.2:
                candidates.append((round(top_in, 1), round(sh.left / 914400.0, 1), -(w_in * h_in), sh))
        candidates.sort(key=lambda item: (item[0], item[1], item[2]))
        targets = [item[3] for item in candidates[:8]]

        # Fallback if a slide has only smaller shapes
        if not targets:
            targets = [
                sh for sh in slide.shapes
                if (sh.top / 914400.0) >= 0.95 and ((sh.top + sh.height) / 914400.0) <= 7.00
            ][:6]

        # 3. Schema-valid <p:timing> with staggered automatic fade-in
        timing = etree.Element(f"{{{P_NS}}}timing")
        tnLst = etree.SubElement(timing, f"{{{P_NS}}}tnLst")
        par_root = etree.SubElement(tnLst, f"{{{P_NS}}}par")
        ctn_root = etree.SubElement(par_root, f"{{{P_NS}}}cTn")
        ctn_root.set("id", "1")
        ctn_root.set("dur", "indefinite")
        ctn_root.set("restart", "never")
        ctn_root.set("nodeType", "tmRoot")

        child_root = etree.SubElement(ctn_root, f"{{{P_NS}}}childTnLst")
        seq = etree.SubElement(child_root, f"{{{P_NS}}}seq")
        seq.set("concurrent", "1")
        seq.set("nextAc", "seek")

        ctn_seq = etree.SubElement(seq, f"{{{P_NS}}}cTn")
        ctn_seq.set("id", "2")
        ctn_seq.set("dur", "indefinite")
        ctn_seq.set("nodeType", "mainSeq")
        seq_children = etree.SubElement(ctn_seq, f"{{{P_NS}}}childTnLst")

        par_grp = etree.SubElement(seq_children, f"{{{P_NS}}}par")
        ctn_grp = etree.SubElement(par_grp, f"{{{P_NS}}}cTn")
        ctn_grp.set("id", "3")
        ctn_grp.set("fill", "hold")
        st_grp = etree.SubElement(ctn_grp, f"{{{P_NS}}}stCondLst")
        cond_grp = etree.SubElement(st_grp, f"{{{P_NS}}}cond")
        cond_grp.set("delay", "0")
        grp_children = etree.SubElement(ctn_grp, f"{{{P_NS}}}childTnLst")

        next_id = 4
        for idx, sh in enumerate(targets):
            par_item = etree.SubElement(grp_children, f"{{{P_NS}}}par")
            ctn_item = etree.SubElement(par_item, f"{{{P_NS}}}cTn")
            ctn_item.set("id", str(next_id))
            next_id += 1
            ctn_item.set("fill", "hold")
            st_item = etree.SubElement(ctn_item, f"{{{P_NS}}}stCondLst")
            cond_item = etree.SubElement(st_item, f"{{{P_NS}}}cond")
            cond_item.set("delay", str(idx * 100))

            item_children = etree.SubElement(ctn_item, f"{{{P_NS}}}childTnLst")
            par_eff = etree.SubElement(item_children, f"{{{P_NS}}}par")
            ctn_eff = etree.SubElement(par_eff, f"{{{P_NS}}}cTn")
            ctn_eff.set("id", str(next_id))
            next_id += 1
            ctn_eff.set("presetID", "10")
            ctn_eff.set("presetClass", "entr")
            ctn_eff.set("presetSubtype", "0")
            ctn_eff.set("fill", "hold")
            ctn_eff.set("nodeType", "withEffect" if idx == 0 else "afterEffect")
            st_eff = etree.SubElement(ctn_eff, f"{{{P_NS}}}stCondLst")
            cond_eff = etree.SubElement(st_eff, f"{{{P_NS}}}cond")
            cond_eff.set("delay", "0")

            eff_children = etree.SubElement(ctn_eff, f"{{{P_NS}}}childTnLst")
            set_el = etree.SubElement(eff_children, f"{{{P_NS}}}set")
            cbhvr_set = etree.SubElement(set_el, f"{{{P_NS}}}cBhvr")
            ctn_set = etree.SubElement(cbhvr_set, f"{{{P_NS}}}cTn")
            ctn_set.set("id", str(next_id))
            next_id += 1
            ctn_set.set("dur", "1")
            ctn_set.set("fill", "hold")
            tgt_set = etree.SubElement(cbhvr_set, f"{{{P_NS}}}tgtEl")
            sp_set = etree.SubElement(tgt_set, f"{{{P_NS}}}spTgt")
            sp_set.set("spid", str(sh.shape_id))
            attr_lst = etree.SubElement(cbhvr_set, f"{{{P_NS}}}attrNameLst")
            attr_n = etree.SubElement(attr_lst, f"{{{P_NS}}}attrName")
            attr_n.text = "style.visibility"
            to_el = etree.SubElement(set_el, f"{{{P_NS}}}to")
            str_val = etree.SubElement(to_el, f"{{{P_NS}}}strVal")
            str_val.set("val", "visible")

            anim_eff = etree.SubElement(eff_children, f"{{{P_NS}}}animEffect")
            anim_eff.set("transition", "in")
            anim_eff.set("filter", "fade")
            cbhvr_eff = etree.SubElement(anim_eff, f"{{{P_NS}}}cBhvr")
            ctn_ae = etree.SubElement(cbhvr_eff, f"{{{P_NS}}}cTn")
            ctn_ae.set("id", str(next_id))
            next_id += 1
            ctn_ae.set("dur", "350")
            tgt_ae = etree.SubElement(cbhvr_eff, f"{{{P_NS}}}tgtEl")
            sp_ae = etree.SubElement(tgt_ae, f"{{{P_NS}}}spTgt")
            sp_ae.set("spid", str(sh.shape_id))

        prev_cond = etree.SubElement(seq, f"{{{P_NS}}}prevCondLst")
        pc = etree.SubElement(prev_cond, f"{{{P_NS}}}cond")
        pc.set("evt", "onPrev")
        pc.set("delay", "0")
        etree.SubElement(etree.SubElement(pc, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}sldTgt")

        next_cond = etree.SubElement(seq, f"{{{P_NS}}}nextCondLst")
        nc = etree.SubElement(next_cond, f"{{{P_NS}}}cond")
        nc.set("evt", "onNext")
        nc.set("delay", "0")
        etree.SubElement(etree.SubElement(nc, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}sldTgt")

        sld.append(timing)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    build_slide_01(prs)
    build_slide_02(prs)
    build_slide_03(prs)
    build_slide_04(prs)
    build_slide_05(prs)
    build_slide_06(prs)
    build_slide_07(prs)
    build_slide_08(prs)
    build_slide_09(prs)
    build_slide_10(prs)
    build_slide_11(prs)
    build_slide_12(prs)
    build_slide_13(prs)
    build_slide_14_app_peek(prs)
    build_slide_15(prs)
    build_all_backup_slides(prs)
    apply_pptx_transitions_and_animations(prs)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PATH))
    print(f"Generated {OUTPUT_PATH} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
