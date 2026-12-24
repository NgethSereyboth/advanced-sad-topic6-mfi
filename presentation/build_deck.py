"""Build the 20-slide Up-Styled, Animated & Interactive Executive Defense PPTX
for Topic Card 06: Microfinance Loan System (MFI).

Generates `presentation/MFI_Topic6_Executive_Defense.pptx` (20 slides:
15 main slides = 14:30 + 5 backup Q&A slides) with:
- Interactive Navigation Dock on every slide (Home, 6 Section Jump Pills,
  Prev/Next buttons, proportional Progress Bar)
- Real PowerPoint OOXML <p:transition> on every slide
- Real staggered OOXML <p:timing> entrance animations on content shapes
- Embedded 240-DPI architecture/UML/BPMN/ERD diagrams + live retina Light & Dark
  Mode Playwright app screenshots inside browser frames
- Full speaker notes & speaker handoffs embedded on all 20 slides
"""

from __future__ import annotations

from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
DIAG_DIR = REPO_ROOT / "diagrams" / "rendered"
SHOT_DIR = SCRIPT_DIR / "screenshots"
OUTPUT_PATH = SCRIPT_DIR / "MFI_Topic6_Executive_Defense.pptx"

# Editorial Inclusive-Finance + Boardroom Palette
HERO_BG = RGBColor(0x0B, 0x1F, 0x2A)       # Deep Forest-Navy Hero
DARK_BG = RGBColor(0x0B, 0x14, 0x15)       # Midnight Forest Dark Showcase
DARK_CARD = RGBColor(0x11, 0x1F, 0x21)
DARK_BORDER = RGBColor(0x25, 0x3A, 0x3D)
STONE = RGBColor(0xF7, 0xF5, 0xF0)         # Warm Stone Light Canvas
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
SUBTLE = RGBColor(0xEF, 0xEC, 0xE4)
NAVY = RGBColor(0x0F, 0x3D, 0x3E)          # Deep Forest-Teal
TEAL_BRIGHT = RGBColor(0x2F, 0xA8, 0x9F)
SLATE = RGBColor(0x2C, 0x52, 0x82)
TERRACOTTA = RGBColor(0xC2, 0x6D, 0x1F)
AMBER_LIGHT = RGBColor(0xFD, 0xF3, 0xE7)
EMERALD = RGBColor(0x04, 0x78, 0x57)
EMERALD_LIGHT = RGBColor(0xE6, 0xF4, 0xEF)
CRIMSON = RGBColor(0xB9, 0x1C, 0x1C)
CRIMSON_LIGHT = RGBColor(0xFC, 0xEA, 0xEA)
INK = RGBColor(0x17, 0x21, 0x21)
INK_LIGHT = RGBColor(0xED, 0xF2, 0xF1)
MUTED = RGBColor(0x58, 0x66, 0x66)
MUTED_LIGHT = RGBColor(0x9A, 0xC5, 0xC3)
BORDER = RGBColor(0xD8, 0xD3, 0xC8)

FONT = "Calibri"
TOTAL_SLIDES = 20

P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ---------------------------------------------------------------------------
# Shape & Styling Primitives
# ---------------------------------------------------------------------------
def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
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


def add_pill(slide, x, y, w, h, text, fill_c, text_c=WHITE, fs=10.5, border_c=None):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.adjustments[0] = 0.45
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_c
    if border_c is not None:
        sh.line.color.rgb = border_c
        sh.line.width = Pt(0.9)
    else:
        sh.line.fill.background()
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Pt(5)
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


def add_txt(slide, x, y, w, h, text, fs=11, bold=False, color=INK, align=PP_ALIGN.LEFT):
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


def add_bullets(slide, x, y, w, h, items, fs=10.8, color=INK, lead_color=NAVY, space_after=4):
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


def add_card(slide, x, y, w, h, title, body, accent=NAVY, dark=False):
    bg = DARK_CARD if dark else WHITE
    bd = DARK_BORDER if dark else BORDER
    tc = INK_LIGHT if dark else INK
    lc = TEAL_BRIGHT if dark else NAVY
    card = add_rect(slide, x, y, w, h, bg, bd, 1.0, rounded=True)
    add_rect(slide, x, y, w, 0.06, accent)
    add_txt(slide, x + 0.14, y + 0.10, w - 0.28, 0.28, title, fs=11.5, bold=True, color=accent if not dark else TEAL_BRIGHT)
    if isinstance(body, list):
        add_bullets(slide, x + 0.12, y + 0.38, w - 0.24, h - 0.44, body, fs=10.0, color=tc, lead_color=lc, space_after=3)
    else:
        add_txt(slide, x + 0.14, y + 0.38, w - 0.28, h - 0.44, body, fs=10.2, color=tc)
    return card


def add_kpi_card(slide, x, y, w, h, value, label, sub, accent=NAVY, dark=False):
    bg = DARK_CARD if dark else WHITE
    bd = DARK_BORDER if dark else BORDER
    sc = MUTED_LIGHT if dark else MUTED
    card = add_rect(slide, x, y, w, h, bg, bd, 1.0, rounded=True)
    add_rect(slide, x, y, 0.07, h, accent)
    add_txt(slide, x + 0.16, y + 0.08, w - 0.24, 0.38, value, fs=20, bold=True, color=accent)
    add_txt(slide, x + 0.16, y + 0.48, w - 0.24, 0.24, label, fs=10.5, bold=True, color=INK_LIGHT if dark else INK)
    add_txt(slide, x + 0.16, y + 0.72, w - 0.24, 0.24, sub, fs=9.0, color=sc)
    return card


def add_picture_fit(slide, img_path: Path, x, y, max_w, max_h):
    from PIL import Image
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    px = x + (max_w - w) / 2
    py = y + (max_h - h) / 2
    return slide.shapes.add_picture(str(img_path), Inches(px), Inches(py), width=Inches(w), height=Inches(h))


def add_browser_frame(slide, img_path: Path, x, y, w, h, url_text, dark=False):
    bg = DARK_CARD if dark else WHITE
    bar = RGBColor(0x17, 0x29, 0x2C) if dark else SUBTLE
    bd = DARK_BORDER if dark else BORDER
    uc = MUTED_LIGHT if dark else MUTED
    frame = add_rect(slide, x, y, w, h, bg, bd, 1.2, rounded=True)
    add_rect(slide, x, y, w, 0.28, bar, bd, 0.8)
    for i, dot_c in enumerate((CRIMSON, TERRACOTTA, EMERALD)):
        dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.12 + i * 0.15), Inches(y + 0.09), Inches(0.09), Inches(0.09))
        dot.fill.solid()
        dot.fill.fore_color.rgb = dot_c
        dot.line.fill.background()
    add_txt(slide, x + 0.62, y + 0.04, w - 0.74, 0.20, url_text, fs=8.5, color=uc)
    if img_path.exists():
        add_picture_fit(slide, img_path, x + 0.06, y + 0.31, w - 0.12, h - 0.37)
    else:
        add_txt(slide, x + 0.2, y + h / 2 - 0.2, w - 0.4, 0.4, f"Missing screenshot: {img_path.name}", fs=10, color=CRIMSON, align=PP_ALIGN.CENTER)
    return frame


