"""Build the Brand-New Nano Banana Edition Executive Defense Presentation
for Topic Card 06: Microfinance Loan System (MFI).

Generates `presentation/MFI_Topic6_NanoBanana_Edition.pptx` (20 slides:
15 main slides = 14:30 + 5 backup Q&A slides) featuring:
- 6 bespoke Nano Banana editorial visuals (`presentation/assets_nanobanana/`)
- Action-Title narrative headlines on every slide
- Crisp BPMN, UML, State-Machine, ERD & Cloud diagrams (`diagrams/rendered/`)
- Light-Mode Prototype Peek View (`presentation/screenshots/app_01..02*.png`)
- Native Microsoft PowerPoint <p:transition> and staggered <p:timing> entrance
  animations on every slide (ZERO artificial Prev/Next buttons, ZERO dark mode)
- Executive delivery coaching & handoff notes on all 20 slides
"""

from __future__ import annotations

from pathlib import Path
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
NB_DIR = SCRIPT_DIR / "assets_nanobanana"
DIAG_DIR = REPO_ROOT / "diagrams" / "rendered"
SHOT_DIR = SCRIPT_DIR / "screenshots"
OUTPUT_PATH = SCRIPT_DIR / "MFI_Topic6_NanoBanana_Edition.pptx"

# Editorial Inclusive-Finance + Executive Palette
NAVY = RGBColor(0x1B, 0x36, 0x5D)
FOREST = RGBColor(0x0F, 0x3D, 0x3E)
SLATE = RGBColor(0x2C, 0x52, 0x82)
STONE = RGBColor(0xF7, 0xF5, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SUBTLE = RGBColor(0xEF, 0xEC, 0xE4)
TERRACOTTA = RGBColor(0xC2, 0x6D, 0x1F)
EMERALD = RGBColor(0x04, 0x78, 0x57)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
INK = RGBColor(0x17, 0x21, 0x21)
MUTED = RGBColor(0x4A, 0x55, 0x68)
BORDER = RGBColor(0xD6, 0xD3, 0xCD)
LIGHT_NAVY = RGBColor(0xEB, 0xF1, 0xF8)
LIGHT_EMERALD = RGBColor(0xE6, 0xF4, 0xEF)
LIGHT_AMBER = RGBColor(0xFD, 0xF3, 0xE7)
LIGHT_CRIMSON = RGBColor(0xFC, 0xEA, 0xEA)

FONT = "Calibri"
TOTAL_SLIDES = 20
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"


# ---------------------------------------------------------------------------
# Visual Primitives
# ---------------------------------------------------------------------------
def set_bg(slide, color=STONE):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_c, border_c=None, border_pt=1.0, rounded=False):
    st = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(st, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        sh.adjustments[0] = 0.04
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_c
    if border_c is not None:
        sh.line.color.rgb = border_c
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh


def add_pill(slide, x, y, w, h, text, fill_c, text_c=WHITE, fs=10.5):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.5
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_c
    sh.line.fill.background()
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(6)
    tf.margin_top = tf.margin_bottom = Pt(1)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(fs)
    r.font.bold = True
    r.font.color.rgb = text_c
    return sh


def add_txt(slide, x, y, w, h, text, fs=11.5, bold=False, color=INK, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(fs)
    r.font.bold = bold
    r.font.color.rgb = color
    return tb


def add_bullets(slide, x, y, w, h, items, fs=10.8, color=INK, lead_color=NAVY, space_after=5):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Pt(4)
    tf.margin_top = tf.margin_bottom = Pt(2)
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.15
        b = p.add_run()
        b.text = "▪ "
        b.font.name = FONT
        b.font.size = Pt(fs)
        b.font.bold = True
        b.font.color.rgb = TERRACOTTA
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT
            r1.font.size = Pt(fs)
            r1.font.bold = True
            r1.font.color.rgb = lead_color
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = FONT
            r2.font.size = Pt(fs)
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = item
            r.font.name = FONT
            r.font.size = Pt(fs)
            r.font.color.rgb = color
    return tb


def add_card(slide, x, y, w, h, title, body=None, accent=NAVY, fill_c=WHITE, title_c=None):
    card = add_rect(slide, x, y, w, h, fill_c, BORDER, 1.0, rounded=True)
    add_rect(slide, x, y, w, 0.06, accent)
    add_txt(slide, x + 0.16, y + 0.11, w - 0.32, 0.30, title, fs=12.0, bold=True, color=title_c or accent)
    if isinstance(body, list):
        add_bullets(slide, x + 0.14, y + 0.42, w - 0.28, h - 0.48, body, fs=10.3, color=INK, lead_color=NAVY, space_after=4)
    elif isinstance(body, str):
        add_txt(slide, x + 0.16, y + 0.42, w - 0.32, h - 0.48, body, fs=10.5, color=INK)
    return card


def add_kpi(slide, x, y, w, h, value, label, sub, accent=NAVY, fill_c=WHITE):
    card = add_rect(slide, x, y, w, h, fill_c, BORDER, 1.0, rounded=True)
    add_rect(slide, x, y, 0.08, h, accent)
    add_txt(slide, x + 0.18, y + 0.08, w - 0.26, 0.40, value, fs=21, bold=True, color=accent)
    add_txt(slide, x + 0.18, y + 0.50, w - 0.26, 0.24, label, fs=10.8, bold=True, color=INK)
    add_txt(slide, x + 0.18, y + 0.74, w - 0.26, 0.24, sub, fs=9.2, color=MUTED)
    return card


def add_table(slide, x, y, w, h, headers, rows, col_widths, header_bg=NAVY, fs=9.8):
    tbl_sh = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_sh.table
    for i, cw in enumerate(col_widths):
        tbl.columns[i].width = Inches(cw)
    for ci, htxt in enumerate(headers):
        cell = tbl.cell(0, ci)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = cell.margin_right = Pt(6)
        cell.margin_top = cell.margin_bottom = Pt(3)
        p = cell.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = htxt
        r.font.name = FONT
        r.font.size = Pt(fs)
        r.font.bold = True
        r.font.color.rgb = WHITE
    for ri, row in enumerate(rows):
        bg = WHITE if ri % 2 == 0 else STONE
        for ci, val in enumerate(row):
            cell = tbl.cell(ri + 1, ci)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = cell.margin_right = Pt(6)
            cell.margin_top = cell.margin_bottom = Pt(2)
            p = cell.text_frame.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.name = FONT
            r.font.size = Pt(fs)
            r.font.bold = (ci == 0)
            r.font.color.rgb = NAVY if ci == 0 else INK
    return tbl_sh


def add_picture_fit(slide, img_path: Path, x, y, max_w, max_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(w), height=Inches(h))


def add_framed_visual(slide, img_path: Path, x, y, w, h, caption: str, accent=NAVY):
    frame = add_rect(slide, x, y, w, h, WHITE, BORDER, 1.1, rounded=True)
    add_picture_fit(slide, img_path, x + 0.08, y + 0.08, w - 0.16, h - 0.42)
    add_txt(slide, x + 0.10, y + h - 0.30, w - 0.20, 0.24, caption, fs=9.2, bold=True, color=accent, align=PP_ALIGN.CENTER)
    return frame


def add_header(slide, action_title, subtitle, speaker, time_pill, is_backup=False):
    set_bg(slide, STONE)
    add_rect(slide, 0, 0, 13.333, 0.88, NAVY)
    add_rect(slide, 0, 0.88, 13.333, 0.04, TERRACOTTA)
    add_txt(slide, 0.45, 0.08, 10.0, 0.42, action_title, fs=19.5, bold=True, color=WHITE)
    add_txt(slide, 0.45, 0.50, 10.0, 0.28, subtitle, fs=10.8, color=RGBColor(0xCB, 0xD5, 0xE1))
    add_pill(slide, 10.65, 0.24, 1.15, 0.38, speaker, SLATE if is_backup else TERRACOTTA, WHITE, fs=11)
    add_pill(slide, 11.90, 0.24, 1.00, 0.38, time_pill, SLATE if is_backup else EMERALD, WHITE, fs=11)


def add_footer(slide, slide_num, section_label):
    add_rect(slide, 0.45, 7.08, 12.433, 0.015, BORDER)
    add_txt(slide, 0.45, 7.12, 5.5, 0.28, "Topic Card 06: Offline-First Microfinance Loan System (MFI)", fs=9.5, color=MUTED)
    add_txt(slide, 5.5, 7.12, 4.5, 0.28, section_label, fs=9.5, color=SLATE, align=PP_ALIGN.CENTER)
    add_txt(slide, 11.2, 7.12, 1.68, 0.28, f"Slide {slide_num} / {TOTAL_SLIDES}", fs=9.5, bold=True, color=NAVY, align=PP_ALIGN.RIGHT)


def set_notes(slide, text: str):
    slide.notes_slide.notes_text_frame.text = text.strip()


# ---------------------------------------------------------------------------
# Native PowerPoint Transitions & Staggered Entrance Animations (No Buttons)
# ---------------------------------------------------------------------------
def apply_transitions_and_animations(prs):
    push_slides = {2, 5, 7, 10, 13, 15}
    wipe_slides = {6, 8, 9, 12, 14}
    cover_slides = {3, 11}

    for slide_num, slide in enumerate(prs.slides, start=1):
        sld = slide._element
        for tag in ("p:transition", "p:timing"):
            el = sld.find(qn(tag))
            if el is not None:
                sld.remove(el)

        trans = etree.Element(f"{{{P_NS}}}transition")
        trans.set("spd", "med")
        if slide_num in push_slides:
            c = etree.SubElement(trans, f"{{{P_NS}}}push")
            c.set("dir", "l")
        elif slide_num in wipe_slides:
            c = etree.SubElement(trans, f"{{{P_NS}}}wipe")
            c.set("dir", "r")
        elif slide_num in cover_slides:
            c = etree.SubElement(trans, f"{{{P_NS}}}cover")
            c.set("dir", "l")
        else:
            etree.SubElement(trans, f"{{{P_NS}}}fade")
        sld.append(trans)

        # Animate up to 8 primary content shapes per slide (never header/footer/full-bleed bg)
        candidates = []
        for sh in slide.shapes:
            top_in = sh.top / 914400.0
            bot_in = (sh.top + sh.height) / 914400.0
            w_in = sh.width / 914400.0
            h_in = sh.height / 914400.0
            is_full_bg = (w_in >= 13.0 and h_in >= 6.8)
            if not is_full_bg and top_in >= 0.95 and bot_in <= 7.00 and (w_in * h_in) >= 1.1:
                candidates.append((round(top_in, 1), round(sh.left / 914400.0, 1), -(w_in * h_in), sh))
        candidates.sort(key=lambda item: (item[0], item[1], item[2]))
        targets = [item[3] for item in candidates[:8]]

        if not targets:
            targets = [
                sh for sh in slide.shapes
                if (sh.top / 914400.0) >= 0.95 and ((sh.top + sh.height) / 914400.0) <= 7.00 and (sh.width / 914400.0) < 13.0
            ][:6]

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
        cond_grp = etree.SubElement(etree.SubElement(ctn_grp, f"{{{P_NS}}}stCondLst"), f"{{{P_NS}}}cond")
        cond_grp.set("delay", "0")
        grp_children = etree.SubElement(ctn_grp, f"{{{P_NS}}}childTnLst")

        next_id = 4
        for idx, sh in enumerate(targets):
            par_item = etree.SubElement(grp_children, f"{{{P_NS}}}par")
            ctn_item = etree.SubElement(par_item, f"{{{P_NS}}}cTn")
            ctn_item.set("id", str(next_id))
            next_id += 1
            ctn_item.set("fill", "hold")
            cond_item = etree.SubElement(etree.SubElement(ctn_item, f"{{{P_NS}}}stCondLst"), f"{{{P_NS}}}cond")
            cond_item.set("delay", str(idx * 100))

            par_eff = etree.SubElement(etree.SubElement(ctn_item, f"{{{P_NS}}}childTnLst"), f"{{{P_NS}}}par")
            ctn_eff = etree.SubElement(par_eff, f"{{{P_NS}}}cTn")
            ctn_eff.set("id", str(next_id))
            next_id += 1
            ctn_eff.set("presetID", "10")
            ctn_eff.set("presetClass", "entr")
            ctn_eff.set("presetSubtype", "0")
            ctn_eff.set("fill", "hold")
            ctn_eff.set("nodeType", "withEffect" if idx == 0 else "afterEffect")
            cond_eff = etree.SubElement(etree.SubElement(ctn_eff, f"{{{P_NS}}}stCondLst"), f"{{{P_NS}}}cond")
            cond_eff.set("delay", "0")

            eff_children = etree.SubElement(ctn_eff, f"{{{P_NS}}}childTnLst")
            set_el = etree.SubElement(eff_children, f"{{{P_NS}}}set")
            cb_set = etree.SubElement(set_el, f"{{{P_NS}}}cBhvr")
            ctn_set = etree.SubElement(cb_set, f"{{{P_NS}}}cTn")
            ctn_set.set("id", str(next_id))
            next_id += 1
            ctn_set.set("dur", "1")
            ctn_set.set("fill", "hold")
            sp_set = etree.SubElement(etree.SubElement(cb_set, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}spTgt")
            sp_set.set("spid", str(sh.shape_id))
            attr_n = etree.SubElement(etree.SubElement(cb_set, f"{{{P_NS}}}attrNameLst"), f"{{{P_NS}}}attrName")
            attr_n.text = "style.visibility"
            str_val = etree.SubElement(etree.SubElement(set_el, f"{{{P_NS}}}to"), f"{{{P_NS}}}strVal")
            str_val.set("val", "visible")

            anim_eff = etree.SubElement(eff_children, f"{{{P_NS}}}animEffect")
            anim_eff.set("transition", "in")
            anim_eff.set("filter", "fade")
            cb_eff = etree.SubElement(anim_eff, f"{{{P_NS}}}cBhvr")
            ctn_ae = etree.SubElement(cb_eff, f"{{{P_NS}}}cTn")
            ctn_ae.set("id", str(next_id))
            next_id += 1
            ctn_ae.set("dur", "350")
            sp_ae = etree.SubElement(etree.SubElement(cb_eff, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}spTgt")
            sp_ae.set("spid", str(sh.shape_id))

        pc = etree.SubElement(etree.SubElement(seq, f"{{{P_NS}}}prevCondLst"), f"{{{P_NS}}}cond")
        pc.set("evt", "onPrev")
        pc.set("delay", "0")
        etree.SubElement(etree.SubElement(pc, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}sldTgt")

        nc = etree.SubElement(etree.SubElement(seq, f"{{{P_NS}}}nextCondLst"), f"{{{P_NS}}}cond")
        nc.set("evt", "onNext")
        nc.set("delay", "0")
        etree.SubElement(etree.SubElement(nc, f"{{{P_NS}}}tgtEl"), f"{{{P_NS}}}sldTgt")

        sld.append(timing)


# ---------------------------------------------------------------------------
# Slide Builders (1–15 Main = 14:30, 16–20 Backup Q&A)
# ---------------------------------------------------------------------------
def build_slides(prs: Presentation):
    blank = prs.slide_layouts[6]

    # === SLIDE 1: FULL-BLEED EDITORIAL HERO COVER (0:30 | M1) ===
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)
    s1.shapes.add_picture(str(NB_DIR / "nb_01_hero_cover.png"), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    add_rect(s1, 0, 0, 13.333, 0.10, TERRACOTTA)
    add_pill(s1, 0.55, 0.35, 3.60, 0.34, "ADVANCED SAD  |  TOPIC CARD 06  |  PURE MFI", FOREST, WHITE, fs=10)
    add_pill(s1, 10.65, 0.35, 1.15, 0.36, "M1", TERRACOTTA, WHITE, fs=11)
    add_pill(s1, 11.90, 0.35, 1.00, 0.36, "0:30", EMERALD, WHITE, fs=11)

    add_txt(s1, 0.55, 0.88, 7.2, 1.15, "Offline-First Microfinance\nLoan System (MFI)", fs=36, bold=True, color=WHITE)
    add_txt(s1, 0.55, 2.08, 7.1, 0.65, "Cutting rural approval turnaround from 10 days to under 48 hours while enforcing Central Bank cryptographic compliance (Ch. 1–13).", fs=13.5, color=RGBColor(0xE2, 0xE8, 0xF0))

    # Compact 6-member ownership panel on lower left-center
    rows_s1 = [
        ["M1 · Lead Systems Analyst", "Ch. 1–3: Problem, Rich Picture, Stakeholders, SRS (D1–D3)", "S1–S4 (3:30)"],
        ["M2 · Process Architect", "Ch. 4: As-Is Bottlenecks & To-Be BPMN (D4)", "S5–S6 (2:30)"],
        ["M3 · UML & Behavioral Lead", "Ch. 5–6: Use Cases, UML Class & State-Machine (D5–D7)", "S7–S8 (1:30)"],
        ["M4 · Data & API Engineer", "Ch. 7 & 11: 12-Table 3NF ERD & OpenAPI (D8, D11)", "S9 (1:30)"],
        ["M5 · Security & Cloud Lead", "Ch. 9–13: Edge-Sync, GoF, STRIDE, Multi-AZ (D9–D13)", "S10–S12 (3:00)"],
        ["M6 · UX, QA & RTM Lead", "Phase 4: Living RTM, Live Demo & Peek View (D14–D16)", "S13–S15 (2:30)"],
    ]
    add_table(s1, 0.55, 4.18, 12.23, 2.65, ["Member & Role", "Chapter & Deliverable Ownership", "Slides (Budget)"], rows_s1, [2.75, 7.78, 1.70], header_bg=FOREST, fs=9.8)
    add_txt(s1, 0.55, 7.05, 12.23, 0.28, "Target Pacing: 14:30 Presentation + 0:30 Buffer  |  Slide 1 / 20", fs=10, color=WHITE, align=PP_ALIGN.RIGHT)
    set_notes(s1, "[0:00–0:30 | M1 — GESTURE: Stand beside title, sweep hand toward field officer visual]\nGood morning, panel. Look at the field officer on screen—every rural loan in our Topic Card 06 domain starts right there, miles from branch Wi-Fi. Over the next 14 minutes and 30 seconds, our six-person team will walk you from that rural bottleneck through Chapters 1 to 13 and show a live working prototype.")

    # === SLIDE 2: PAPER CAPTURE BOTTLENECK & ROOT CAUSES (1:00 | M1) ===
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "Paper Capture Costs 10 Days, 18% Risk Drift, and Blind Recon", "Ch. 1 (D1): Documentary evidence & Iceberg / 5 Whys root-cause cascade", "M1", "1:00")
    add_framed_visual(s2, NB_DIR / "nb_02_problem_bottleneck.png", 0.45, 1.12, 4.45, 3.65, "As-Is Field Reality: Paper Folders, Ledgers & Weekly Bundles", TERRACOTTA)
    add_kpi(s2, 0.45, 4.92, 4.45, 0.92, "10 Days → <48h", "Branch Re-Entry Bottleneck", "Paper forms queue 10 days before underwriting", CRIMSON)
    add_kpi(s2, 0.45, 5.95, 4.45, 0.92, "~18% Variance", "Branch DTI Scoring Drift", "Ad-hoc spreadsheets + 3–5d Friday cash recon lag", TERRACOTTA)

    add_card(s2, 5.10, 1.12, 7.78, 2.75, "Iceberg Model: From Visible Symptoms to Mental Models", [
        ("Events (Visible):", "10-day approval lag, misfiled collateral photos, Friday reconciliation errors."),
        ("Patterns:", "Month-end branch backlogs amplified by seasonal harvest loan spikes."),
        ("Systemic Structures:", "Paper-first intake with zero edge validation and no versioned DTI engine."),
        ("Mental Model:", "Treating field officers as paper couriers instead of auditable digital edge nodes."),
    ], accent=NAVY)
    add_card(s2, 5.10, 4.02, 7.78, 2.85, "5 Whys Root-Cause Chain", [
        ("Why 1:", "10-day delay exists because applications are re-typed manually at branches."),
        ("Why 2:", "Manual re-entry exists because field officers lack offline-capable digital tools."),
        ("Why 3:", "No offline tools exist because legacy IT assumed persistent 3G branch links."),
        ("Why 4:", "Connectivity was assumed because field ops and IT budgets were siloed."),
        ("Why 5 (Root):", "Incentives rewarded loan volume alone rather than end-to-end data integrity."),
    ], accent=SLATE)
    add_footer(s2, 2, "Phase 1: Problem & Root-Cause Analysis (D1)")
    set_notes(s2, "[0:30–1:30 | M1 — GESTURE: Point to paper ledger photo first, then KPIs]\nThis desk is what we are replacing: paper folders, rubber-banded receipts, and a 10-day transcription queue. Our Iceberg and 5 Whys analysis proved this isn't a staffing shortage—it's a structural gap caused by assuming constant 3G connectivity.")

    # === SLIDE 3: ECOSYSTEM RICH PICTURE & POWER-INTEREST MATRIX (1:00 | M1) ===
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "Six Card 06 Stakeholders Anchor Our Offline-to-Regulator Ecosystem", "Ch. 2 (D2): Bespoke Rich Picture topology mapped to stakeholder governance", "M1", "1:00")
    add_framed_visual(s3, NB_DIR / "nb_03_ecosystem_isometric.png", 0.45, 1.12, 7.45, 5.75, "Topic Card 06 Ecosystem: Borrowers → Field Edge → Branch → Treasury → Central Bank", FOREST)
    add_card(s3, 8.10, 1.12, 4.78, 2.78, "High-Power Governance Quadrants", [
        ("Risk & Credit Committee (High / High):", "Manage closely — publishes versioned Strategy/Rules DTI models."),
        ("Central Bank Regulators (High / Med):", "Keep satisfied — enforces SHA-256 hash-chained audit logs & 7-yr retention."),
    ], accent=CRIMSON)
    add_card(s3, 8.10, 4.05, 4.78, 2.82, "Operational & Inclusive Quadrants", [
        ("Field Officers, Underwriters, Treasury (Med / High):", "Collaborate — 14-day offline capture, Maker-Checker SoD & auto-recon."),
        ("Rural Borrowers (Low / High):", "Keep informed — transparent schedules & group guarantee consent."),
    ], accent=EMERALD)
    add_footer(s3, 3, "Phase 1: Rich Picture & Stakeholders (D1–D2)")
    set_notes(s3, "[1:30–2:30 | M1 — GESTURE: Trace left-to-right across the isometric illustration]\nOn the left, our Rich Picture traces the complete ecosystem: rural borrowers in solidarity circles, our field officer on motorbike with an offline tablet, the branch underwriting desk, Treasury vault, and Central Bank oversight. Every stakeholder sits in one of four Power-Interest quadrants.")

    # === SLIDE 4: IEEE SRS MOSCOW & NFR TARGETS (1:00 | M1) ===
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "Eight MoSCoW Requirements & Six Hard SLAs Lock Scope", "Ch. 3 (D3): Measurable offline endurance, idempotency, and audit targets", "M1", "1:00")
    fr_rows = [
        ["FR-01", "Offline KYC & encrypted local SQLCipher queue", "Must"],
        ["FR-02", "WebP collateral photo (<=500 KB) + SHA-256 hash", "Must"],
        ["FR-03", "Group guarantee linking & quorum >= 3 check", "Must"],
        ["FR-04", "Configurable Strategy/Rules DTI scoring", "Must"],
        ["FR-05", "Maker-Checker SoD (maker_id != checker_id)", "Should"],
        ["FR-06", "Dynamic amortization (flat, declining, seasonal)", "Must"],
        ["FR-07", "Offline repayment & automated reconciliation", "Must"],
        ["FR-08", "SHA-256 hash-chained regulatory audit export", "Must"],
    ]
    add_card(s4, 0.45, 1.12, 6.25, 5.75, "Functional Requirements (IEEE SRS)", accent=NAVY)
    add_table(s4, 0.62, 1.56, 5.90, 5.15, ["ID", "Requirement", "Priority"], fr_rows, [0.85, 4.15, 0.90], header_bg=NAVY, fs=9.8)

    nfr_rows = [
        ["NFR-01", "Offline Window", ">= 14 consecutive days full field ops"],
        ["NFR-02", "Idempotency", ">= 99.99% sync; 0 duplicates on 10x retry"],
        ["NFR-03", "Encryption", "SQLCipher AES-256 + TLS 1.3 + Ed25519"],
        ["NFR-04", "Audit Chain", "Append-only SHA-256; 100% tamper detect"],
        ["NFR-05", "Reliability", "MTBF >= 99.5% | MTTR <= 15 minutes"],
        ["NFR-06", "Concurrency", ">= 50 concurrent syncs (<2s p95)"],
    ]
    add_card(s4, 6.90, 1.12, 5.98, 5.75, "Measurable Non-Functional SLAs", accent=EMERALD)
    add_table(s4, 7.08, 1.56, 5.62, 3.85, ["ID", "Attribute", "Target Metric"], nfr_rows, [0.85, 1.45, 3.32], header_bg=EMERALD, fs=9.8)
    add_card(s4, 7.08, 5.55, 5.62, 1.15, "Traceability Commitment", "Every FR and NFR maps forward through BPMN, UML, 3NF SQL, OpenAPI, and pytest in rtm/living_rtm.csv.", accent=TERRACOTTA, fill_c=LIGHT_AMBER)
    add_footer(s4, 4, "Phase 1: IEEE SRS (D3)")
    set_notes(s4, "[2:30–3:30 | M1 — HANDOFF: Point to M2 on final sentence]\nOur IEEE SRS locks 8 functional requirements and 6 hard SLAs—including 14-day offline endurance and 99.99% idempotent sync. M2 will now demonstrate how our To-Be BPMN re-engineering eliminates the 10-day bottleneck.")

    # === SLIDE 5: AS-IS BPMN BOTTLENECKS (1:15 | M2) ===
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "As-Is BPMN Exposes Three Quantified Paper Bottlenecks", "Ch. 4 (D4): Red callouts pinpoint re-entry delay, DTI drift & Friday recon", "M2", "1:15")
    add_framed_visual(s5, DIAG_DIR / "fig2a_as_is_bpmn.png", 0.45, 1.12, 8.35, 5.75, "Figure 2a: As-Is Paper BPMN (Red = 10-Day Delay, 18% DTI Drift, 3–5d Recon Lag)", CRIMSON)
    add_framed_visual(s5, DIAG_DIR / "zoom_bpmn_bottleneck.png", 9.00, 1.12, 3.88, 3.05, "Zoom-In: Critical Red Bottleneck Cluster", CRIMSON)
    add_card(s5, 9.00, 4.32, 3.88, 2.55, "Quantified Failure Points", [
        ("10-Day Lag:", "Paper applications sit in branch transcription queues."),
        ("~18% Variance:", "Local spreadsheets diverge from Risk policy."),
        ("3–5d Recon:", "Friday-only manual cash matching hides arrears."),
    ], accent=CRIMSON)
    add_footer(s5, 5, "Phase 1: As-Is BPMN (D4)")
    set_notes(s5, "[3:30–4:45 | M2 — GESTURE: Tap the zoomed red callout on the right]\nThank you, M1. Using the Zoom-In Rule, the red boxes show exactly where the As-Is process stalls: a 10-day paper re-entry queue, 18% DTI scoring variance across branches, and a 3-to-5-day manual Friday reconciliation lag.")

    # === SLIDE 6: TO-BE AUTOMATED BPMN (1:15 | M2) ===
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "To-Be BPMN Cuts Turnaround 80% via Edge Sync & Gateways", "Ch. 4 (D4): 6 Card 06 swimlanes, XOR/AND gateways, 10-day timer & 3x retry boundary", "M2", "1:15")
    add_framed_visual(s6, DIAG_DIR / "fig2b_to_be_bpmn.png", 0.45, 1.12, 8.70, 5.75, "Figure 2b: To-Be Automated MFI BPMN (Green = Automated Sync, Rules & Recon)", EMERALD)
    add_kpi(s6, 9.35, 1.12, 3.53, 1.28, "10d → <48h", "Origination SLA", "SQLCipher edge + UUID sync", EMERALD)
    add_kpi(s6, 9.35, 2.55, 3.53, 1.28, "0% Drift", "Versioned DTI Rules", "XOR auto-approve vs. Committee", NAVY)
    add_kpi(s6, 9.35, 3.98, 3.53, 1.28, "Same-Day", "Auto-Reconciliation", "AND gateway closes matched batch", TERRACOTTA)
    add_card(s6, 9.35, 5.40, 3.53, 1.47, "Boundary Resilience", "10-day Timer escalates stale outbox; 3x Error Boundary routes failed sync to retry queue.", accent=SLATE)
    add_footer(s6, 6, "Phase 1: To-Be BPMN (D4)")
    set_notes(s6, "[4:45–6:00 | M2 — HANDOFF: Gesture toward M3]\nOur To-Be BPMN replaces manual re-entry with edge capture, an XOR gateway after Strategy scoring, an AND gateway for same-day reconciliation, and boundary timers. M3 will now show how our UML models formalize these entities.")

    # === SLIDE 7: UML CLASS & STRATEGY PATTERN (0:45 | M3) ===
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "UML Class Model Isolates Pluggable ScoringStrategy Rules", "Ch. 5–6 (D5–D6): Composition, aggregation & 4 dressed Extended Use Cases", "M3", "0:45")
    add_framed_visual(s7, DIAG_DIR / "fig3_uml_class.png", 0.45, 1.12, 8.65, 5.75, "Figure 3: Core Domain UML Class Diagram & ScoringStrategy Interface", NAVY)
    add_card(s7, 9.30, 1.12, 3.58, 2.75, "Structural Semantics (D6)", [
        ("Composition (1..*):", "`AmortizationSchedule` & `ApprovalLog` bound to `Loan` lifecycle."),
        ("Aggregation (0..*):", "`CollateralAsset` & `GroupGuarantee` outlive individual loans."),
    ], accent=NAVY)
    add_card(s7, 9.30, 4.05, 3.58, 2.82, "4 Extended Use Cases (D5)", [
        ("UC-01 / UC-02:", "Offline Origination & Idempotent Sync + Strategy DTI."),
        ("UC-03 / UC-04:", "Maker-Checker Disburse & Offline Repayment Auto-Recon."),
    ], accent=EMERALD)
    add_footer(s7, 7, "Phase 2: Use Cases & UML Class (D5–D6)")
    set_notes(s7, "[6:00–6:45 | M3]\nGrounded in four fully dressed Extended Use Cases (UC-01..UC-04), our UML Class Diagram uses composition for AmortizationSchedule and aggregation for CollateralAsset, while ScoringStrategy decouples three interchangeable DTI models.")

    # === SLIDE 8: LOAN STATE-MACHINE & SOD GUARD (0:45 | M3) ===
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "State-Machine Enforces maker_id != checker_id Before Approval", "Ch. 6 (D7): Behavioral lifecycle paired with Sequence SD-01 & Activity AD-01", "M3", "0:45")
    add_framed_visual(s8, DIAG_DIR / "fig5_loan_statemachine.png", 0.45, 1.12, 8.35, 5.75, "Figure 5: SM-01 Loan Lifecycle State-Machine with Maker-Checker SoD Guards", NAVY)
    add_framed_visual(s8, DIAG_DIR / "zoom_sod_state.png", 9.00, 1.12, 3.88, 3.00, "Zoom-In: HTTP 403 Same-User SoD Block", CRIMSON)
    add_card(s8, 9.00, 4.28, 3.88, 2.59, "Behavioral Suite Invariants", [
        ("SoD Guard:", "`PendingApproval -> Approved` blocks `maker_id == checker_id`."),
        ("SD-01 & AD-01:", "Sequence syncs UUID outbox; Activity auto-matches repayments."),
    ], accent=SLATE)
    add_footer(s8, 8, "Phase 2: Behavioral UML Suite (D7)")
    set_notes(s8, "[6:45–7:30 | M3 — HANDOFF: Gesture toward M4]\nOur State-Machine SM-01 makes Segregation of Duties non-bypassable on the PendingApproval-to-Approved transition. M4 will now show how our 3NF/BCNF database enforces these rules at the schema level.")

    # === SLIDE 9: 3NF/BCNF ERD ZOOM-IN (1:30 | M4) ===
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "12-Table 3NF/BCNF Schema Enforces Integrity in SQL", "Ch. 7 (D8): Isolating group guarantees, WebP hashes & dynamic schedules", "M4", "1:30")
    add_framed_visual(s9, DIAG_DIR / "zoom_erd_guarantees.png", 0.45, 1.12, 8.65, 5.75, "Figure 6 (Zoom-In): Core 3NF/BCNF Tables — Loans, Group Guarantees & Schedules", SLATE)
    add_card(s9, 9.30, 1.12, 3.58, 2.75, "3NF / BCNF Proof", [
        ("1NF–2NF:", "Borrowers, solidarity groups & loans separated cleanly."),
        ("3NF–BCNF:", "Scores pinned in `tbl_credit_scores`; media offloaded to S3."),
    ], accent=SLATE)
    add_card(s9, 9.30, 4.05, 3.58, 2.82, "Database-Level Constraints", [
        ("Idempotency:", "`UNIQUE(idempotency_key)` blocks duplicate syncs."),
        ("SoD & Audit:", "`CHECK(maker_id <> checker_id)` + append-only `tbl_audit_logs`."),
    ], accent=CRIMSON)
    add_footer(s9, 9, "Phase 2: 3NF/BCNF ERD & Data Dictionary (D8)")
    set_notes(s9, "[7:30–9:00 | M4 — HANDOFF: Gesture toward M5]\nThank you, M3. Zooming into the core of our 12-table 3NF/BCNF schema, every non-key attribute depends solely on its primary key, while UNIQUE idempotency keys and CHECK(maker_id <> checker_id) enforce invariants right inside the database. M5 will now defend our architecture and security.")

    # === SLIDE 10: ARCHITECTURE VISION & TRADE-OFFS (1:00 | M5) ===
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "Three-Tier Edge-Sync Architecture Balances Speed & Governance", "Ch. 9 (D9): Defending 'Why, Not Just What' across edge, server & object storage", "M5", "1:00")
    add_framed_visual(s10, NB_DIR / "nb_04_offline_sync_arch.png", 0.45, 1.12, 7.65, 5.75, "Architectural Concept: Encrypted Edge Tablet → Pulse Sync → Resilient Cloud Ledger", FOREST)
    add_card(s10, 8.30, 1.12, 4.58, 1.80, "Trade-Off 1: Append-Only Outbox vs. LWW", "UUID event logs preserve full auditability and 0-duplicate retries, unlike last-write-wins overwrites.", accent=NAVY)
    add_card(s10, 8.30, 3.08, 4.58, 1.80, "Trade-Off 2: Edge Pre-Qual vs. Server Final", "Edge DTI gives instant field feedback; server re-score pins Risk Committee policy version.", accent=EMERALD)
    add_card(s10, 8.30, 5.04, 4.58, 1.83, "Trade-Off 3: WebP + S3 vs. DB BLOBs", "Canvas WebP (<=500 KB) cuts 3G payload ~85% while keeping 3NF tables fast and lean.", accent=TERRACOTTA)
    add_footer(s10, 10, "Phase 3: System Architecture & Trade-Offs (D9)")
    set_notes(s10, "[9:00–10:00 | M5]\nThank you, M4. Our architecture makes three deliberate engineering trade-offs: append-only outbox over last-write-wins for regulatory replay, server-side authoritative scoring over pure edge trust, and S3 WebP offloading to keep relational tables lean.")

    # === SLIDE 11: GOF PATTERNS & OPENAPI 3.0.3 (1:00 | M5) ===
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "Four GoF Patterns Power 15 Contract-First OpenAPI Endpoints", "Ch. 10–11 (D10–D11): Real backend modules mapped to strict REST headers", "M5", "1:00")
    add_card(s11, 0.45, 1.12, 5.95, 5.75, "4 Gang-of-Four Patterns (D10)", [
        ("Strategy (`strategies.py`):", "Hot-swaps `StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI` via `PUT /strategies/active`."),
        ("Factory (`amortization.py`):", "Builds `flat`, `declining`, and `seasonal` schedules summing cleanly to principal + interest."),
        ("Observer (`audit.py`):", "Appends SHA-256 hash-chained `tbl_audit_logs` rows on every domain mutation."),
        ("Command / Outbox:", "Serializes offline mutations with `Idempotency-Key` + `X-Device-Signature`."),
    ], accent=NAVY)
    api_rows = [
        ["POST /sync/events", "Idempotent batch sync (UUID + SHA-256)"],
        ["PUT /strategies/active", "Hot-swap DTI Strategy & pin version"],
        ["POST /underwriting/score", "Authoritative DTI score via active Strategy"],
        ["POST /underwriting/approve", "Checker co-sign; 403 if maker == checker"],
        ["POST /loans/{id}/disburse", "Disburse + generate dynamic schedule"],
        ["POST /repayments/capture", "Capture repayment & auto-reconcile batch"],
        ["GET /audit/export", "Export & verify SHA-256 audit chain"],
    ]
    add_card(s11, 6.60, 1.12, 6.28, 5.75, "OpenAPI 3.0.3 Contract Surface (/api/v1/mfi/*)", accent=SLATE)
    add_table(s11, 6.78, 1.58, 5.92, 4.10, ["Endpoint", "Purpose & Guard"], api_rows, [2.45, 3.47], header_bg=SLATE, fs=9.6)
    add_card(s11, 6.78, 5.82, 5.92, 0.88, "Enforced Headers & Error Contracts", "X-User-Role | X-User-Id | Idempotency-Key | X-Device-Signature  (400/401/403/409/422/503)", accent=EMERALD, fill_c=LIGHT_EMERALD)
    add_footer(s11, 11, "Phase 3: GoF Patterns & OpenAPI (D10–D11)")
    set_notes(s11, "[10:00–11:00 | M5]\nEvery GoF pattern is implemented in production Python modules—Strategy, Factory, Observer, and Command-Outbox—exposed through 15 OpenAPI 3.0.3 endpoints with strict idempotency and RBAC headers.")

    # === SLIDE 12: CRYPTOGRAPHIC SECURITY & MULTI-AZ CLOUD (1:00 | M5) ===
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "Cryptographic SoD & Multi-AZ Cloud Deliver <5m RPO", "Ch. 12–13 (D12–D13): Dual-key Maker-Checker shield, SHA-256 chain & Patroni HA", "M5", "1:00")
    add_framed_visual(s12, NB_DIR / "nb_05_crypto_security.png", 0.45, 1.12, 4.45, 3.45, "Dual-Key Maker-Checker Shield & SHA-256 Hash Chain", NAVY)
    add_kpi(s12, 0.45, 4.72, 2.15, 1.00, "RPO < 5m", "Multi-AZ Postgres", "Sync streaming + WAL", NAVY)
    add_kpi(s12, 2.75, 4.72, 2.15, 1.00, "RTO < 30m", "Patroni Failover", "K8s HPA >= 70% CPU", EMERALD)
    add_card(s12, 0.45, 5.85, 4.45, 1.02, "STRIDE Zero-Trust Edge", "SQLCipher AES-256 + TLS 1.3 + Ed25519 device signing + 5-role RBAC.", accent=CRIMSON)
    add_framed_visual(s12, DIAG_DIR / "fig7_cloud_architecture.png", 5.10, 1.12, 7.78, 5.75, "Figure 7: Offline Edge → WAF/LB → Stateless K8s → Multi-AZ Postgres & S3", SLATE)
    add_footer(s12, 12, "Phase 3: Security & Cloud Topology (D12–D13)")
    set_notes(s12, "[11:00–12:00 | M5 — HANDOFF: Gesture toward M6]\nOur security model pairs a dual-key Maker-Checker shield with SHA-256 hash chaining across every audit row, deployed on a Multi-AZ PostgreSQL and Kubernetes topology with under 5-minute RPO. M6 will now present our live 3-Act demo and prototype peek.")

    # === SLIDE 13: LIVE 3-ACT DEMO & LIVING RTM (1:00 | M6) ===
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "Three-Act Live Demo Proves 100% Living RTM Closure", "Phase 4 (D14–D15): Every SRS requirement verified across TC-01..TC-10", "M6", "1:00")
    acts = [
        (0.45, "Act 1: Offline Field Edge", TERRACOTTA, [
            "Capture KYC & Group Quorum (5/3) offline.",
            "Compress WebP <=500 KB + SHA-256 digest.",
            "Replay Sync 10x → 0 duplicates (TC-01..03).",
        ]),
        (4.70, "Act 2: Strategy & SoD", SLATE, [
            "Hot-swap ScoringStrategy live (TC-04).",
            "Same-user Maker+Checker → HTTP 403 (TC-05).",
            "Checker co-signs → Dynamic Schedule (TC-06).",
        ]),
        (8.95, "Act 3: Auto-Recon & Audit", EMERALD, [
            "Capture offline repayment & Auto-Recon (TC-07).",
            "Verify SHA-256 chain intact across 66 rows.",
            "Simulate SQL Tamper → instant alert (TC-08..10).",
        ]),
    ]
    for x, t, c, bs in acts:
        add_card(s13, x, 1.12, 3.93, 2.30, t, bs, accent=c)
    tc_rows = [
        ["TC-01 / TC-02", "FR-01, FR-02, NFR-02", "10x sync replay -> 0 duplicates; tampered WebP SHA-256 -> HTTP 422", "PASS (Act 1)"],
        ["TC-03 / TC-04", "FR-03, FR-04", "Group quorum < 3 -> HTTP 422; live Strategy hot-swap pins version", "PASS (Act 1–2)"],
        ["TC-05 / TC-06", "FR-05, FR-06", "Same Maker+Checker -> HTTP 403 SoD; flat/declining/seasonal exact sum", "PASS (Act 2)"],
        ["TC-07 / TC-08", "FR-07, FR-08, NFR-04", "Offline repayment auto-reconciles; SQL tamper breaks SHA-256 verify", "PASS (Act 3)"],
        ["TC-09 / TC-10", "NFR-01, NFR-05, NFR-06", "50-event 14-day batch lossless; 50 concurrent ops + RBAC 403", "PASS (Gate 4)"],
    ]
    add_card(s13, 0.45, 3.58, 12.43, 3.30, "Automated Verification Matrix (pytest: 10/10 PASS | rtm/verify_rtm.py: 14/14 PASS)", accent=NAVY)
    add_table(s13, 0.62, 4.02, 12.10, 2.70, ["Test IDs", "RTM Requirements", "Verified Behavior (Real FastAPI + 3NF SQLite)", "Status"], tc_rows, [1.55, 2.35, 6.75, 1.45], header_bg=NAVY, fs=9.8)
    add_footer(s13, 13, "Phase 4: 3-Act Demo & Living RTM (D14–D15)")
    set_notes(s13, "[12:00–13:00 | M6]\nThank you, M5. Our live demo runs in three crisp acts—Offline Edge Sync, Strategy Hot-Swap & 403 SoD, and Auto-Recon & Tamper Detection—backed by 10 out of 10 passing pytest tests and 100% Living RTM traceability.")

    # === SLIDE 14: PROTOTYPE PEEK VIEW — LIGHT MODE LIVE CAPTURES (1:00 | M6) ===
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "Prototype Peek View: Live Offline-First Operations Console", "Phase 4 (D15): Real FastAPI + 3NF SQLite captures showing Act 1 Edge Sync & Act 2 SoD", "M6", "1:00")
    add_framed_visual(s14, SHOT_DIR / "app_01_field_edge_light.png", 0.45, 1.12, 6.10, 4.75, "Act 1 Peek: 5/3 Quorum, 12.3 KB WebP + SHA-256 & Append-Only Outbox", EMERALD)
    add_framed_visual(s14, SHOT_DIR / "app_02_underwriting_sod_light.png", 6.78, 1.12, 6.10, 4.75, "Act 2 Peek: Strategy Hot-Swap & Real HTTP 403 Maker-Checker Block", CRIMSON)
    add_card(s14, 0.45, 6.00, 12.43, 0.92, "Verified Live Implementation (FastAPI + 12-Table 3NF SQLite + Editorial Web Client)",
             "10 / 10 pytest E2E Tests PASS  |  14 / 14 Living RTM Rows Traced  |  15 / 15 OpenAPI Endpoints Live  |  0 Duplicate Syncs on 10x Replay",
             accent=EMERALD, fill_c=LIGHT_EMERALD)
    add_footer(s14, 14, "Phase 4: Prototype Peek View (D15)")
    set_notes(s14, "[13:00–14:00 | M6 — GESTURE: Point to WebP readout on left, then red 403 banner on right]\nHere is a direct peek into our running prototype. On the left, Act 1 compresses a 980-kilobyte collateral photo down to 12.3 kilobytes in WebP with a live SHA-256 hash and queues an idempotent event. On the right, Act 2 shows a real HTTP 403 Segregation of Duties block when the Maker attempts self-approval.")

    # === SLIDE 15: CLOSING IMPACT & Q&A HANDOFF (0:30 | M6) ===
    s15 = prs.slides.add_slide(blank)
    set_bg(s15, NAVY)
    s15.shapes.add_picture(str(NB_DIR / "nb_06_closing_impact.png"), Inches(0), Inches(0), width=Inches(13.333), height=Inches(7.5))
    add_rect(s15, 0, 0, 13.333, 0.10, TERRACOTTA)
    add_pill(s15, 0.55, 0.35, 2.95, 0.34, "DEFENSE SUMMARY  |  14:30 TOTAL", FOREST, WHITE, fs=10)
    add_pill(s15, 10.65, 0.35, 1.15, 0.36, "M6", TERRACOTTA, WHITE, fs=11)
    add_pill(s15, 11.90, 0.35, 1.00, 0.36, "0:30", EMERALD, WHITE, fs=11)

    add_txt(s15, 0.55, 0.88, 7.6, 0.72, "Faster Rural Credit.\nZero Compliance Compromise.", fs=32, bold=True, color=WHITE)
    impacts = [
        ("80% Faster Approval", "10-day paper delay → <48h digital SLA via offline SQLCipher edge sync.", EMERALD),
        ("100% DTI Consistency", "Version-pinned Strategy/Rules scoring eliminates branch drift.", TERRACOTTA),
        ("Same-Day Recon", "Automated repayment matching replaces manual Friday reconciliation.", SLATE),
        ("Cryptographic Audit", "Ed25519 Maker-Checker SoD + SHA-256 hash-chained audit_logs.", CRIMSON),
    ]
    for i, (it, idesc, ic) in enumerate(impacts):
        iy = 1.95 + i * 1.10
        add_card(s15, 0.55, iy, 6.85, 0.96, it, idesc, accent=ic, fill_c=STONE)

    add_card(s15, 0.55, 6.38, 12.23, 0.55, "Panel Q&A Ready (Backup Slides S16–S20): [S16] Idempotent Sync  •  [S17] Strategy Versioning  •  [S18] Deferred SoD  •  [S19] WebP vs 3NF  •  [S20] 8-Wk Gates", accent=TERRACOTTA, fill_c=LIGHT_AMBER)
    add_txt(s15, 0.55, 7.05, 12.23, 0.28, "Thank You  |  14:30 Elapsed  |  Slide 15 / 20", fs=10, color=WHITE, align=PP_ALIGN.RIGHT)
    set_notes(s15, "[14:00–14:30 | M6 — GESTURE: Step forward for panel Q&A]\nTo close: we cut rural approval turnaround by 80%, eliminated branch DTI drift, automated daily reconciliation, and proved every control with 10 passing E2E tests and 100% Living RTM traceability. We are right at 14:30 and ready for your questions.")

    # === SLIDES 16–20: 5 BACKUP Q&A SLIDES ===
    backups = [
        (16, "Q&A 1", "Backup Q1: Idempotent Sync on Flaky Rural 3G", "Defending FR-01 & NFR-02 (0 duplicate loans across 10x/100x retry replay)",
         "\"How do you prevent duplicate loans when a field officer syncs twice on flaky rural 3G?\"",
         "Append-Only Outbox + UUID Keys",
         [("Client UUID Keys:", "Generated once offline and persisted in SQLCipher outbox."),
          ("Append-Only Events:", "Immutable SyncEvent payloads, never mutable overwrites."),
          ("SHA-256 Digest:", "Detects conflicting edits on the same key (HTTP 409).")],
         "Verification & Conflict Queue",
         [("Server Deduplication:", "UNIQUE idempotency_key returns cached HTTP 200 on retry."),
          ("TC-01 Proof:", "10x replay test & pytest yield 0 duplicate loans."),
          ("MTTR <= 15m:", "Semantic conflicts route to Underwriter queue.")],
         "[Backup Q1 | Lead: M4 / M5]\nEvery offline mutation carries a client UUID idempotency key and SHA-256 payload digest; replaying 10x produces zero duplicates."),
        (17, "Q&A 2", "Backup Q2: Strategy Pattern & Rule Versioning", "Defending FR-04 & CTRL-03 (100% score reproducibility for Central Bank audits)",
         "\"Why use the Strategy Pattern for credit scoring instead of hardcoding DTI rules?\"",
         "ScoringStrategy Interface",
         [("Decoupled Rules:", "StandardDTI, GroupGuaranteeDTI, SeasonalCashFlowDTI."),
          ("Zero Redeploy:", "Committee hot-swaps active strategy via PUT /strategies/active."),
          ("Edge Sync:", "Tablets pull active ruleset version on sync handshake.")],
         "Regulatory Auditability",
         [("Version Pinning:", "tbl_credit_scores pins exact rule_version per score."),
          ("Historical Replay:", "Auditors can reproduce any historical approval verdict."),
          ("TC-04 Proof:", "Automated test swaps strategies live with distinct DTI output.")],
         "[Backup Q2 | Lead: M3 / M5]\nStrategy/Rules lets Risk & Credit Committee swap scoring models centrally without redeploying mobile clients while pinning exact rule_version IDs."),
        (18, "Q&A 3", "Backup Q3: Deferred Cryptographic Maker-Checker SoD", "Defending FR-05 & NFR-03 (0 SoD bypasses even with offline origination)",
         "\"How can Maker-Checker Segregation of Duties work if the Field Officer is offline?\"",
         "Offline Maker → Online Checker",
         [("Offline Maker Sign:", "Field Officer signs origination with device Ed25519 key."),
          ("Non-Repudiation:", "X-Device-Signature binds KYC, collateral hash & officer ID."),
          ("Online Gate:", "No offline client can self-transition to Active/Disbursed.")],
         "Dual-Layer Enforcement",
         [("API + SQL Guard:", "FastAPI RBAC and DB CHECK(maker_id <> checker_id)."),
          ("Fail-Closed 403:", "Same-user approval returns HTTP 403 Forbidden."),
          ("TC-05 Proof:", "Verified in pytest and shown live in Act 2 Peek View.")],
         "[Backup Q3 | Lead: M5]\nOffline Field Officers act as cryptographic Makers; a distinct Underwriter/Committee Checker must co-sign online before disbursement."),
        (19, "Q&A 4", "Backup Q4: WebP Collateral Media vs. 3NF Integrity", "Defending FR-02 & D8 (<= 500 KB payload while preserving 3NF/BCNF)",
         "\"How do you store collateral photos without bloating the 3NF relational database?\"",
         "Edge Compression & Object Store",
         [("Canvas WebP:", "Compresses camera JPEGs to WebP <= 500 KB (~30%+ smaller)."),
          ("S3 Object Storage:", "Binary media stored in encrypted WORM S3 buckets."),
          ("3G Efficiency:", "Saves rural bandwidth during batch synchronization.")],
         "3NF Relational Reference",
         [("Metadata Only:", "tbl_collateral_assets stores webp_uri + sha256_hash."),
          ("Tamper Check:", "Server rejects mismatched hashes with HTTP 422 (TC-02)."),
          ("BCNF Clean:", "Zero large binary BLOBs in transactional tables.")],
         "[Backup Q4 | Lead: M4]\nPhotos are compressed to WebP <=500 KB on the edge and stored in S3; 3NF tables store only the URI and SHA-256 integrity hash."),
        (20, "Q&A 5", "Backup Q5: 8-Week Hybrid RUP + Agile Gate Governance", "Defending SDLC Methodology & 100% Living RTM Closure",
         "\"How did a 6-person team stay aligned over a compressed 8-week schedule?\"",
         "4 RUP Gates + 8 Weekly Sprints",
         [("Phase Gates:", "Inception (Wk2), Elaboration (Wk4), Construction (Wk6), Transition (Wk8)."),
          ("3-3-3-1 Weekly Gate:", "3m RTM delta, 3m live artifact, 3m blockers, 1m next DoR."),
          ("Scope Freeze:", "MoSCoW Must-Haves frozen after Week 6.")],
         "Living RTM Single Source",
         [("Bidirectional Trace:", "SRS -> BPMN -> UML -> 3NF -> OpenAPI -> Security -> Test."),
          ("24-Hour Rule:", "SRS edits update rtm/living_rtm.csv within 24 hours."),
          ("CI Verification:", "rtm/verify_rtm.py confirms 14/14 rows & 15/15 ops.")],
         "[Backup Q5 | Lead: M6]\nPairing 4 RUP phase gates with 1-week sprints and weekly 10-minute RTM gate reviews kept all 6 specialists aligned."),
    ]
    for snum, qb, qt, qsub, qtxt, lt, lb, rt, rb, qn_txt in backups:
        sb = prs.slides.add_slide(blank)
        add_header(sb, qt, qsub, "BACKUP", qb, is_backup=True)
        add_card(sb, 0.45, 1.12, 12.43, 0.90, f"Panel Question: {qtxt}", accent=TERRACOTTA, fill_c=LIGHT_AMBER, title_c=NAVY)
        add_card(sb, 0.45, 2.18, 6.08, 4.70, lt, lb, accent=SLATE)
        add_card(sb, 6.80, 2.18, 6.08, 4.70, rt, rb, accent=EMERALD)
        add_footer(sb, snum, f"Q&A Backup Defense ({qb})")
        set_notes(sb, qn_txt)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    build_slides(prs)
    apply_transitions_and_animations(prs)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUTPUT_PATH))
    print(f"Generated {OUTPUT_PATH} ({len(prs.slides)} slides, {OUTPUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