def add_header(slide, title, subtitle, speaker, time_budget, section_tag, dark=False):
    bg = HERO_BG if dark else NAVY
    add_rect(slide, 0, 0, 13.333, 0.88, bg)
    add_rect(slide, 0, 0.88, 13.333, 0.04, TERRACOTTA)
    add_txt(slide, 0.45, 0.08, 9.2, 0.42, title, fs=20, bold=True, color=WHITE)
    add_txt(slide, 0.45, 0.50, 9.2, 0.28, subtitle, fs=10.5, color=MUTED_LIGHT)
    add_pill(slide, 9.75, 0.24, 1.15, 0.34, section_tag, SLATE, WHITE, fs=9.5)
    add_pill(slide, 11.00, 0.24, 0.90, 0.34, speaker, TERRACOTTA, WHITE, fs=9.5)
    add_pill(slide, 12.00, 0.24, 0.92, 0.34, time_budget, EMERALD, WHITE, fs=9.5)


def set_notes(slide, text: str):
    ns = slide.notes_slide
    tf = ns.notes_text_frame
    tf.text = text


# ---------------------------------------------------------------------------
# Hyperlinks, Transitions & Staggered OOXML Entrance Animations
# ---------------------------------------------------------------------------
def wire_hlink_action(shape, action_str: str):
    """Add an OOXML ppaction://hlinkshowjump hyperlink click on a shape."""
    cNvPr = shape._element.find(".//" + qn("p:cNvPr"))
    if cNvPr is None:
        return
    for old in cNvPr.findall(qn("a:hlinkClick")):
        cNvPr.remove(old)
    hlink = etree.SubElement(cNvPr, qn("a:hlinkClick"))
    hlink.set(qn("r:id"), "")
    hlink.set("action", action_str)


def wire_hlink_slide(src_slide, shape, target_slide):
    """Add a schema-valid slide-to-slide hyperlink relationship on a shape."""
    rId = src_slide.part.relate_to(target_slide.part, RT.SLIDE)
    cNvPr = shape._element.find(".//" + qn("p:cNvPr"))
    if cNvPr is None:
        return
    for old in cNvPr.findall(qn("a:hlinkClick")):
        cNvPr.remove(old)
    hlink = etree.SubElement(cNvPr, qn("a:hlinkClick"))
    hlink.set(qn("r:id"), rId)
    hlink.set("action", "ppaction://hlinkslide")


def attach_transition_and_timing(slide, trans_kind: str, anim_shapes: list):
    """Insert <p:transition> and staggered <p:timing> in strict OOXML child order."""
    sld = slide._element
    for tag in ("p:transition", "p:timing"):
        el = sld.find(qn(tag))
        if el is not None:
            sld.remove(el)

    # 1. <p:transition>
    trans = etree.Element(f"{{{P_NS}}}transition")
    trans.set("spd", "med")
    if trans_kind == "push":
        child = etree.SubElement(trans, f"{{{P_NS}}}push")
        child.set("dir", "l")
    elif trans_kind == "wipe":
        child = etree.SubElement(trans, f"{{{P_NS}}}wipe")
        child.set("dir", "r")
    else:
        etree.SubElement(trans, f"{{{P_NS}}}fade")
    sld.append(trans)

    # 2. <p:timing> with staggered entrance animations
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

    # Single automatic click group so animations play smoothly on slide entry
    par_grp = etree.SubElement(seq_children, f"{{{P_NS}}}par")
    ctn_grp = etree.SubElement(par_grp, f"{{{P_NS}}}cTn")
    ctn_grp.set("id", "3")
    ctn_grp.set("fill", "hold")
    st_grp = etree.SubElement(ctn_grp, f"{{{P_NS}}}stCondLst")
    cond_grp = etree.SubElement(st_grp, f"{{{P_NS}}}cond")
    cond_grp.set("delay", "0")
    grp_children = etree.SubElement(ctn_grp, f"{{{P_NS}}}childTnLst")

    next_id = 4
    seen_spids = set()
    valid_shapes = []
    for sh in anim_shapes:
        if sh is not None and sh.shape_id not in seen_spids:
            seen_spids.add(sh.shape_id)
            valid_shapes.append(sh)

    for idx, sh in enumerate(valid_shapes):
        delay_ms = str(idx * 120)
        par_item = etree.SubElement(grp_children, f"{{{P_NS}}}par")
        ctn_item = etree.SubElement(par_item, f"{{{P_NS}}}cTn")
        ctn_item.set("id", str(next_id))
        next_id += 1
        ctn_item.set("fill", "hold")
        st_item = etree.SubElement(ctn_item, f"{{{P_NS}}}stCondLst")
        cond_item = etree.SubElement(st_item, f"{{{P_NS}}}cond")
        cond_item.set("delay", delay_ms)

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

    # Next/Prev click condition lists on mainSeq
    prev_cond = etree.SubElement(seq, f"{{{P_NS}}}prevCondLst")
    pc = etree.SubElement(prev_cond, f"{{{P_NS}}}cond")
    pc.set("evt", "onPrev")
    pc.set("delay", "0")
    ptgt = etree.SubElement(pc, f"{{{P_NS}}}tgtEl")
    etree.SubElement(ptgt, f"{{{P_NS}}}sldTgt")

    next_cond = etree.SubElement(seq, f"{{{P_NS}}}nextCondLst")
    nc = etree.SubElement(next_cond, f"{{{P_NS}}}cond")
    nc.set("evt", "onNext")
    nc.set("delay", "0")
    ntgt = etree.SubElement(nc, f"{{{P_NS}}}tgtEl")
    etree.SubElement(ntgt, f"{{{P_NS}}}sldTgt")

    sld.append(timing)


def add_nav_dock(slide, slide_idx: int, all_slides: list, active_sec: str, dark: bool = False):
    """Build sleek interactive bottom Navigation Dock with working slide jump links."""
    dock_bg = RGBColor(0x0E, 0x1A, 0x1C) if dark else RGBColor(0xED, 0xE9, 0xDF)
    dock_bd = DARK_BORDER if dark else BORDER
    pill_idle = DARK_CARD if dark else WHITE
    pill_ink = INK_LIGHT if dark else INK
    add_rect(slide, 0, 7.04, 13.333, 0.42, dock_bg, dock_bd, 0.6)

    # Proportional Progress Bar at very bottom
    add_rect(slide, 0, 7.45, 13.333, 0.05, dock_bd)
    add_rect(slide, 0, 7.45, 13.333 * (slide_idx / TOTAL_SLIDES), 0.05, TERRACOTTA)

    # Home button
    home_btn = add_pill(slide, 0.28, 7.10, 0.48, 0.29, "⌂", NAVY, WHITE, fs=11, border_c=dock_bd)
    wire_hlink_action(home_btn, "ppaction://hlinkshowjump?jump=firstslide")

    # 6 clickable section jump pills (target 1-based slide indices)
    sections = [
        ("Problem", 2),
        ("BPMN", 5),
        ("UML/ERD", 7),
        ("Arch/Sec", 10),
        ("Live App", 13),
        ("Q&A", 15),
    ]
    sx = 0.88
    for label, target_num in sections:
        is_active = label == active_sec
        fc = TEAL_BRIGHT if (is_active and dark) else (NAVY if is_active else pill_idle)
        tc = DARK_BG if (is_active and dark) else (WHITE if is_active else pill_ink)
        btn = add_pill(slide, sx, 7.10, 1.05, 0.29, label, fc, tc, fs=9.2, border_c=None if is_active else dock_bd)
        wire_hlink_slide(slide, btn, all_slides[target_num - 1])
        sx += 1.13

    # Slide counter
    add_txt(slide, 8.20, 7.12, 2.30, 0.24, f"Slide {slide_idx} / {TOTAL_SLIDES}  |  Card 06 MFI", fs=9.0,
            color=MUTED_LIGHT if dark else MUTED, align=PP_ALIGN.CENTER)

    # Prev / Next buttons
    prev_btn = add_pill(slide, 10.75, 7.10, 1.05, 0.29, "◀ Prev", pill_idle, pill_ink, fs=9.5, border_c=dock_bd)
    wire_hlink_action(prev_btn, "ppaction://hlinkshowjump?jump=previousslide")

    next_c = TEAL_BRIGHT if dark else TERRACOTTA
    next_tc = DARK_BG if dark else WHITE
    next_btn = add_pill(slide, 11.92, 7.10, 1.12, 0.29, "Next ▶", next_c, next_tc, fs=9.5)
    wire_hlink_action(next_btn, "ppaction://hlinkshowjump?jump=nextslide")


# ---------------------------------------------------------------------------
# Main Deck Builder
# ---------------------------------------------------------------------------
def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    slides_meta = []  # (slide, trans_kind, anim_shapes, active_sec, dark)

    def new_slide(trans_kind="fade", active_sec="Problem", dark=False):
        sl = prs.slides.add_slide(blank)
        set_bg(sl, DARK_BG if dark else STONE)
        anims = []
        slides_meta.append((sl, trans_kind, anims, active_sec, dark))
        return sl, anims

    # === SLIDE 1: HERO COVER (0:30, M1) ===
    s1, a1 = new_slide("fade", "Problem", dark=True)
    set_bg(s1, HERO_BG)
    add_rect(s1, 0, 0, 13.333, 0.10, TERRACOTTA)
    add_pill(s1, 0.6, 0.45, 3.85, 0.34, "ADVANCED SAD  |  TOPIC CARD 06  |  DELIVERABLE 16", SLATE, WHITE, fs=9.5)
    add_txt(s1, 0.6, 0.95, 11.8, 0.72, "Microfinance Loan System (MFI)", fs=36, bold=True, color=WHITE)
    add_txt(s1, 0.6, 1.68, 11.8, 0.48, "Inclusive Finance, Offline-First Field Operations & Auditable Strategy Underwriting (Ch. 1–13)", fs=15.5, color=MUTED_LIGHT)

    # KPI Teaser Strip
    a1.append(add_kpi_card(s1, 0.6, 2.35, 3.8, 1.05, "10d → <24h", "Approval Cycle Time", "Eliminates manual branch paper re-entry", TEAL_BRIGHT, dark=True))
    a1.append(add_kpi_card(s1, 4.75, 2.35, 3.8, 1.05, "18% → 0%", "Branch DTI Scoring Drift", "Versioned GoF Strategy/Rules engine", EMERALD, dark=True))
    a1.append(add_kpi_card(s1, 8.9, 2.35, 3.8, 1.05, "10 / 10 PASS", "Verified Live Prototype", "14-day offline sync + SHA-256 audit chain", TERRACOTTA, dark=True))

    # 6-Member Team Grid
    roles = [
        ("M1 · Lead Systems Analyst", "Ch. 1–3: Problem, Iceberg, SRS"),
        ("M2 · Process Architect", "Ch. 4: As-Is & To-Be BPMN"),
        ("M3 · UML & Behavioral Lead", "Ch. 5–6: Use Cases, Class, State"),
        ("M4 · Data & API Engineer", "Ch. 7 & 11: 3NF ERD & OpenAPI"),
        ("M5 · Security & Cloud Lead", "Ch. 9–13: GoF, STRIDE, Multi-AZ"),
        ("M6 · UX, QA & RTM Lead", "Phase 4: Live App, Dark Mode, Deck"),
    ]
    for i, (r_title, r_sub) in enumerate(roles):
        cx = 0.6 + (i % 3) * 4.15
        cy = 3.68 + (i // 3) * 1.12
        a1.append(add_card(s1, cx, cy, 3.85, 0.95, r_title, r_sub, accent=TEAL_BRIGHT, dark=True))

    start_btn = add_pill(s1, 9.65, 6.15, 3.05, 0.52, "Start Presentation ▶", TERRACOTTA, WHITE, fs=13)
    wire_hlink_action(start_btn, "ppaction://hlinkshowjump?jump=nextslide")
    a1.append(start_btn)
    set_notes(s1, "[0:00–0:30 | M1] Welcome to our Topic Card 06 Microfinance Loan System defense. I'm M1, Lead Systems Analyst, presenting alongside M2 through M6. Over the next 14:30 we'll trace how our offline-first architecture solves rural MFI bottlenecks from Chapters 1 through 13 and demonstrate our live Dark-Mode-enabled prototype.")

    # === SLIDE 2: PAIN POINTS & ROOT CAUSE (1:00, M1) ===
    s2, a2 = new_slide("push", "Problem")
    add_header(s2, "Problem Context & Root-Cause Cascade", "Why paper field capture breaks rural microfinance turnaround and risk consistency", "M1", "1:00", "Ch. 1")
    a2.append(add_kpi_card(s2, 0.5, 1.15, 3.9, 1.08, "10 Days", "Manual Re-Entry Delay", "Paper forms & collateral photos queue at branches", CRIMSON))
    a2.append(add_kpi_card(s2, 4.7, 1.15, 3.9, 1.08, "~18% Drift", "Inconsistent DTI Scoring", "Branch spreadsheets diverge from Risk policy", TERRACOTTA))
    a2.append(add_kpi_card(s2, 8.9, 1.15, 3.9, 1.08, "3–5 Days", "Weekly Manual Recon Lag", "Cash receipts reconciled manually each Friday", SLATE))
    a2.append(add_card(s2, 0.5, 2.45, 6.0, 4.35, "Iceberg Model Analysis (Symptoms → Structures)", [
        ("Events:", "10-day approval lag, misfiled collateral photos, Friday recon mismatches."),
        ("Patterns:", "Month-end branch backlogs amplified by seasonal agricultural cycles."),
        ("Structures:", "Zero offline digital capture; no centralized versioned DTI rules engine."),
        ("Mental Models:", "Treating branch servers as the sole source of truth and field staff as couriers."),
    ], accent=NAVY))
    a2.append(add_card(s2, 6.8, 2.45, 6.0, 4.35, "5 Whys Root-Cause Chain", [
        ("Why 1:", "10-day delay exists because officers capture applications on paper."),
        ("Why 2:", "No offline digital tools exist because legacy systems assumed constant 3G."),
        ("Why 3:", "Connectivity was assumed because field ops and IT budgets were siloed."),
        ("Why 4:", "Silos persisted due to volume-only KPIs ignoring data-quality metrics."),
        ("Why 5 (Root):", "Governance treated field staff as couriers rather than auditable digital edge nodes."),
    ], accent=TERRACOTTA))
    set_notes(s2, "[0:30–1:30 | M1] Three quantified failures define the As-Is MFI: a 10-day branch re-entry delay, ~18% DTI scoring variance across branches, and a 3-to-5-day weekly manual reconciliation lag. Our Iceberg and 5 Whys analysis traced this to treating field officers as paper couriers instead of cryptographically auditable edge nodes.")

    # === SLIDE 3: RICH PICTURE & POWER-INTEREST MATRIX (1:00, M1) ===
    s3, a3 = new_slide("fade", "Problem")
    add_header(s3, "Rich Picture & Stakeholder Power-Interest Matrix", "Aligning all 6 Topic Card 06 stakeholders around inclusive finance & compliance", "M1", "1:00", "Ch. 2")
    a3.append(add_card(s3, 0.5, 1.15, 5.4, 5.65, "Rich Picture Ecosystem (6 Card 06 Actors)", [
        ("Rural Borrowers:", "Apply via offline tablet; join solidarity groups (quorum >= 3) for joint guarantee."),
        ("Field Credit Officers:", "Capture KYC, WebP collateral (<=500 KB + SHA-256), and offline repayments."),
        ("Branch Underwriters:", "Review grey-zone loans; enforce Maker-Checker Segregation of Duties."),
        ("Risk & Credit Committee:", "Publish versioned Strategy/Rules DTI models; adjudicate escalations."),
        ("Finance / Treasury:", "Disburse approved loans; monitor automated daily reconciliation batches."),
        ("Central Bank Regulators:", "Audit immutable SHA-256 hash-chained ledgers & 7-year retention."),
    ], accent=NAVY))
    a3.append(add_card(s3, 6.2, 1.15, 3.2, 2.7, "HIGH POWER / HIGH INTEREST", [
        ("Risk & Credit Committee:", "Manage closely — owns DTI strategy versions & gate sign-offs."),
    ], accent=CRIMSON))
    a3.append(add_card(s3, 9.6, 1.15, 3.2, 2.7, "HIGH POWER / MED INTEREST", [
        ("Central Bank Regulators:", "Keep satisfied — 100% hash-chained audit trail & 7-yr retention."),
    ], accent=TERRACOTTA))
    a3.append(add_card(s3, 6.2, 4.10, 3.2, 2.7, "MED POWER / HIGH INTEREST", [
        ("Field Officers, Underwriters, Treasury:", "Collaborate closely — offline UX, SoD & auto-recon."),
    ], accent=EMERALD))
    a3.append(add_card(s3, 9.6, 4.10, 3.2, 2.7, "LOW POWER / HIGH INTEREST", [
        ("Rural Borrowers:", "Keep informed — transparent schedules & group consent receipts."),
    ], accent=SLATE))
    set_notes(s3, "[1:30–2:30 | M1] Every modeling choice maps to these 6 Card 06 stakeholders. Risk & Credit Committee sits in Manage Closely for DTI policy; Central Bank Regulators require tamper-evident auditability; and Field Officers drive our 14-day offline-first design.")

    # === SLIDE 4: MOSCOW SRS & NFR TARGETS (1:00, M1) ===
    s4, a4 = new_slide("fade", "Problem")
    add_header(s4, "Prioritized IEEE SRS (MoSCoW & Measurable NFRs)", "Testable functional scope and hard operational SLAs for 14-day rural offline ops", "M1", "1:00", "Ch. 3")
    a4.append(add_card(s4, 0.5, 1.15, 6.1, 5.65, "Functional Requirements (FR-01 to FR-08)", [
        ("FR-01 [Must]:", "Offline KYC intake & encrypted local SQLCipher queue."),
        ("FR-02 [Must]:", "WebP collateral photo compression (<=500 KB) + SHA-256 hash."),
        ("FR-03 [Must]:", "Solidarity group guarantee linking & quorum >= 3 enforcement."),
        ("FR-04 [Must]:", "Configurable Strategy/Rules DTI scoring (edge + authoritative sync)."),
        ("FR-05 [Should]:", "Threshold routing + Maker-Checker SoD (`maker_id != checker_id`)."),
        ("FR-06 [Must]:", "Dynamic amortization factory (flat, declining, seasonal)."),
        ("FR-07 [Must]:", "Offline field repayment capture & automated branch reconciliation."),
        ("FR-08 [Must]:", "SHA-256 hash-chained audit trail CSV/JSON regulatory export."),
    ], accent=NAVY))
    a4.append(add_card(s4, 6.85, 1.15, 5.95, 5.65, "Non-Functional Requirements (NFR-01 to NFR-06)", [
        ("NFR-01 (Offline Window):", ">= 14 consecutive days full field operation without 3G/4G."),
        ("NFR-02 (Idempotency):", ">= 99.99% sync reliability; 0 duplicates across 10x retries."),
        ("NFR-03 (Encryption):", "SQLCipher AES-256 at rest; TLS 1.3 + Ed25519 device signing."),
        ("NFR-04 (Audit Chain):", "Append-only `prev_hash` SHA-256 chain; 100% tamper detection."),
        ("NFR-05 (Availability):", "MTBF >= 99.5% uptime; sync/fault MTTR <= 15 minutes."),
        ("NFR-06 (Concurrency):", ">= 50 concurrent field officers with < 2s p95 response."),
    ], accent=EMERALD))
    set_notes(s4, "[2:30–3:30 | M1] Our IEEE SRS locks 8 MoSCoW functional requirements and 6 measurable NFRs, including 14-day offline endurance and 99.99% idempotent sync. Now M2 will show how our To-Be BPMN re-engineering eliminates the 10-day bottleneck.")

    # === SLIDE 5: AS-IS BPMN BOTTLENECKS (1:15, M2) ===
    s5, a5 = new_slide("push", "BPMN")
    add_header(s5, "Process Re-Engineering: As-Is Bottlenecks", "Quantifying where paper handoffs, DTI variance, and Friday recon break down", "M2", "1:15", "Ch. 4")
    p5 = add_rect(s5, 0.5, 1.12, 8.35, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s5, DIAG_DIR / "fig2a_as_is_bpmn.png", 0.56, 1.18, 8.23, 5.56)
    a5.append(p5)
    a5.append(add_card(s5, 9.05, 1.12, 3.8, 2.55, "Zoom-In: Critical Red Bottlenecks", [
        ("Bottleneck 1:", "10-day manual paper transcription queue at branch."),
        ("Bottleneck 2:", "~18% DTI variance from local spreadsheets."),
        ("Bottleneck 3:", "3–5 day end-of-week manual cash reconciliation."),
    ], accent=CRIMSON))
    z5 = add_rect(s5, 9.05, 3.82, 3.8, 2.98, WHITE, CRIMSON, 1.2, rounded=True)
    add_picture_fit(s5, DIAG_DIR / "zoom_bpmn_bottleneck.png", 9.10, 3.88, 3.70, 2.86)
    a5.append(z5)
    set_notes(s5, "[3:30–4:45 | M2] Looking at the As-Is BPMN, the three red boxes highlight where paper handoffs stall: 10-day branch data re-entry, 18% DTI variance, and Friday-only manual cash reconciliation. Let's look at the To-Be automation.")

    # === SLIDE 6: TO-BE AUTOMATED BPMN (1:15, M2) ===
    s6, a6 = new_slide("wipe", "BPMN")
    add_header(s6, "Process Re-Engineering: To-Be Automated BPMN", "6 Card 06 swimlanes, green XOR/AND gateways, 10-day timer & 3x retry boundary", "M2", "1:15", "Ch. 4")
    p6 = add_rect(s6, 0.5, 1.12, 8.7, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s6, DIAG_DIR / "fig2b_to_be_bpmn.png", 0.56, 1.18, 8.58, 5.56)
    a6.append(p6)
    a6.append(add_kpi_card(s6, 9.4, 1.12, 3.45, 1.25, "10d → <24h", "Origination Cycle", "Instant edge DTI + async sync", EMERALD))
    a6.append(add_kpi_card(s6, 9.4, 2.55, 3.45, 1.25, "0% Drift", "Versioned DTI Rules", "XOR auto-approve vs. Committee", NAVY))
    a6.append(add_kpi_card(s6, 9.4, 3.98, 3.45, 1.25, "Same-Day", "Auto-Reconciliation", "AND gateway closes matched batch", TERRACOTTA))
    a6.append(add_card(s6, 9.4, 5.40, 3.45, 1.40, "Boundary Resilience", "10-Day Timer escalates stale outbox; 3x Error Boundary routes failed sync to retry queue.", accent=SLATE))
    set_notes(s6, "[4:45–6:00 | M2] Our To-Be BPMN replaces manual transcription with SQLCipher edge capture, an XOR gateway after Strategy DTI scoring, an AND gateway for same-day reconciliation, and timer/error boundary events. Now M3 will walk through the UML domain and behavioral models.")

    # === SLIDE 7: UML CLASS & STRATEGY PATTERN (1:00, M3) ===
    s7, a7 = new_slide("push", "UML/ERD")
    add_header(s7, "Structural Modeling: UML Class & Strategy Pattern", "Composition, aggregation, and pluggable ScoringStrategy across domain entities", "M3", "1:00", "Ch. 6")
    p7 = add_rect(s7, 0.5, 1.12, 8.65, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s7, DIAG_DIR / "fig3_uml_class.png", 0.56, 1.18, 8.53, 5.56)
    a7.append(p7)
    a7.append(add_card(s7, 9.35, 1.12, 3.5, 2.75, "Structural Relationships", [
        ("Composition (1..*):", "`AmortizationSchedule` & `ApprovalLog` lifecycle-bound to `Loan`."),
        ("Aggregation (0..*):", "`CollateralAsset` & `GroupGuarantee` survive loan closure."),
    ], accent=NAVY))
    a7.append(add_card(s7, 9.35, 4.05, 3.5, 2.75, "GoF ScoringStrategy", [
        ("Interface:", "`calculateDTI(borrower, group, collateral)`."),
        ("3 Concrete Rules:", "`StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI`."),
    ], accent=EMERALD))
    set_notes(s7, "[6:00–7:00 | M3] In our UML Class Diagram, Loan composes AmortizationSchedule and ApprovalLog, while aggregating CollateralAsset and GroupGuarantee. The ScoringStrategy interface decouples DTI scoring into three hot-swappable strategies.")

    # === SLIDE 8: STATE-MACHINE & SOD GUARD (1:00, M3) ===
    s8, a8 = new_slide("wipe", "UML/ERD")
    add_header(s8, "Behavioral Modeling: Loan State-Machine & SoD Guard", "Cryptographic state transitions from offline Draft through Active and Closed/Defaulted", "M3", "1:00", "Ch. 6")
    p8 = add_rect(s8, 0.5, 1.12, 8.35, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s8, DIAG_DIR / "fig5_loan_statemachine.png", 0.56, 1.18, 8.23, 5.56)
    a8.append(p8)
    z8 = add_rect(s8, 9.05, 1.12, 3.8, 2.95, WHITE, CRIMSON, 1.2, rounded=True)
    add_picture_fit(s8, DIAG_DIR / "zoom_sod_state.png", 9.10, 1.18, 3.70, 2.83)
    a8.append(z8)
    a8.append(add_card(s8, 9.05, 4.22, 3.8, 2.58, "State-Machine Invariants", [
        ("Guard:", "`PendingApproval → Approved` requires `maker_id != checker_id`."),
        ("Self-Loop:", "Every synced repayment auto-reconciles `Active` balances."),
        ("Audit:", "Observer appends SHA-256 event on every transition."),
    ], accent=NAVY))
    set_notes(s8, "[7:00–8:00 | M3] Our Loan State-Machine enforces Segregation of Duties directly on the PendingApproval-to-Approved guard: same-user approvals fail with HTTP 403. Now M4 will show how our 3NF/BCNF database schema enforces these invariants.")

    # === SLIDE 9: 3NF/BCNF ERD ZOOM-IN (1:00, M4) ===
    s9, a9 = new_slide("wipe", "UML/ERD")
    add_header(s9, "Data Engineering: 3NF/BCNF Core ERD (Zoom-In)", "12 normalized tables isolating group guarantees, collateral hashes, and schedules", "M4", "1:00", "Ch. 7")
    p9 = add_rect(s9, 0.5, 1.12, 8.65, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s9, DIAG_DIR / "zoom_erd_guarantees.png", 0.56, 1.18, 8.53, 5.56)
    a9.append(p9)
    a9.append(add_card(s9, 9.35, 1.12, 3.5, 2.75, "Why 3NF / BCNF Matters", [
        ("1NF–2NF:", "Borrowers, groups & loan terms separated; zero partial keys."),
        ("3NF–BCNF:", "Scores pinned in `tbl_credit_scores`; WebP photos offloaded to S3."),
    ], accent=SLATE))
    a9.append(add_card(s9, 9.35, 4.05, 3.5, 2.75, "DB-Level Hardening", [
        ("Constraints:", "`UNIQUE(idempotency_key)` + `CHECK(maker_id <> checker_id)`."),
        ("Audit Ledger:", "Standalone `tbl_audit_logs` (`prev_hash`, `event_hash`)."),
    ], accent=CRIMSON))
    set_notes(s9, "[8:00–9:00 | M4] Following the Zoom-In Rule, here is the core cluster of our 12-table 3NF/BCNF ERD. Notice how UNIQUE idempotency keys and CHECK(maker_id <> checker_id) enforce business invariants right in SQLite/PostgreSQL. Now M5 will cover Architecture, Patterns, Security, and Cloud.")

    # === SLIDE 10: ENTERPRISE ARCHITECTURE & TRADE-OFFS (1:00, M5) ===
    s10, a10 = new_slide("push", "Arch/Sec")
    add_header(s10, "Enterprise Architecture & Engineering Trade-Offs", "Defending 'Why, Not Just What' for offline edge caching and Multi-AZ cloud", "M5", "1:00", "Ch. 9")
    p10 = add_rect(s10, 0.5, 1.12, 8.35, 5.68, WHITE, BORDER, 1.0, rounded=True)
    add_picture_fit(s10, DIAG_DIR / "fig7_cloud_architecture.png", 0.56, 1.18, 8.23, 5.56)
    a10.append(p10)
    a10.append(add_card(s10, 9.05, 1.12, 3.8, 1.78, "Why Edge Event-Log Sync?", "Append-only SQLCipher outbox + UUID keys prevent duplicate loans across flaky 2G/3G retries.", accent=NAVY))
    a10.append(add_card(s10, 9.05, 3.07, 3.8, 1.78, "Why Server-Side Final Score?", "Edge pre-qual gives instant UX, while server re-score enforces Risk Committee policy & audit.", accent=EMERALD))
    a10.append(add_card(s10, 9.05, 5.02, 3.8, 1.78, "Why WebP + S3 Object Store?", "WebP cuts mobile payload ~30% (<=500 KB); 3NF DB stores only S3 URI + SHA-256 digest.", accent=TERRACOTTA))
    set_notes(s10, "[9:00–10:00 | M5] Rather than just listing boxes, every boundary is an intentional trade-off: append-only outbox over last-write-wins for auditability, server-side authoritative re-score for compliance, and WebP S3 offloading to keep our 3NF database lean.")

    # === SLIDE 11: GOF PATTERNS & OPENAPI 3.0.3 (1:00, M5) ===
    s11, a11 = new_slide("fade", "Arch/Sec")
    add_header(s11, "GoF Design Patterns & OpenAPI 3.0.3 Contracts", "4 Gang-of-Four patterns backed by 15 contract-first REST endpoints", "M5", "1:00", "Ch. 10–11")
    a11.append(add_card(s11, 0.5, 1.15, 6.0, 2.7, "Strategy (`prototype/backend/strategies.py`)", [
        ("Problem:", "Inconsistent branch DTI formulas."),
        ("Solution:", "Hot-swap `StandardDTI`, `GroupGuaranteeDTI`, `SeasonalCashFlowDTI` with pinned `rule_version`."),
    ], accent=NAVY))
    a11.append(add_card(s11, 6.8, 1.15, 6.0, 2.7, "Factory (`prototype/backend/amortization.py`)", [
        ("Problem:", "Complex flat, declining & seasonal installment math."),
        ("Solution:", "`ScheduleFactory` guarantees exact principal + interest sum and `balance_after == 0.00`."),
    ], accent=EMERALD))
    a11.append(add_card(s11, 0.5, 4.05, 6.0, 2.75, "Observer (`prototype/backend/audit.py`)", [
        ("Problem:", "Coupling business logic to compliance logging."),
        ("Solution:", "`AuditObserver` appends SHA-256 hash-chained records on every ledger commit."),
    ], accent=TERRACOTTA))
    a11.append(add_card(s11, 6.8, 4.05, 6.0, 2.75, "Command/Outbox + OpenAPI 3.0.3 (15 Endpoints)", [
        ("Sync & Score:", "`POST /sync/events`, `POST /underwriting/score`, `PUT /strategies/active`."),
        ("Approve & Audit:", "`POST /underwriting/approve` (403 SoD), `GET /audit/export`, `400/401/403/409/422/503`."),
    ], accent=SLATE))
    set_notes(s11, "[10:00–11:00 | M5] Four GoF patterns map directly to real modules in our backend: Strategy for DTI scoring, Factory for dynamic amortization, Observer for hash-chained auditing, and Command/Outbox across 15 OpenAPI 3.0.3 endpoints.")

    # === SLIDE 12: SECURITY, STRIDE & CLOUD FAILOVER (1:00, M5) ===
    s12, a12 = new_slide("fade", "Arch/Sec")
    add_header(s12, "Security, STRIDE Threat Model & Multi-AZ Cloud", "Defense-in-depth RBAC, deferred cryptographic SoD, and <5m RPO failover", "M5", "1:00", "Ch. 12–13")
    a12.append(add_card(s12, 0.5, 1.15, 6.1, 5.65, "STRIDE Mitigations & RBAC Matrix", [
        ("Spoofing:", "Per-device Ed25519 keys + mTLS cert pinning + 90-day rotation."),
        ("Tampering:", "SHA-256 hash chain (`prev_hash || created_at || payload`)."),
        ("Repudiation:", "Deferred Maker-Checker SoD (`maker_id != checker_id`) + 403 block."),
        ("Info Disclosure:", "SQLCipher AES-256 on mobile + TLS 1.3 + 15m S3 signed URLs."),
        ("DoS & Escalation:", "WAF 100 req/min + 5-role RBAC matrix (Rural Borrower denied write ops)."),
    ], accent=CRIMSON))
    a12.append(add_kpi_card(s12, 6.85, 1.15, 2.85, 1.45, "RPO < 5m", "Multi-AZ Postgres", "Synchronous streaming + WAL", NAVY))
    a12.append(add_kpi_card(s12, 9.95, 1.15, 2.85, 1.45, "RTO < 30m", "Patroni Failover", "Stateless K8s HPA >= 70% CPU", EMERALD))
    a12.append(add_card(s12, 6.85, 2.85, 5.95, 3.95, "7-Year Regulatory Compliance & Observability", [
        ("Immutable Object Store:", "AES-256 S3 bucket retains collateral WebP assets for 7 years."),
        ("Observability Stack:", "Prometheus + Grafana + Loki track sync latency, replay errors, and MTTR <= 15m."),
        ("Verified Security:", "RBAC & SoD enforced both at FastAPI middleware and SQLite `CHECK` constraints."),
    ], accent=SLATE))
    set_notes(s12, "[11:00–12:00 | M5] Security spans every STRIDE vector with Ed25519 device signing, SQLCipher, SHA-256 chaining, and Multi-AZ Patroni failover achieving RPO under 5 minutes. Now M6 will showcase the live application in both Light and Dark Mode.")

    # === SLIDE 13: LIVE APP INSIGHT — ACT 1 & ACT 2 (LIGHT MODE) (1:00, M6) ===
    s13, a13 = new_slide("wipe", "Live App")
    add_header(s13, "Live App Insight: Act 1 & Act 2 (Light Mode)", "Real Playwright captures: Offline Edge Outbox, WebP SHA-256 & HTTP 403 Maker-Checker SoD", "M6", "1:00", "D15 App")
    b1 = add_browser_frame(s13, SHOT_DIR / "app_01_field_edge_light.png", 0.45, 1.12, 6.1, 4.35, "http://127.0.0.1:8000 — View 1: Field Edge (Light Mode)")
    b2 = add_browser_frame(s13, SHOT_DIR / "app_02_underwriting_sod_light.png", 6.78, 1.12, 6.1, 4.35, "http://127.0.0.1:8000 — View 2: Underwriting & Maker-Checker SoD")
    a13.extend([b1, b2])
    a13.append(add_card(s13, 0.45, 5.62, 6.1, 1.25, "Act 1 Verified: Edge Compression & Idempotent Queue", "Canvas compresses 980 KB photo -> 12.3 KB WebP with live SHA-256 digest; UUID outbox replays 10x with 0 duplicates.", accent=EMERALD))
    a13.append(add_card(s13, 6.78, 5.62, 6.1, 1.25, "Act 2 Verified: Strategy Hot-Swap & 403 SoD Block", "Same-user Field Officer approval immediately triggers HTTP 403 Forbidden; Checker role unlocks disbursement & schedule.", accent=CRIMSON))
    set_notes(s13, "[12:00–13:00 | M6] Here is our live running FastAPI + Offline-First Web App in Light Mode. On the left, Act 1 compresses a 980 KB photo to 12.3 KB WebP with SHA-256 and queues an idempotent event. On the right, Act 2 demonstrates a real HTTP 403 Maker-Checker violation block.")

    # === SLIDE 14: LIVE APP INSIGHT — ACT 3 & DARK MODE SHOWCASE (1:00, M6) ===
    s14, a14 = new_slide("wipe", "Live App", dark=True)
    add_header(s14, "Live App Insight: Act 3, Dark Mode & Settings", "Midnight Forest WCAG AA Dark Mode, SHA-256 Audit Verification & Edge Device Settings", "M6", "1:00", "D15 Dark", dark=True)
    b3 = add_browser_frame(s14, SHOT_DIR / "app_04_audit_chain_dark.png", 0.45, 1.12, 6.1, 4.35, "http://127.0.0.1:8000 — View 4: Central Bank Audit (Dark Mode)", dark=True)
    b4 = add_browser_frame(s14, SHOT_DIR / "app_05_settings_dark_mode.png", 6.78, 1.12, 6.1, 4.35, "http://127.0.0.1:8000 — Settings Drawer (Light / Dark / System)", dark=True)
    a14.extend([b3, b4])
    a14.append(add_kpi_card(s14, 0.45, 5.62, 3.9, 1.22, "CHAIN INTACT", "66 Audit Records Verified", "SHA-256 tamper simulation detects SQL edits", EMERALD, dark=True))
    a14.append(add_kpi_card(s14, 4.65, 5.62, 3.9, 1.22, "10 / 10 PASS", "pytest E2E Suite (3.45s)", "TC-01..TC-10 & 100% Living RTM verified", TEAL_BRIGHT, dark=True))
    a14.append(add_kpi_card(s14, 8.85, 5.62, 4.03, 1.22, "WCAG 2.1 AA", "Settings & Dark Mode", "FOUC-free theme, WebP quality & 375px safe", TERRACOTTA, dark=True))
    set_notes(s14, "[13:00–14:00 | M6] Switching to our Midnight Forest Dark Mode via the accessible Settings Drawer, Act 3 verifies all 66 hash-chained audit records intact. Every single requirement is backed by 10/10 passing pytest tests and 100% Living RTM traceability.")

    # === SLIDE 15: IMPACT SUMMARY & INTERACTIVE Q&A HUB (0:30, M6) ===
    s15, a15 = new_slide("fade", "Q&A")
    add_header(s15, "Executive Impact & Interactive Q&A Defense Hub", "100% Topic Card 06 coverage — click any topic card below to jump directly to backup evidence", "M6", "0:30", "Summary")
    a15.append(add_kpi_card(s15, 0.5, 1.15, 3.9, 1.10, "16 / 16", "SAD Deliverables Complete", "Ch. 1–13, .docx, .pptx, OpenAPI, Live App", NAVY))
    a15.append(add_kpi_card(s15, 4.7, 1.15, 3.9, 1.10, "14 / 14", "Living RTM Rows Verified", "15/15 OpenAPI ops & 12/12 3NF tables traced", EMERALD))
    a15.append(add_kpi_card(s15, 8.9, 1.15, 3.9, 1.10, "10 / 10", "Automated E2E Tests Pass", "Idempotency, SoD, Strategy, Tamper & Load", TERRACOTTA))

    qa_topics = [
        ("Q1: Offline Sync Idempotency ▶", "How 10x retries produce 0 duplicate loans", 16),
        ("Q2: Strategy DTI Versioning ▶", "Preventing branch scoring drift without redeploy", 17),
        ("Q3: Offline Maker-Checker SoD ▶", "Enforcing dual control without constant 3G", 18),
        ("Q4: WebP Media & 3NF Integrity ▶", "Keeping photos <=500 KB out of relational tables", 19),
        ("Q5: 8-Week Gate Governance ▶", "How 6 members stayed aligned via Living RTM", 20),
    ]
    for i, (qt, qsub, tgt) in enumerate(qa_topics):
        qx = 0.5 + (i % 3) * 4.18 if i < 3 else 2.6 + (i - 3) * 4.18
        qy = 2.55 if i < 3 else 4.65
        qcard = add_card(s15, qx, qy, 3.95, 1.80, qt, qsub + "\n\nClick card to jump to Slide " + str(tgt), accent=TERRACOTTA)
        a15.append(qcard)
        # Note: wired after all slides created in final pass

    set_notes(s15, "[14:00–14:30 | M6] To summarize: all 16 deliverables, 14 Living RTM rows, and 10 E2E tests are verified and complete. We finish right at 14:30 and welcome your questions—click any Q&A topic card for deep-dive evidence.")

    # === SLIDES 16–20: 5 BACKUP Q&A DEFENSE SLIDES ===
    qa_details = [
        ("Q&A 1: Idempotent Offline Event-Log Sync", "Proving zero duplicate loans or repayments across flaky rural 2G/3G networks",
         [("Client UUID Keys:", "Every offline `loan_origination` and `repayment_capture` generates a UUID v4 `idempotency_key`."),
          ("Server Cache (`tbl_sync_idempotency`):", "Stores processed keys + SHA-256 payload digest; identical retries return `duplicate_count: 1` with HTTP 200."),
          ("Conflict Detection:", "Reusing an `idempotency_key` with a different payload returns HTTP 409 Conflict."),
          ("Verified Evidence (`TC-01` & `TC-09`):", "10x replay test and 50-event 14-day batch test both pass with 0 duplicates.")],
         "Act 1 Live Replay Proof", "In the Field Edge console, clicking 'Replay Same Sync 10x' executes 10 sequential POSTs and confirms 0 duplicate rows created."),
        ("Q&A 2: Strategy Pattern & DTI Rule Versioning", "How Risk & Credit Committee eliminates ~18% branch scoring variance",
         [("GoF `ScoringStrategy` ABC:", "Decouples `StandardDTI`, `GroupGuaranteeDTI`, and `SeasonalCashFlowDTI`."),
          ("Zero-Redeploy Hot Swap:", "`PUT /api/v1/mfi/strategies/active` updates `tbl_loan_strategies` immediately."),
          ("Audit Pinning:", "Every score writes `strategy_id` + `rule_version` into `tbl_credit_scores`."),
          ("Verified Evidence (`TC-04`):", "Automated test hot-swaps strategies on the same borrower and verifies distinct DTI ratios.")],
         "Regulatory Reproducibility", "Central Bank auditors can reproduce any historical approval decision against the exact pinned `rule_version`."),
        ("Q&A 3: Deferred Cryptographic Maker-Checker SoD", "Enforcing Separation of Duties when Field Officers originate offline",
         [("Maker (Offline Edge):", "Field Officer signs origination locally using device Ed25519 keystore."),
          ("Checker (Online Governance):", "Branch Underwriter or Risk Committee member co-signs online."),
          ("Dual-Layer Enforcement:", "FastAPI RBAC (`security.py`) AND SQLite `CHECK(maker_id <> checker_id)` block self-approval."),
          ("Verified Evidence (`TC-05`):", "Same-user approval returns HTTP 403 Forbidden and writes a `SOD_VIOLATION` audit record.")],
         "Why Not Pure Edge Approval?", "Allowing offline self-approval creates fraud exposure; deferred online Checker guarantees 4-eyes compliance."),
        ("Q&A 4: Collateral WebP Compression & 3NF Integrity", "Storing high-res rural collateral photos without bloating PostgreSQL",
         [("Edge Canvas Compression:", "Browser/device compresses JPEG/PNG collateral photos to WebP <= 500 KB (~30% smaller)."),
          ("Cryptographic Integrity:", "WebCrypto computes SHA-256 digest before queuing; server verifies digest on sync."),
          ("3NF Storage Separation:", "Binary WebP blobs reside in AES-256 S3 object store; `tbl_collateral_assets` stores only URI + hash."),
          ("Verified Evidence (`TC-02`):", "Tampered photo hashes are rejected with HTTP 422 and logged.")],
         "15-Minute Signed URLs", "Even if a URL leaks, S3 signed URLs expire in 15 minutes and require RBAC authorization to mint."),
        ("Q&A 5: 8-Week Compressed SDLC Governance", "How 6 members delivered all 16 deliverables on time without diagram-to-code drift",
         [("Hybrid RUP + 1-Week Sprints:", "4 RUP Phase Gates (Ch. 1–13) broken into 8 weekly vertical increments."),
          ("3-3-3-1 Weekly Gate (10 Min):", "RTM Delta (3m) -> Working Artifact Demo (3m) -> Blocker Decision (3m) -> Next DoR (1m)."),
          ("Deterministic CI Checks:", "`rtm/verify_rtm.py` validates 14 RTM rows against 15 OpenAPI ops and 12 SQL tables."),
          ("Verified Evidence:", "100% RTM pass + 20-slide animated `.pptx` + 3.38 MB `.docx` + 10/10 `pytest` pass.")],
         "Separate Builder & Grader", "Every phase passed an independent reviewer pass before merging to `main`."),
    ]

    qa_hub_links = []
    for q_idx, (q_title, q_sub, q_bullets, side_t, side_b) in enumerate(qa_details, start=16):
        sq, aq = new_slide("fade", "Q&A")
        add_header(sq, q_title, q_sub, "Team", "Q&A", f"Backup {q_idx - 15}")
        aq.append(add_card(sq, 0.5, 1.18, 7.9, 5.4, "Technical Defense & Verified Evidence", q_bullets, accent=NAVY))
        aq.append(add_card(sq, 8.65, 1.18, 4.18, 3.6, side_t, side_b, accent=EMERALD))
        back_btn = add_pill(sq, 8.65, 5.10, 4.18, 0.55, "↩ Back to Q&A Defense Hub (Slide 15)", TERRACOTTA, WHITE, fs=11.5)
        aq.append(back_btn)
        qa_hub_links.append((sq, back_btn))
        set_notes(sq, f"[Q&A Backup {q_idx - 15}] {q_title}: {side_b}")

    # Wire Q&A Hub cards on Slide 15 -> Slides 16..20 and Back buttons -> Slide 15
    all_slides = [m[0] for m in slides_meta]
    # The 5 Q&A cards on Slide 15 are the last 5 items added to a15
    for idx, qcard in enumerate(a15[-5:]):
        wire_hlink_slide(s15, qcard, all_slides[15 + idx])
    for sq, back_btn in qa_hub_links:
        wire_hlink_slide(sq, back_btn, s15)

    # Final pass: attach interactive Navigation Dock, <p:transition>, and <p:timing> to all 20 slides
    for idx, (sl, trans_kind, anim_shapes, active_sec, dark) in enumerate(slides_meta, start=1):
        add_nav_dock(sl, idx, all_slides, active_sec, dark=dark)
        attach_transition_and_timing(sl, trans_kind, anim_shapes)

    prs.save(str(OUTPUT_PATH))
    print(f"Generated {OUTPUT_PATH} ({len(prs.slides)} slides, {OUTPUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    build_deck()
