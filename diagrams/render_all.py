#!/usr/bin/env python3
"""Render the Topic Card 06 MFI Editable Diagrams Suite as 240-DPI PNGs.

Standalone: requires matplotlib and Pillow only.
Outputs 11 PNGs to diagrams/rendered/.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, Ellipse, Circle
from PIL import Image

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "rendered"
DPI = 240

# Palette
NAVY = "#1f3864"
BLUE = "#2b6cb0"
LBLUE = "#e8f0fe"
GREEN = "#1e8449"
LGREEN = "#e3f6e8"
RED = "#c0392b"
LRED = "#fde2e1"
AMBER = "#b7791f"
LAMBER = "#fff4d6"
PURPLE = "#6b46c1"
LPURPLE = "#f0e9ff"
TEAL = "#0f766e"
LTEAL = "#e0f2f1"
GREY = "#4a5568"
LGREY = "#f1f5f9"
INK = "#1a202c"
WHITE = "#ffffff"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "text.color": INK,
    "axes.edgecolor": INK,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
})


def new_fig(title, w=20.0, h=12.4, ylim=62.0, fs=17):
    fig = plt.figure(figsize=(w, h), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, ylim)
    ax.axis("off")
    texts = []
    add_text(ax, texts, 50, ylim - 1.8, title, fs=fs, bold=True, color=NAVY)
    return fig, ax, texts


def add_text(ax, texts, x, y, s, fs=9.5, bold=False, color=INK, ha="center", va="center",
             bbox=None, rotation=0, style="normal", z=6, alpha=1.0):
    t = ax.text(x, y, s, fontsize=fs, fontweight="bold" if bold else "normal",
                color=color, ha=ha, va=va, rotation=rotation, zorder=z,
                fontstyle=style, bbox=bbox, linespacing=1.18, alpha=alpha)
    texts.append(t)
    return t


def box(ax, texts, x, y, w, h, text, fc=WHITE, ec=GREY, lw=1.4, fs=9.0, bold=False,
        color=INK, rounding=0.7, ls="-", z=2, alpha=1.0):
    p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={rounding}",
                       fc=fc, ec=ec, lw=lw, linestyle=ls, zorder=z, alpha=alpha)
    ax.add_patch(p)
    add_text(ax, texts, x + w / 2, y + h / 2, text, fs=fs, bold=bold, color=color, z=z + 4)
    return p


def boxc(ax, texts, cx, cy, w, h, text, **kw):
    return box(ax, texts, cx - w / 2, cy - h / 2, w, h, text, **kw)


def diamond(ax, texts, cx, cy, w, h, text, fc=LGREEN, ec=GREEN, lw=1.8, fs=8.2,
            bold=False, color=INK, z=2):
    verts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    p = Polygon(verts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z)
    ax.add_patch(p)
    add_text(ax, texts, cx, cy, text, fs=fs, bold=bold, color=color, z=z + 4)
    return p


def hexagon(ax, texts, cx, cy, w, h, text, fc=LAMBER, ec=AMBER, lw=1.6, fs=8.0,
            bold=False, color=INK, z=2):
    notch = w * 0.14
    verts = [(cx - w / 2, cy), (cx - w / 2 + notch, cy + h / 2), (cx + w / 2 - notch, cy + h / 2),
             (cx + w / 2, cy), (cx + w / 2 - notch, cy - h / 2), (cx - w / 2 + notch, cy - h / 2)]
    p = Polygon(verts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z)
    ax.add_patch(p)
    add_text(ax, texts, cx, cy, text, fs=fs, bold=bold, color=color, z=z + 4)
    return p


def db(ax, texts, cx, cy, w, h, text, fc=LTEAL, ec=TEAL, lw=1.5, fs=8.2, bold=False, color=INK, z=2):
    eh = h * 0.22
    p = Rectangle((cx - w / 2, cy - h / 2 + eh / 2), w, h - eh, fc=fc, ec=ec, lw=lw, zorder=z)
    ax.add_patch(p)
    ax.add_patch(Ellipse((cx, cy - h / 2 + eh / 2), w, eh, fc=fc, ec=ec, lw=lw, zorder=z + 1))
    ax.add_patch(Ellipse((cx, cy + h / 2 - eh / 2), w, eh, fc=fc, ec=ec, lw=lw, zorder=z + 1))
    add_text(ax, texts, cx, cy - eh * 0.15, text, fs=fs, bold=bold, color=color, z=z + 4)
    return p


def actor(ax, texts, cx, top, label, color=NAVY, fs=8.0, scale=1.0, label_dy=None):
    s = scale
    ax.add_patch(Circle((cx, top - 1.0 * s), 0.85 * s, fc="white", ec=color, lw=1.6, zorder=4))
    ax.plot([cx, cx], [top - 1.85 * s, top - 4.2 * s], color=color, lw=1.6, zorder=4)
    ax.plot([cx - 1.7 * s, cx + 1.7 * s], [top - 2.55 * s, top - 2.55 * s], color=color, lw=1.6, zorder=4)
    ax.plot([cx, cx - 1.4 * s], [top - 4.2 * s, top - 5.9 * s], color=color, lw=1.6, zorder=4)
    ax.plot([cx, cx + 1.4 * s], [top - 4.2 * s, top - 5.9 * s], color=color, lw=1.6, zorder=4)
    dy = label_dy if label_dy is not None else 6.6 * s
    add_text(ax, texts, cx, top - dy, label, fs=fs, bold=True, color=color, z=6)


def arrow(ax, pts, color=GREY, lw=1.6, dashed=False, z=3, ms=13, both=False):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    dash = (0, (4.5, 3.0)) if dashed else "-"
    if len(pts) > 2:
        ax.plot(xs[:-1], ys[:-1], color=color, lw=lw, linestyle=dash, zorder=z,
                solid_capstyle="round", dash_capstyle="round")
    style = "<|-|>" if both else "-|>"
    ax.annotate("", xy=pts[-1], xytext=pts[-2],
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, linestyle=dash,
                                shrinkA=0, shrinkB=0, mutation_scale=ms, zorder=z))


def elabel(ax, texts, x, y, s, fs=7.6, color=GREY, bold=False, ha="center", va="center", bg="white",
           rotation=0):
    return add_text(ax, texts, x, y, s, fs=fs, bold=bold, color=color, ha=ha, va=va, z=8,
                    rotation=rotation,
                    bbox=dict(boxstyle="round,pad=0.16", fc=bg, ec="none", alpha=0.96))


def finish(fig, texts, name):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    width, height = fig.canvas.get_width_height()
    items = [(t.get_text(), t.get_window_extent(renderer)) for t in texts if t.get_text().strip()]
    problems = []
    for i, (s1, b1) in enumerate(items):
        if b1.x0 < -1 or b1.y0 < -1 or b1.x1 > width + 1 or b1.y1 > height + 1:
            problems.append(("clip", s1[:40]))
        for j in range(i + 1, len(items)):
            s2, b2 = items[j]
            ow = min(b1.x1, b2.x1) - max(b1.x0, b2.x0)
            oh = min(b1.y1, b2.y1) - max(b1.y0, b2.y0)
            if ow > 1.5 and oh > 1.5:
                problems.append(("overlap", s1[:32], s2[:32], round(ow, 1), round(oh, 1)))
    if problems:
        for p in problems:
            print("  TEXT ISSUE:", p)
        raise RuntimeError(f"{name}: {len(problems)} text layout issue(s)")
    out = OUT / f"{name}.png"
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out


# --------------------------------------------------------------------------------------
# Figure 1: 8-Week Hybrid RUP + Agile Sprints + Living RTM
# --------------------------------------------------------------------------------------
def fig1_sdlc_roadmap():
    fig, ax, T = new_fig("Figure 1 - 8-Week Hybrid RUP + Weekly Agile Sprints + Living RTM")
    phases = [
        ("Phase 1: Inception (Weeks 1-2)", "P1",
         "Sprint 1: Problem Statement,\nRich Picture & Stakeholders (D1-D2)",
         "Gate 1 (10 min):\nRTM Seed & Scope Check",
         "Sprint 2: IEEE SRS &\nAs-Is / To-Be BPMN (D3-D4)",
         "Phase Gate 1\nInception Sign-Off"),
        ("Phase 2: Elaboration (Weeks 3-4)", "P2",
         "Sprint 3: Extended Use Cases\n& UML Class Diagram (D5-D6)",
         "Gate 3 (10 min):\nDomain & Use Case Check",
         "Sprint 4: Behavioral UML Suite\n& 3NF/BCNF ERD (D7-D8)",
         "Phase Gate 2\nElaboration Sign-Off"),
        ("Phase 3: Construction (Weeks 5-6)", "P3",
         "Sprint 5: Architecture, GoF Patterns\n& OpenAPI Spec (D9-D11)",
         "Gate 5 (10 min):\nOffline Sync & Pattern Check",
         "Sprint 6: Security, STRIDE Threat\nModel & Cloud Deploy (D12-D13)",
         "Phase Gate 3\nConstruction Sign-Off"),
        ("Phase 4: Transition (Weeks 7-8)", "P4",
         "Sprint 7: Master Spec &\nHybrid Demo Build (D14-D15)",
         "Gate 7 (10 min):\nDry-Run Demo & RTM Audit",
         "Sprint 8: 15-Minute Executive\nDeck & Rehearsal (D16)",
         "Phase Gate 4\nFinal Defense & Q&A"),
    ]
    cw = 21.5
    gap = 3.0
    x0 = 2.0
    top = 52.5
    bot = 24.0
    centers = []
    for i, (ptitle, pid, s1, g, s2, pg) in enumerate(phases):
        x = x0 + i * (cw + gap)
        cx = x + cw / 2
        centers.append(cx)
        box(ax, T, x, bot, cw, top - bot, "", fc=LGREY, ec=NAVY, lw=1.5, rounding=1.0, z=1)
        box(ax, T, x + 0.8, top - 4.4, cw - 1.6, 3.4, ptitle, fc=NAVY, ec=NAVY, fs=10.0,
            bold=True, color="white", rounding=0.6, z=2)
        box(ax, T, x + 1.2, 43.0, cw - 2.4, 4.4, s1, fc=LBLUE, ec=BLUE, fs=8.4, z=2)
        box(ax, T, x + 2.3, 38.2, cw - 4.6, 3.6, g, fc=LAMBER, ec=AMBER, fs=8.0, z=2)
        box(ax, T, x + 1.2, 31.2, cw - 2.4, 4.4, s2, fc=LBLUE, ec=BLUE, fs=8.4, z=2)
        diamond(ax, T, cx, 27.0, 17.0, 4.9, pg, fc=LGREEN, ec=GREEN, lw=1.8, fs=7.8, bold=True,
                color="#14532d")
        # internal arrows
        arrow(ax, [(cx, 43.0), (cx, 41.8)], color=GREY, lw=1.3, ms=10)
        arrow(ax, [(cx, 38.2), (cx, 35.6)], color=GREY, lw=1.3, ms=10)
        arrow(ax, [(cx, 31.2), (cx, 29.45)], color=GREY, lw=1.3, ms=10)
        if i < 3:
            xr = x + cw
            arrow(ax, [(xr, 45.2), (xr + gap, 45.2)], color=NAVY, lw=1.8, ms=14)
            elabel(ax, T, xr + gap / 2, 47.0, f"Gate {i + 1}\npass", fs=6.6, color=NAVY, bold=True)

    # Living RTM
    box(ax, T, 24.0, 7.0, 52.0, 8.6,
        "Living RTM (rtm/living_rtm.csv)  -  Traceability Delta Check at every weekly gate\n"
        "SRS FR/NFR  ->  BPMN Task  ->  UML (UC / SD / AD / SM)  ->  3NF Table  ->  API  ->  Security Control  ->  Test Case",
        fc=LTEAL, ec=TEAL, lw=1.8, fs=8.6, bold=False, color="#0b3d3a", rounding=0.8)
    rtm_top = 15.6
    mids = [20.6, 20.6]
    # outer phases route into RTM edges
    for i, cx in enumerate(centers):
        if i == 0:
            pts = [(cx, bot), (cx, 20.8), (26.5, 20.8), (26.5, rtm_top)]
        elif i == 1:
            pts = [(cx, bot), (cx, rtm_top)]
        elif i == 2:
            pts = [(cx, bot), (cx, rtm_top)]
        else:
            pts = [(cx, bot), (cx, 20.8), (73.5, 20.8), (73.5, rtm_top)]
        arrow(ax, pts, color=TEAL, lw=1.5, dashed=True, both=True, ms=11)
    elabel(ax, T, 50.0, 20.8, "RTM delta logged after every phase gate", fs=7.6, color=TEAL)
    elabel(ax, T, 50.0, 19.2, "Living RTM feedback loop feeds the next weekly gate", fs=7.4, color=TEAL)
    # gate protocol legend strip
    box(ax, T, 2.0, 1.8, 96.0, 3.4,
        "Weekly 10-Minute Gate Protocol (3-3-3-1):  3 min RTM Delta Check  |  3 min Working Artifact Demo  |  3 min Blocker & Architecture Decision  |  1 min Next-Sprint DoR",
        fc=LAMBER, ec=AMBER, lw=1.2, fs=8.2, color="#5c3d00", rounding=0.5)
    return finish(fig, T, "fig1_sdlc_roadmap")


# --------------------------------------------------------------------------------------
# Figure 2a: As-Is BPMN with red bottleneck highlights
# --------------------------------------------------------------------------------------
def fig2a_as_is_bpmn():
    fig, ax, T = new_fig("Figure 2a - As-Is MFI Process BPMN (Paper, Re-Entry, Manual Reconciliation)")
    lanes = ["Rural\nBorrower", "Field Credit\nOfficer (Paper)", "Branch\nData Entry",
             "Branch Underwriter\n& Credit Committee", "Finance /\nTreasury"]
    top, bottom = 55.0, 4.2
    lh = (top - bottom) / 5
    x0, x1 = 2.0, 98.0
    for i, name in enumerate(lanes):
        yt = top - i * lh
        yb = yt - lh
        cy = (yt + yb) / 2
        fc = "#f8fafc" if i % 2 == 0 else "#eef2f7"
        ax.add_patch(Rectangle((x0, yb), x1 - x0, lh, fc=fc, ec="#94a3b8", lw=1.1, zorder=0))
        box(ax, T, x0 + 0.8, yb + 0.7, 11.4, lh - 1.4, name, fc="#dbe4f0", ec=NAVY, lw=1.4,
            fs=8.8, bold=True, color=NAVY, rounding=0.5, z=2)
    L = [top - (i + 0.5) * lh for i in range(5)]
    c = [23.0, 39.0, 55.0, 71.0, 87.0]
    w, h = 14.4, 4.8
    # boxes
    boxc(ax, T, c[0], L[0], w, h, "Submit paper loan\nrequest & KYC", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[4], L[0], w, h, "Wait 10 days for\nmanual decision", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[1], L[1], w, h, "Collect paper KYC,\nphotos & consent", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[2], L[1], w, h, "Deliver paper folder\nto branch office", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[2], L[2], w, h, "Manual data re-entry\ninto branch spreadsheet\nBOTTLENECK: 10-day delay",
         fc=LRED, ec=RED, lw=3.0, fs=7.6, bold=True, color="#7b1d16")
    boxc(ax, T, c[3], L[2], w, h, "Branch-specific DTI\nspreadsheet\nBOTTLENECK: ~18% variance",
         fc=LRED, ec=RED, lw=3.0, fs=7.6, bold=True, color="#7b1d16")
    boxc(ax, T, c[4], L[2], w, h, "File paper documents\nphysically", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[3], L[3], w, h, "Manual credit review\n& committee sign-off", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[4], L[3], w, h, "Manual approval note\non paper file", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[2], L[4], w, h, "Manual weekly\nrepayment collection", fc=LAMBER, ec=AMBER, fs=8.3)
    boxc(ax, T, c[3], L[4], w, h, "End-of-week manual\nreconciliation\nBOTTLENECK: 3-5 day lag",
         fc=LRED, ec=RED, lw=3.0, fs=7.6, bold=True, color="#7b1d16")
    boxc(ax, T, c[4], L[4], w, h, "Manual ledger update\n& receipt filing", fc=LAMBER, ec=AMBER, fs=8.3)

    # arrows (orthogonal, non-crossing)
    arrow(ax, [(c[0], L[0] - h / 2), (c[0], L[1]), (c[1] - w / 2, L[1])], color=GREY)
    arrow(ax, [(c[1] + w / 2, L[1]), (c[2] - w / 2, L[1])], color=GREY)
    arrow(ax, [(c[2], L[1] - h / 2), (c[2], L[2] + h / 2)], color=GREY)
    arrow(ax, [(c[2] + w / 2, L[2]), (c[3] - w / 2, L[2])], color=GREY)
    arrow(ax, [(c[3] + w / 2, L[2]), (c[4] - w / 2, L[2])], color=GREY)
    arrow(ax, [(c[3], L[2] - h / 2), (c[3], L[3] + h / 2)], color=GREY)
    arrow(ax, [(c[3] + w / 2, L[3]), (c[4] - w / 2, L[3])], color=GREY)
    # D2 -> A2 via right channel
    arrow(ax, [(c[4] + w / 2, L[3]), (96.4, L[3]), (96.4, L[0]), (c[4] + w / 2, L[0])], color=GREY)
    elabel(ax, T, 98.1, (L[0] + L[3]) / 2, "10-day approval delay", fs=7.0, color=RED, bold=True,
           rotation=90)
    # D2 -> E1
    arrow(ax, [(c[4], L[3] - h / 2), (c[4], 12.9), (c[2], 12.9), (c[2], L[4] + h / 2)], color=GREY)
    arrow(ax, [(c[2] + w / 2, L[4]), (c[3] - w / 2, L[4])], color=GREY)
    arrow(ax, [(c[3] + w / 2, L[4]), (c[4] - w / 2, L[4])], color=GREY)
    # feedback loop: E2 -> C1
    arrow(ax, [(c[3], L[4] - h / 2), (c[3], 3.55), (15.1, 3.55), (15.1, L[2]), (c[2] - w / 2, L[2])],
          color=RED, lw=1.7, dashed=True)
    elabel(ax, T, 40.0, 3.6, "Errors & missing paper receipts force re-entry", fs=7.2, color=RED, bold=True)
    # bottleneck summary
    box(ax, T, 2.0, 0.15, 96.0, 2.75,
        "AS-IS BOTTLENECKS (RED):   10-day manual re-entry delay   |   ~18% branch DTI scoring variance   |   3-5 day manual weekly reconciliation lag   |   paper loss risk",
        fc=LRED, ec=RED, lw=1.8, fs=8.4, bold=True, color="#7b1d16", rounding=0.5)
    return finish(fig, T, "fig2a_as_is_bpmn")


# --------------------------------------------------------------------------------------
# Figure 2b: To-Be BPMN with six swimlanes and green automated gateways
# --------------------------------------------------------------------------------------
def fig2b_to_be_bpmn():
    fig, ax, T = new_fig("Figure 2b - To-Be Automated MFI Loan Lifecycle BPMN (6 Swimlanes, Green Gateways)")
    lane_names = [
        "Rural\nBorrower",
        "Field Credit Officer\n(Offline Edge)",
        "Automated Sync &\nUnderwriting Engine",
        "Branch Underwriter &\nRisk / Credit Committee",
        "Finance / Treasury\n(Disbursement & Recon)",
        "Central Bank\nRegulator (Audit)",
    ]
    lane_bounds = [(55.0, 46.7), (46.7, 38.4), (38.4, 30.1), (30.1, 21.8), (21.8, 8.5), (8.5, 2.0)]
    x0, x1 = 2.0, 98.0
    for i, (nm, (yt, yb)) in enumerate(zip(lane_names, lane_bounds)):
        fc = "#f8fafc" if i % 2 == 0 else "#eef2f7"
        ax.add_patch(Rectangle((x0, yb), x1 - x0, yt - yb, fc=fc, ec="#94a3b8", lw=1.1, zorder=0))
        box(ax, T, x0 + 0.6, yb + 0.7, 10.4, yt - yb - 1.4, nm, fc="#dbe4f0", ec=NAVY, lw=1.4,
            fs=7.8, bold=True, color=NAVY, rounding=0.5, z=2)

    L1, L2, L3, L4 = 50.85, 42.55, 34.25, 25.95
    LU, LL = 18.4, 12.0
    L6 = 5.25
    c = [19.5, 31.3, 43.1, 54.9, 66.7, 78.5, 90.3]
    w = 10.0
    h = 4.4

    # Lane 1 - Borrower
    boxc(ax, T, c[0], L1, w, h, "Submit digital\nrequest & group\nconsent", fc=LBLUE, ec=BLUE, fs=7.8)
    boxc(ax, T, c[6], L1, w, h, "Receive digital\nreceipt & amort.\nschedule", fc=LBLUE, ec=BLUE, fs=7.8)

    # Lane 2 - Field Credit Officer
    boxc(ax, T, c[1], L2, w, h, "T-01: Capture offline\nKYC, group consent\n& WebP collateral", fc=LBLUE, ec=BLUE, fs=7.2)
    boxc(ax, T, c[2], L2, w, h, "Edge DTI pre-qual\nvia ScoringStrategy", fc=LBLUE, ec=BLUE, fs=7.5)
    db(ax, T, c[3], L2, w + 0.4, 5.2, "SQLCipher append-only\nevent queue (14 days)", fc=LTEAL, ec=TEAL, fs=6.8)
    boxc(ax, T, c[6], L2, w, h, "T-06: Capture\noffline repayment\nreceipt", fc=LBLUE, ec=BLUE, fs=7.5)

    # Lane 3 - Automated Engine
    hexagon(ax, T, c[0], L3, 10.2, 4.8, "Timer boundary:\n10-day offline\nqueue alert", fc=LAMBER, ec=AMBER, fs=6.6)
    hexagon(ax, T, c[1], L3, 10.2, 4.8, "Error boundary:\n3x retry with\nexponential backoff", fc=LRED, ec=RED, fs=6.4)
    boxc(ax, T, c[3], L3, w, h, "Sync Gateway\nUUID idempotency\n+ Ed25519 / mTLS", fc=LTEAL, ec=TEAL, fs=7.0)
    boxc(ax, T, c[4], L3, w, h, "T-03: Authoritative\nStrategy/Rules\nDTI scoring", fc=LBLUE, ec=BLUE, fs=7.2)
    diamond(ax, T, c[5], L3, 10.0, 4.8, "XOR:\nAuto-approve?", fc=LGREEN, ec=GREEN, lw=2.4, fs=7.4, bold=True,
            color="#14532d")

    # Lane 4 - Committee
    boxc(ax, T, c[5], L4, w + 0.4, 5.0, "T-04: Maker-Checker\nChecker review\n(maker_id != checker_id)\nSame user -> 403 SoD",
         fc=LGREEN, ec=GREEN, lw=2.0, fs=6.9, bold=True, color="#14532d")

    # Lane 5 - Finance / Treasury
    boxc(ax, T, c[6], LU, w, h, "Disburse loan +\nScheduleFactory\ndynamic amortization", fc=LBLUE, ec=BLUE, fs=7.0)
    boxc(ax, T, c[5], LL, w, h, "Automated same-day\nrepayment recon", fc=LTEAL, ec=TEAL, fs=7.3)
    diamond(ax, T, c[4], LL, 9.6, 4.4, "XOR: Schedule\nmatch?", fc=LGREEN, ec=GREEN, lw=2.2, fs=7.2, bold=True,
            color="#14532d")
    boxc(ax, T, c[3], LL, w, h, "Discrepancy flagged\nfor Treasury review", fc=LAMBER, ec=AMBER, fs=7.4)
    diamond(ax, T, c[2], LL, 10.0, 4.4, "AND: Close\nrecon batch", fc=LGREEN, ec=GREEN, lw=2.2, fs=7.2, bold=True,
            color="#14532d")

    # Lane 6 - Central Bank
    boxc(ax, T, c[2], L6, w + 0.4, 4.4, "tbl_audit_logs\nSHA-256 hash-chained\nimmutable ledger", fc="#e8f0fe", ec=BLUE,
         fs=7.0)
    boxc(ax, T, c[4], L6, w, 4.4, "GET /api/v1/mfi/\naudit/export", fc="#e8f0fe", ec=BLUE, fs=7.2)
    boxc(ax, T, c[6], L6, w, 4.4, "Central Bank\nRegulator (audit\nbundle)", fc="#e8f0fe", ec=BLUE, fs=7.0)

    # --- Arrows ---
    # Origination
    arrow(ax, [(c[0], L1 - h / 2), (c[0], L2), (c[1] - w / 2, L2)], color=GREY)
    arrow(ax, [(c[1] + w / 2, L2), (c[2] - w / 2, L2)], color=GREY)
    arrow(ax, [(c[2] + w / 2, L2), (c[3] - (w + 0.4) / 2, L2)], color=GREY)
    arrow(ax, [(c[3], L2 - 2.6), (c[3], L3 + h / 2)], color=GREY)
    # Timer and error boundaries to Sync Gateway
    arrow(ax, [(c[0], L3 - 2.4), (c[0], 30.55), (48.7, 30.55), (48.7, 33.1), (c[3] - w / 2, 33.1)],
          color=AMBER, lw=1.5, dashed=True)
    arrow(ax, [(c[1] + 5.1, L3), (c[3] - w / 2, L3)], color=RED, lw=1.5, dashed=True)
    elabel(ax, T, 43.0, 35.3, "retry sync", fs=6.8, color=RED, bold=True)
    # Engine chain
    arrow(ax, [(c[3] + w / 2, L3), (c[4] - w / 2, L3)], color=GREY)
    arrow(ax, [(c[4] + w / 2, L3), (c[5] - 5.0, L3)], color=GREY)
    # XOR gateway: escalate to checker / auto-approve
    arrow(ax, [(c[5], L3 - 2.4), (c[5], L4 + 2.5)], color=GREEN, lw=1.7)
    elabel(ax, T, 81.5, 30.4, "Escalate", fs=6.8, color=GREEN, bold=True)
    arrow(ax, [(c[5], L3 + 2.4), (c[5], 37.65), (86.2, 37.65), (86.2, LU + h / 2)], color=GREEN, lw=1.7)
    elabel(ax, T, 81.9, 38.25, "Auto-approve", fs=6.8, color=GREEN, bold=True)
    # Checker approval to disburse
    arrow(ax, [(c[5] + (w + 0.4) / 2, L4), (84.35, L4), (84.35, LU), (c[6] - w / 2, LU)], color=GREEN, lw=1.7)
    # Disburse -> capture repayment -> receipt
    arrow(ax, [(c[6], LU + h / 2), (c[6], L2 - h / 2)], color=GREY, lw=1.7)
    elabel(ax, T, 92.4, 30.0, "Disbursement + schedule", fs=6.8, color=GREY, bold=True, rotation=90)
    arrow(ax, [(c[6], L2 + h / 2), (c[6], L1 - h / 2)], color=GREY)
    elabel(ax, T, 85.9, 46.8, "digital receipt", fs=6.6, color=GREY)
    # Disburse -> Recon
    arrow(ax, [(c[6], LU - h / 2), (c[6], 15.0), (81.4, 15.0), (81.4, LL + h / 2)], color=GREY)
    # Recon chain (right-to-left rows)
    arrow(ax, [(c[5] - w / 2, LL), (c[4] + 4.8, LL)], color=GREY)
    arrow(ax, [(c[4] - 4.8, LL), (c[3] + w / 2, LL)], color=GREY)
    elabel(ax, T, 60.8, 15.6, "Discrepancy", fs=6.6, color=AMBER, bold=True)
    arrow(ax, [(c[3] - w / 2, LL), (c[2] + 5.0, LL)], color=GREY)
    # Matched bypass below discrepancy to AND gateway
    arrow(ax, [(c[4], LL - 2.2), (c[4], 9.1), (c[2], 9.1), (c[2], LL - 2.2)], color=GREEN, lw=1.6)
    elabel(ax, T, 54.9, 9.08, "Matched path", fs=6.4, color=GREEN, bold=True)
    # AND gateway -> audit log -> export -> regulator
    arrow(ax, [(c[2], LL - 2.2), (c[2], L6 + 2.2)], color=GREEN, lw=1.7)
    arrow(ax, [(c[2] + (w + 0.4) / 2, L6), (c[4] - w / 2, L6)], color=GREY)
    elabel(ax, T, 54.9, 6.15, "hash chain", fs=6.6, color=GREY)
    arrow(ax, [(c[4] + w / 2, L6), (c[6] - w / 2, L6)], color=GREY)
    elabel(ax, T, 78.5, 6.15, "regulatory bundle", fs=6.6, color=GREY)
    return finish(fig, T, "fig2b_to_be_bpmn")


# --------------------------------------------------------------------------------------
# Figure 3: Core Domain UML Class Diagram + GoF Strategy Pattern
# --------------------------------------------------------------------------------------
def uml_box(ax, T, cx, cy, w, h, name, members, fc=LBLUE, ec=BLUE, header_h=2.7,
            fs=7.6, name_fs=8.5, stereotype=None):
    x, y = cx - w / 2, cy - h / 2
    ax.add_patch(Rectangle((x, y), w, h, fc=WHITE, ec=ec, lw=1.5, zorder=2))
    ax.add_patch(Rectangle((x, y + h - header_h), w, header_h, fc=fc, ec=ec, lw=1.5, zorder=3))
    if stereotype:
        add_text(ax, T, cx, y + h - header_h * 0.26, stereotype, fs=6.8, color=ec, z=7)
        add_text(ax, T, cx, y + h - header_h * 0.68, name, fs=name_fs, bold=True, color=INK, z=7)
    else:
        add_text(ax, T, cx, y + h - header_h / 2, name, fs=name_fs, bold=True, color=INK, z=7)
    body_y = y + (h - header_h) / 2
    add_text(ax, T, cx, body_y, "\n".join(members), fs=fs, color=INK, z=7)


def fig3_uml_class():
    fig, ax, T = new_fig("Figure 3 - Core Domain UML Class Diagram & GoF Strategy Pattern")
    A, B, C = 12.0, 33.0, 53.5
    R1, R2, R3, R4 = 52.3, 39.5, 26.5, 13.5

    # Domain classes
    uml_box(ax, T, A, R1, 19.0, 8.8, "Borrower",
            ["+borrower_id: bigint", "+full_name: varchar", "+kyc_status: varchar", "+captureOfflineKYC()"],
            fc=LBLUE, ec=BLUE)
    uml_box(ax, T, B, R1, 18.0, 7.6, "Group",
            ["+group_id: bigint", "+min_quorum: smallint", "+validateQuorum()"], fc=LBLUE, ec=BLUE)
    uml_box(ax, T, C, R1, 19.0, 8.8, "LoanStrategy",
            ["+strategy_id: bigint", "+strategy_type: varchar", "+dti_threshold: decimal", "+publish()"],
            fc=LBLUE, ec=BLUE)
    uml_box(ax, T, A, R2, 19.0, 9.6, "GroupGuarantee",
            ["+guarantee_id: bigint", "+group_id: FK", "+borrower_id: FK", "+guarantee_share_pct", "+verifyConsentSignature()"],
            fc=LBLUE, ec=BLUE, fs=7.4)
    uml_box(ax, T, B, R2, 18.0, 9.8, "Loan",
            ["+loan_id: bigint", "+principal_amount: decimal", "+status: varchar", "+submitForScoring()", "+disburse()"],
            fc=LBLUE, ec=BLUE, fs=7.4)
    uml_box(ax, T, C, R2, 19.0, 8.6, "CreditScore",
            ["+score_id: bigint", "+dti_ratio: decimal", "+verdict: varchar", "+rule_version: varchar"],
            fc=LBLUE, ec=BLUE, fs=7.4)
    uml_box(ax, T, A, R3, 19.0, 8.6, "CollateralAsset",
            ["+asset_id: bigint", "+webp_uri: varchar", "+sha256_hash: char(64)", "+verifyDigest()"],
            fc=LBLUE, ec=BLUE, fs=7.4)
    uml_box(ax, T, B, R3, 18.0, 8.6, "AmortizationSchedule",
            ["+schedule_id: bigint", "+installment_amount: decimal", "+schedule_type: varchar", "+generate()"],
            fc=LBLUE, ec=BLUE, fs=7.2)
    uml_box(ax, T, C, R3, 19.0, 9.4, "ApprovalLog",
            ["+log_id: bigint", "+maker_id: bigint", "+checker_id: bigint", "+ed25519_sig: varchar", "+assertMakerCheckerSoD()"],
            fc=LBLUE, ec=BLUE, fs=7.3)
    uml_box(ax, T, A, R4, 19.0, 8.6, "AuditLog",
            ["+audit_id: bigint", "+prev_hash: char(64)", "+event_hash: char(64)", "+appendChainedEvent()"],
            fc="#ede9fe", ec=PURPLE, fs=7.4)
    uml_box(ax, T, B, R4, 18.0, 8.6, "Repayment",
            ["+repayment_id: bigint", "+idempotency_key: uuid", "+amount: decimal", "+syncIdempotent()"],
            fc=LBLUE, ec=BLUE, fs=7.4)
    uml_box(ax, T, C, R4, 19.0, 7.6, "ReconBatch",
            ["+batch_id: bigint", "+status: varchar", "+reconcile()"], fc=LBLUE, ec=BLUE)

    # Strategy cluster
    SX = [70.8, 83.0, 94.6]
    uml_box(ax, T, 82.8, 52.0, 25.6, 8.4, "ScoringStrategy",
            ["+calculateDTI(borrower, loan, strategy): decimal", "+getRuleVersion(): string"],
            fc=LPURPLE, ec=PURPLE, stereotype="<<interface>>", fs=7.2)
    uml_box(ax, T, SX[0], 41.5, 10.2, 6.2, "StandardDTI", ["+calculateDTI()"],
            fc=LPURPLE, ec=PURPLE, header_h=2.9, fs=7.4, name_fs=8.2)
    uml_box(ax, T, SX[1], 41.5, 10.2, 6.2, "GroupGuarantee\nDTI", ["+calculateDTI()"],
            fc=LPURPLE, ec=PURPLE, header_h=3.5, fs=7.4, name_fs=7.8)
    uml_box(ax, T, SX[2], 41.5, 10.2, 6.2, "SeasonalCashFlow\nDTI", ["+calculateDTI()"],
            fc=LPURPLE, ec=PURPLE, header_h=3.5, fs=7.4, name_fs=7.6)
    add_text(ax, T, 83.0, 34.6, "GoF Strategy Pattern", fs=9.0, bold=True, color=PURPLE)
    add_text(ax, T, 83.0, 32.4, "Interchangeable, versioned DTI algorithms", fs=7.4, color=PURPLE)

    uml_box(ax, T, 83.5, 25.0, 23.0, 6.0, "ScheduleFactory",
            ["+create(principal, rate, tenor, type)"], fc=LTEAL, ec=TEAL, header_h=2.7, fs=7.2)

    # Observer pattern note (AuditLog class is in the domain grid)
    box(ax, T, 72.0, 8.6, 23.0, 8.2,
        "Observer Pattern\nLedgerSubject notifies AuditObserver\non every loan / repayment commit;\nAuditLog.appendChainedEvent() writes\nSHA-256(prev_hash || event_data)",
        fc="#f7f3ff", ec=PURPLE, lw=1.4, fs=7.2, color="#3c1f78", ls="--")

    def cdia(x, y, filled=True, color=BLUE):
        s = 0.62
        verts = [(x, y + s), (x + s * 1.1, y), (x, y - s), (x - s * 1.1, y)]
        ax.add_patch(Polygon(verts, closed=True, fc=color if filled else WHITE, ec=color, lw=1.4, zorder=6))

    # Associations
    arrow(ax, [(10.0, R1 - 4.4), (10.0, R2 + 4.8)], color=BLUE)
    elabel(ax, T, 11.3, 46.9, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 11.3, 45.2, "0..*", fs=6.8, color=BLUE, bg="white")
    arrow(ax, [(28.0, R1 - 3.8), (28.0, 47.0), (17.0, 47.0), (17.0, R2 + 4.8)], color=BLUE)
    cdia(35.0, R1 - 3.8, filled=False, color=BLUE)
    arrow(ax, [(35.0, R1 - 3.8), (35.0, R2 + 4.9)], color=BLUE)
    elabel(ax, T, 36.1, 47.6, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 36.3, 45.4, "0..*", fs=6.8, color=BLUE, bg="white")
    # Borrower -> Loan far-left route (non-crossing)
    arrow(ax, [(A - 9.5, R1), (1.2, R1), (1.2, 33.4), (23.0, 33.4), (23.0, 37.0), (B - 9.0, 37.0)],
          color=BLUE)
    elabel(ax, T, 2.2, 42.0, "applies", fs=6.6, color=BLUE, bg="white", rotation=90)
    # Loan compositions
    cdia(28.0, R2 - 4.9, filled=True, color=NAVY)
    arrow(ax, [(28.0, R2 - 4.9), (28.0, 32.0), (12.0, 32.0), (12.0, R3 + 4.3)], color=BLUE)
    elabel(ax, T, 29.3, 33.8, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 16.5, 31.1, "0..*", fs=6.8, color=BLUE, bg="white")
    cdia(33.0, R2 - 4.9, filled=True, color=NAVY)
    arrow(ax, [(33.0, R2 - 4.9), (33.0, R3 + 4.3)], color=BLUE)
    elabel(ax, T, 34.2, 33.5, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 35.0, 31.7, "1..*", fs=6.8, color=BLUE, bg="white")
    cdia(37.0, R2 - 4.9, filled=True, color=NAVY)
    arrow(ax, [(37.0, R2 - 4.9), (37.0, 32.4), (53.5, 32.4), (53.5, R3 + 4.7)], color=BLUE)
    cdia(42.0, R2, filled=True, color=NAVY)
    arrow(ax, [(42.0, R2), (C - 9.5, R2)], color=BLUE)
    # LoanStrategy -> Loan and CreditScore
    arrow(ax, [(48.0, R1 - 4.4), (48.0, 46.2), (37.5, 46.2), (37.5, R2 + 4.9)], color=BLUE)
    elabel(ax, T, 42.5, 46.9, "1 : 0..*", fs=6.6, color=BLUE, bg="white")
    arrow(ax, [(58.0, R1 - 4.4), (58.0, R2 + 4.3)], color=BLUE)
    elabel(ax, T, 59.4, 46.8, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 59.8, 44.6, "0..*", fs=6.8, color=BLUE, bg="white")
    # CreditScore uses ScoringStrategy
    arrow(ax, [(52.0, R2 + 4.3), (52.0, 46.5), (67.5, 46.5), (67.5, 52.0), (70.0, 52.0)],
          color=PURPLE, dashed=True)
    elabel(ax, T, 60.5, 45.4, "uses", fs=6.6, color=PURPLE, bg="white")
    # Realizations
    for x in SX:
        arrow(ax, [(x, 47.8), (x, 44.6)], color=PURPLE, dashed=True, ms=12)
    # Amortization -> Repayment -> ReconBatch
    arrow(ax, [(33.0, R3 - 4.3), (33.0, R4 + 4.3)], color=BLUE)
    elabel(ax, T, 34.2, 21.3, "1", fs=6.8, color=BLUE, bg="white")
    elabel(ax, T, 34.8, 18.6, "0..*", fs=6.8, color=BLUE, bg="white")
    arrow(ax, [(B + 9.0, R4), (C - 9.5, R4)], color=BLUE)
    # ScheduleFactory -> AmortizationSchedule
    arrow(ax, [(83.5, 22.0), (83.5, 20.4), (42.8, 20.4), (42.8, 24.5), (42.0, 24.5)],
          color=TEAL, dashed=True)
    elabel(ax, T, 79.0, 21.3, "creates", fs=6.6, color=TEAL, bg="white")
    # legend
    add_text(ax, T, 50.0, 2.4,
             "Composition = filled diamond (Loan owns Collateral, Score, Approval, Schedule)   |   Aggregation = hollow diamond (Group backs Loan)   |   Realization = dashed line to ScoringStrategy",
             fs=7.4, color=GREY)
    return finish(fig, T, "fig3_uml_class")


# --------------------------------------------------------------------------------------
# Figure 4: SD-01 Sequence Diagram + AD-01 Activity Diagram (side by side)
# --------------------------------------------------------------------------------------
def fig4_seq_and_activity():
    fig, ax, T = new_fig("Figure 4 - Behavioral UML Suite: SD-01 Offline Sync Sequence & AD-01 Repayment Reconciliation Activity", fs=15)
    # panel frames
    box(ax, T, 0.8, 3.0, 48.4, 55.6, "", fc="white", ec="#cbd5e1", lw=1.2, rounding=0.8, z=0)
    box(ax, T, 50.8, 0.4, 48.4, 58.2, "", fc="white", ec="#cbd5e1", lw=1.2, rounding=0.8, z=0)
    add_text(ax, T, 25.0, 56.9, "SD-01: Offline Event Sync (Sequence Diagram)", fs=10.2, bold=True, color=NAVY)
    add_text(ax, T, 75.0, 56.9, "AD-01: Offline Repayment & Parallel Auto-Recon (Activity Diagram)", fs=9.4, bold=True, color=NAVY)

    # ---------------- SD-01 ----------------
    px = [6.5, 14.3, 22.1, 29.9, 37.7, 45.5]
    pnames = ["Field App\n(Offline Edge)", "Sync\nGateway", "Idempotency\nCache", "Strategy\nEngine", "Ledger", "AuditLog"]
    for x, nm in zip(px, pnames):
        boxc(ax, T, x, 53.3, 7.0, 4.0, nm, fc=LBLUE, ec=BLUE, lw=1.4, fs=7.0, bold=True, color=NAVY)
        ax.plot([x, x], [5.4, 51.3], color="#94a3b8", lw=1.0, linestyle=(0, (4, 3)), zorder=1)
    # activation bars
    for i, (x, y0, y1) in enumerate([(px[1], 7.4, 43.0), (px[2], 34.2, 36.6), (px[3], 24.0, 29.4),
                                     (px[4], 17.2, 22.6), (px[5], 10.4, 15.8)]):
        ax.add_patch(Rectangle((x - 0.38, y0), 0.76, y1 - y0, fc=LTEAL, ec=TEAL, lw=0.8, zorder=3))
    # note
    box(ax, T, 3.0, 45.2, 23.5, 4.6,
        "Offline command appended to SQLCipher log:\nUUID idempotency_key + SHA-256 payload\n(buffers up to 14 days offline)",
        fc=LAMBER, ec=AMBER, lw=1.2, fs=6.7, color="#5c3d00", rounding=0.4, z=4)

    def msg(x1, x2, y, text, color=GREY, dashed=False, fs=6.3, dx=0.0):
        arrow(ax, [(x1, y), (x2, y)], color=color, lw=1.4, dashed=dashed, ms=11)
        elabel(ax, T, (x1 + x2) / 2 + dx, y + 0.85, text, fs=fs, color=color, bg="white")

    msg(px[0], px[1], 42.0, "POST /api/v1/mfi/sync/events\n(batch + Ed25519 signature)", color=NAVY)
    msg(px[1], px[2], 38.4, "check idempotency_key (UUID)", color=GREY)
    msg(px[2], px[1], 35.2, "new / duplicate status", color=GREY, dashed=True)
    # self message on Sync Gateway
    arrow(ax, [(px[1], 32.6), (px[1] + 3.2, 32.6), (px[1] + 3.2, 31.0), (px[1], 31.0)], color=NAVY, lw=1.4, ms=11)
    elabel(ax, T, px[1] + 4.3, 31.8, "verify sig", fs=6.2, color=NAVY, bg="white")
    msg(px[1], px[3], 28.2, "run ScoringStrategy.calculateDTI()", color=BLUE)
    msg(px[3], px[1], 25.0, "DTI ratio, verdict, rule_version", color=BLUE, dashed=True)
    msg(px[1], px[4], 21.8, "post ledger entries", color=GREY)
    msg(px[4], px[1], 18.6, "commit acknowledged", color=GREY, dashed=True)
    msg(px[1], px[5], 15.4, "append SHA-256(prev_hash || event)", color=PURPLE)
    msg(px[5], px[1], 12.2, "audit_id + event_hash", color=PURPLE, dashed=True)
    msg(px[1], px[0], 8.6, "202 Accepted\n(processed_count, duplicate_count)", color=GREEN, dashed=True)

    # ---------------- AD-01 ----------------
    cx = 75.0
    def circ(x, y, label):
        ax.add_patch(Circle((x, y), 0.75, fc=INK, ec=INK, zorder=5))
        add_text(ax, T, x + 1.4, y, label, fs=7.4, bold=True, color=INK, ha="left")

    circ(cx, 53.4, "Start")
    boxc(ax, T, cx, 49.0, 36.0, 3.8, "Validate receipt fields & compute SHA-256 payload hash",
         fc=LBLUE, ec=BLUE, fs=7.4)
    boxc(ax, T, cx, 43.7, 38.0, 3.8, "Append OfflineCommand (UUID idempotency key) to SQLCipher queue",
         fc=LBLUE, ec=BLUE, fs=7.4)
    boxc(ax, T, cx, 38.4, 38.0, 3.8, "Sync Gateway verifies Ed25519 signature & deduplicates UUID",
         fc=LTEAL, ec=TEAL, fs=7.4)
    arrow(ax, [(cx, 52.65), (cx, 50.9)], color=GREY, lw=1.5)
    arrow(ax, [(cx, 47.1), (cx, 45.6)], color=GREY, lw=1.5)
    arrow(ax, [(cx, 41.8), (cx, 40.3)], color=GREY, lw=1.5)
    # fork bar
    fy = 34.6
    ax.plot([62.0, 88.0], [fy, fy], color=INK, lw=3.6, solid_capstyle="butt", zorder=4)
    add_text(ax, T, 89.2, fy, "Fork\n(parallel)", fs=6.9, bold=True, color=INK, ha="left")
    arrow(ax, [(cx, 36.5), (cx, fy)], color=GREY, lw=1.5)
    # parallel branches
    lx, rx = 63.0, 87.0
    boxc(ax, T, lx, 29.3, 19.0, 4.4, "Update local borrower balance\n& issue digital receipt",
         fc=LGREEN, ec=GREEN, fs=7.2)
    boxc(ax, T, rx, 29.3, 19.0, 4.4, "Match repayment against\ncentral amortization schedule",
         fc=LGREEN, ec=GREEN, fs=7.2)
    arrow(ax, [(lx, fy), (lx, 31.5)], color=GREY, lw=1.5)
    arrow(ax, [(rx, fy), (rx, 31.5)], color=GREY, lw=1.5)
    # join bar
    jy = 24.1
    arrow(ax, [(lx, 27.1), (lx, jy)], color=GREY, lw=1.5)
    arrow(ax, [(rx, 27.1), (rx, jy)], color=GREY, lw=1.5)
    ax.plot([62.0, 88.0], [jy, jy], color=INK, lw=3.6, solid_capstyle="butt", zorder=4)
    add_text(ax, T, 89.2, jy, "Join\n(AND)", fs=6.9, bold=True, color=INK, ha="left")
    # XOR decision
    diamond(ax, T, cx, 19.6, 17.0, 4.6, "XOR: Matched?", fc=LGREEN, ec=GREEN, lw=2.2, fs=7.8, bold=True,
            color="#14532d")
    arrow(ax, [(cx, jy), (cx, 21.9)], color=GREY, lw=1.5)
    # outcomes
    boxc(ax, T, 62.0, 12.4, 19.5, 4.6, "tbl_recon_batches\nstatus = matched\nnotify borrower", fc=LGREEN, ec=GREEN, fs=7.2)
    boxc(ax, T, 88.0, 12.4, 19.5, 4.6, "tbl_recon_batches\nstatus = discrepancy\nTreasury review", fc=LRED, ec=RED, fs=7.2)
    arrow(ax, [(cx - 8.5, 19.6), (62.0, 19.6), (62.0, 14.7)], color=GREEN, lw=1.6)
    elabel(ax, T, 64.6, 20.5, "Matched", fs=6.8, color=GREEN, bold=True)
    arrow(ax, [(cx + 8.5, 19.6), (88.0, 19.6), (88.0, 14.7)], color=RED, lw=1.6)
    elabel(ax, T, 86.0, 20.5, "Discrepancy", fs=6.8, color=RED, bold=True)
    # audit
    boxc(ax, T, cx, 5.8, 38.0, 3.8, "Append SHA-256 hash-chained AuditLog entry", fc="#ede9fe", ec=PURPLE, fs=7.4)
    arrow(ax, [(62.0, 10.1), (62.0, 8.4), (71.5, 8.4), (71.5, 7.7)], color=GREY, lw=1.5)
    arrow(ax, [(88.0, 10.1), (88.0, 8.4), (78.5, 8.4), (78.5, 7.7)], color=GREY, lw=1.5)
    # end
    ax.add_patch(Circle((cx, 1.8), 0.75, fc=INK, ec=INK, zorder=5))
    add_text(ax, T, cx + 1.4, 1.8, "End", fs=7.4, bold=True, color=INK, ha="left")
    arrow(ax, [(cx, 3.9), (cx, 2.55)], color=GREY, lw=1.5)
    return finish(fig, T, "fig4_seq_and_activity")


# --------------------------------------------------------------------------------------
# Figure 5: SM-01 Loan Lifecycle State-Machine Diagram with Maker-Checker SoD guard
# --------------------------------------------------------------------------------------
def fig5_loan_statemachine():
    fig, ax, T = new_fig("Figure 5 - SM-01 Loan Lifecycle State-Machine Diagram with Maker-Checker SoD Guards")
    top_y = 48.0
    states = [
        (10.0, 15.0, "Draft", "(offline origination)"),
        (28.0, 15.0, "Synced", "(202 idempotent)"),
        (46.0, 15.0, "Scored", "(rule_version pinned)"),
        (64.5, 17.0, "PendingApproval", "(Maker submitted)"),
        (89.5, 15.0, "Approved", "(Checker signed)"),
    ]
    for x, w, nm, sub in states:
        boxc(ax, T, x, top_y, w, 8.0, f"{nm}\n{sub}", fc=LBLUE, ec=BLUE, lw=1.8, fs=8.4, bold=False)
    # initial pseudo-state
    ax.add_patch(Circle((10.0, 56.0), 0.65, fc=INK, ec=INK, zorder=5))
    add_text(ax, T, 7.6, 56.0, "start", fs=7.4, bold=True, color=INK, ha="right")
    arrow(ax, [(10.0, 55.35), (10.0, 52.0)], color=INK, lw=1.6)

    def tlabel(x, y, text, color=GREY, fc="white", ec="none", fs=7.2, bold=False):
        add_text(ax, T, x, y, text, fs=fs, bold=bold, color=color, z=8,
                 bbox=dict(boxstyle="round,pad=0.28", fc=fc, ec=ec, lw=1.0))

    arrow(ax, [(17.5, top_y), (20.5, top_y)], color=GREY, lw=1.8)
    tlabel(19.0, 54.2, "offline origination\ncomplete; sync 202\n(UUID deduplicated)")
    arrow(ax, [(35.5, top_y), (38.5, top_y)], color=GREY, lw=1.8)
    tlabel(37.0, 54.2, "Strategy/Rules DTI\nexecuted; rule_version\npinned to tbl_loans")
    arrow(ax, [(53.5, top_y), (56.0, top_y)], color=GREY, lw=1.8)
    tlabel(55.0, 54.2, "above auto-approve\nthreshold -> escalate\n(else auto-approve)")
    arrow(ax, [(73.0, top_y), (82.0, top_y)], color=GREEN, lw=2.1)
    tlabel(77.5, 54.3, "[maker_id != checker_id]\nEd25519 signature recorded", color="#14532d",
           fc=LGREEN, ec=GREEN, fs=7.2, bold=True)

    # SoD guard callout beneath the guarded transition
    box(ax, T, 64.0, 37.8, 27.0, 3.4,
        "SoD guard: same user submitting Maker + Checker -> HTTP 403 Forbidden",
        fc=LRED, ec=RED, lw=1.4, fs=7.3, bold=True, color="#7b1d16", rounding=0.5)
    arrow(ax, [(77.5, 41.2), (77.5, 45.3)], color=RED, lw=1.4, dashed=True, ms=11)

    # Approved -> Active
    arrow(ax, [(89.5, top_y - 4.0), (89.5, 31.0)], color=GREY, lw=1.8)
    tlabel(82.0, 33.3, "disburse loan +\nScheduleFactory\namortization persisted", fs=7.0)

    # Active
    boxc(ax, T, 89.5, 27.0, 17.0, 8.0, "Active\n(disbursed / amortizing)", fc=LGREEN, ec=GREEN, lw=1.8, fs=8.2)
    # Closed and Defaulted
    boxc(ax, T, 70.0, 9.0, 15.0, 8.0, "Closed\n(final installment\nreconciled)", fc=LGREEN, ec=GREEN, lw=1.8, fs=8.2)
    boxc(ax, T, 91.0, 9.0, 16.0, 8.0, "Defaulted\n(overdue > policy\nlimit / write-off)", fc=LRED, ec=RED, lw=1.8,
         fs=8.0, color="#7b1d16")
    arrow(ax, [(86.0, 23.0), (86.0, 19.2), (70.0, 19.2), (70.0, 13.0)], color=GREEN, lw=1.9)
    tlabel(77.8, 20.8, "final installment\nreconciled", color=GREEN, fs=7.0)
    arrow(ax, [(92.0, 23.0), (92.0, 13.0)], color=RED, lw=1.9)
    tlabel(79.5, 15.4, "overdue > policy limit /\ncommittee write-off", color=RED, fs=7.0)

    # Invariants / guard panel on the left
    box(ax, T, 3.0, 1.8, 56.0, 38.4, "", fc="#f8fafc", ec="#94a3b8", lw=1.3, rounding=0.8, z=1)
    add_text(ax, T, 31.0, 37.5, "Guards, Invariants & Audit Controls", fs=10.0, bold=True, color=NAVY)
    lines = [
        "1.  Maker-Checker SoD: PendingApproval -> Approved requires maker_id != checker_id;",
        "     same-user approval is rejected with HTTP 403 Forbidden and logged.",
        "2.  Deferred cryptographic approval: Maker and Checker Ed25519 signatures are stored",
        "     in tbl_approval_logs (ed25519_sig) with non-repudiation.",
        "3.  Every state transition appends SHA-256(prev_hash || event_data) to tbl_audit_logs.",
        "4.  Active self-loop: each synced offline repayment auto-reconciles against",
        "     tbl_amortization_schedules and records matched / discrepancy in tbl_recon_batches.",
        "5.  Closed and Defaulted are terminal states; records are retained for 7 years",
        "     for Central Bank audit export (GET /api/v1/mfi/audit/export).",
        "6.  Rejected path: incomplete KYC, quorum < 3, or DTI > ceiling (HTTP 422) exits early.",
    ]
    for i, ln in enumerate(lines):
        add_text(ax, T, 5.2, 34.4 - i * 2.45, ln, fs=7.7, color=INK, ha="left")
    # self-loop on Active (left side)
    arrow(ax, [(81.0, 28.6), (77.0, 28.6), (77.0, 25.4), (81.0, 25.4)], color=GREEN, lw=1.6)
    elabel(ax, T, 74.3, 27.0, "repayment\nsynced\n(auto-recon)", fs=6.6, color=GREEN, bold=True, bg="white")
    return finish(fig, T, "fig5_loan_statemachine")


# --------------------------------------------------------------------------------------
# Figure 6: Normalized 3NF/BCNF ERD (12 tables)
# --------------------------------------------------------------------------------------
def erd_table(ax, T, cx, cy, w, name, cols, header_fc=NAVY, ec=BLUE, fs=6.8):
    header_h = 2.5
    row_h = 1.42
    h = header_h + row_h * len(cols)
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(Rectangle((x0, y0), w, h, fc=WHITE, ec=ec, lw=1.5, zorder=2))
    ax.add_patch(Rectangle((x0, y0 + h - header_h), w, header_h, fc=header_fc, ec=header_fc, lw=1.5, zorder=3))
    add_text(ax, T, cx, y0 + h - header_h / 2, name, fs=8.4, bold=True, color="white", z=7)
    for i, col in enumerate(cols):
        ry = y0 + h - header_h - row_h * (i + 0.5)
        if i > 0:
            ax.plot([x0, x0 + w], [ry + row_h / 2, ry + row_h / 2], color="#cbd5e1", lw=0.7, zorder=4)
        tag, rest = col
        if tag:
            add_text(ax, T, x0 + 0.7, ry, tag, fs=fs, bold=True, color=PURPLE if tag == "PK" else TEAL,
                     ha="left", z=7)
        add_text(ax, T, x0 + 2.7, ry, rest, fs=fs, color=INK, ha="left", z=7)
    return {"x0": x0, "x1": x0 + w, "y0": y0, "y1": y0 + h, "cx": cx, "cy": cy, "w": w, "h": h}


def fig6_erd_3nf():
    fig, ax, T = new_fig("Figure 6 - Normalized 3NF/BCNF ERD (12 Tables, Topic Card 06 MFI)")
    W = 18.0
    CX = [12.0, 37.0, 62.0, 87.0]
    RY = [50.0, 34.5, 17.5]
    tables = {}
    tables["tbl_borrowers"] = erd_table(ax, T, CX[0], RY[0], W, "tbl_borrowers", [
        ("PK", "borrower_id  BIGINT"),
        ("", "full_name  VARCHAR(150)"),
        ("", "kyc_status  VARCHAR(20)"),
    ], header_fc=NAVY)
    tables["tbl_groups"] = erd_table(ax, T, CX[1], RY[0], W, "tbl_groups", [
        ("PK", "group_id  BIGINT"),
        ("", "min_quorum  SMALLINT"),
    ], header_fc=NAVY)
    tables["tbl_loan_strategies"] = erd_table(ax, T, CX[2], RY[0], W, "tbl_loan_strategies", [
        ("PK", "strategy_id  BIGINT"),
        ("", "strategy_type  VARCHAR(30)"),
        ("", "dti_threshold  DECIMAL(5,2)"),
        ("", "rule_version  VARCHAR(20)"),
    ], header_fc=NAVY)
    tables["tbl_audit_logs"] = erd_table(ax, T, CX[3], RY[0], W, "tbl_audit_logs", [
        ("PK", "audit_id  BIGINT"),
        ("", "prev_hash  CHAR(64)"),
        ("", "event_hash  CHAR(64)"),
        ("", "created_at  TIMESTAMP"),
    ], header_fc=PURPLE, ec=PURPLE)

    tables["tbl_group_guarantees"] = erd_table(ax, T, CX[0], RY[1], W, "tbl_group_guarantees", [
        ("PK", "guarantee_id  BIGINT"),
        ("FK", "group_id  -> tbl_groups"),
        ("FK", "borrower_id  -> tbl_borrowers"),
        ("", "guarantee_share_pct  DEC(5,2)"),
    ], header_fc=NAVY)
    tables["tbl_loans"] = erd_table(ax, T, CX[1], RY[1], W, "tbl_loans", [
        ("PK", "loan_id  BIGINT"),
        ("FK", "borrower_id  -> tbl_borrowers"),
        ("FK", "group_id  -> tbl_groups"),
        ("FK", "strategy_id  -> tbl_loan_strategies"),
        ("", "principal_amount  DEC(12,2)"),
        ("", "status  VARCHAR(20)"),
    ], header_fc=NAVY)
    tables["tbl_credit_scores"] = erd_table(ax, T, CX[2], RY[1], W, "tbl_credit_scores", [
        ("PK", "score_id  BIGINT"),
        ("FK", "loan_id  -> tbl_loans"),
        ("FK", "strategy_id  -> tbl_loan_strategies"),
        ("", "dti_ratio  DECIMAL(5,2)"),
        ("", "verdict  VARCHAR(10)"),
    ], header_fc=NAVY)
    tables["tbl_approval_logs"] = erd_table(ax, T, CX[3], RY[1], W, "tbl_approval_logs", [
        ("PK", "log_id  BIGINT"),
        ("FK", "loan_id  -> tbl_loans"),
        ("", "maker_id  BIGINT"),
        ("", "checker_id  BIGINT  <> maker"),
        ("", "ed25519_sig  VARCHAR(128)"),
    ], header_fc=NAVY)

    tables["tbl_collateral_assets"] = erd_table(ax, T, CX[0], RY[2], W, "tbl_collateral_assets", [
        ("PK", "asset_id  BIGINT"),
        ("FK", "loan_id  -> tbl_loans"),
        ("", "webp_uri  VARCHAR(255)"),
        ("", "sha256_hash  CHAR(64)"),
    ], header_fc=NAVY)
    tables["tbl_amortization_schedules"] = erd_table(ax, T, CX[1], RY[2], W, "tbl_amortization_schedules", [
        ("PK", "schedule_id  BIGINT"),
        ("FK", "loan_id  -> tbl_loans"),
        ("", "installment_amount  DEC(10,2)"),
        ("", "schedule_type  VARCHAR(10)"),
    ], header_fc=NAVY)
    tables["tbl_repayments"] = erd_table(ax, T, CX[2], RY[2], W, "tbl_repayments", [
        ("PK", "repayment_id  BIGINT"),
        ("FK", "loan_id  -> tbl_loans"),
        ("FK", "schedule_id  -> tbl_amortization"),
        ("FK", "batch_id  -> tbl_recon_batches"),
        ("", "idempotency_key  CHAR(36) UQ"),
        ("", "amount  DECIMAL(10,2)"),
    ], header_fc=NAVY)
    tables["tbl_recon_batches"] = erd_table(ax, T, CX[3], RY[2], W, "tbl_recon_batches", [
        ("PK", "batch_id  BIGINT"),
        ("", "status  VARCHAR(20)"),
    ], header_fc=NAVY)

    def T_(n):
        return tables[n]

    def card(x, y, s, color=BLUE, fs=6.6):
        elabel(ax, T, x, y, s, fs=fs, color=color, bold=True, bg="white")

    # 1 borrowers -> group_guarantees
    b, gg = T_("tbl_borrowers"), T_("tbl_group_guarantees")
    arrow(ax, [(10.0, b["y0"]), (10.0, gg["y1"])], color=BLUE)
    card(11.2, 45.4, "1")
    card(11.3, 40.0, "0..*")
    # 2 groups -> group_guarantees (outer-left non-crossing route)
    g = T_("tbl_groups")
    arrow(ax, [(30.0, g["y1"]), (30.0, 56.5), (1.5, 56.5), (1.5, 34.2), (gg["x0"], 34.2)], color=BLUE)
    card(15.0, 57.35, "contains (1 : 0..*)", fs=6.5)
    # 3 groups -> loans
    ln = T_("tbl_loans")
    arrow(ax, [(35.0, g["y0"]), (35.0, ln["y1"])], color=BLUE)
    card(36.2, 46.6, "1")
    card(36.3, 41.5, "0..*")
    # 4 borrowers -> loans (gap channel)
    arrow(ax, [(b["x1"], 52.0), (25.5, 52.0), (25.5, 35.5), (ln["x0"], 35.5)], color=BLUE)
    card(22.0, 52.95, "1")
    card(26.7, 36.5, "0..*")
    # 5 loan_strategies -> loans
    ls = T_("tbl_loan_strategies")
    arrow(ax, [(ls["x0"], 49.0), (49.6, 49.0), (49.6, 36.2), (ln["x1"], 36.2)], color=BLUE)
    card(51.0, 50.3, "1")
    card(47.6, 37.2, "0..*")
    # 6 loan_strategies -> credit_scores
    cs = T_("tbl_credit_scores")
    arrow(ax, [(64.0, ls["y0"]), (64.0, cs["y1"])], color=BLUE)
    card(65.2, 44.7, "1")
    card(65.4, 40.7, "0..*")
    # 7 loans -> credit_scores
    arrow(ax, [(ln["x1"], 34.0), (cs["x0"], 34.0)], color=BLUE)
    card(47.2, 34.95, "1")
    card(51.2, 34.95, "0..*")
    # 8 loans -> collateral_assets
    ca = T_("tbl_collateral_assets")
    arrow(ax, [(31.0, ln["y0"]), (31.0, 25.6), (12.0, 25.6), (12.0, ca["y1"])], color=BLUE)
    card(32.2, 27.8, "1")
    card(13.3, 22.7, "0..*")
    # 9 loans -> amortization_schedules
    am = T_("tbl_amortization_schedules")
    arrow(ax, [(37.0, ln["y0"]), (37.0, am["y1"])], color=NAVY)
    card(38.2, 27.6, "1")
    card(39.4, 23.4, "1..*")
    # 10 loans -> approval_logs
    ap = T_("tbl_approval_logs")
    arrow(ax, [(44.0, ln["y0"]), (44.0, 26.2), (84.0, 26.2), (84.0, ap["y0"])], color=BLUE)
    card(45.3, 27.2, "1")
    card(84.9, 28.7, "0..*")
    # 11 amortization -> repayments
    rp = T_("tbl_repayments")
    arrow(ax, [(am["x1"], 17.0), (rp["x0"], 17.0)], color=BLUE)
    card(47.2, 17.9, "1")
    card(51.3, 17.9, "0..*")
    # 12 recon_batches -> repayments
    rb = T_("tbl_recon_batches")
    arrow(ax, [(rb["x0"], 17.0), (rp["x1"], 17.0)], color=BLUE)
    card(76.8, 17.9, "1")
    card(72.4, 17.9, "0..*")
    # audit note
    add_text(ax, T, 87.0, 42.6, "append-only, no FK (SHA-256 hash chain)", fs=6.9, color=PURPLE, style="italic")
    # bottom legend
    box(ax, T, 3.0, 1.6, 94.0, 7.0,
        "3NF / BCNF: 12 tables - every non-key attribute is fully functionally dependent on the whole primary key and nothing but the key.\n"
        "PK = primary key (purple)   |   FK = foreign key (teal)   |   cardinality 1 : 0..*   |   UQ = unique idempotency key   |   DEC = DECIMAL\n"
        "tbl_audit_logs is a standalone append-only immutable ledger (prev_hash -> event_hash, no FK) retained 7 years for Central Bank audit export.",
        fc=LTEAL, ec=TEAL, lw=1.4, fs=7.6, color="#0b3d3a", rounding=0.6)
    return finish(fig, T, "fig6_erd_3nf")


# --------------------------------------------------------------------------------------
# Figure 7: Offline-First Edge & Multi-AZ Cloud Architecture
# --------------------------------------------------------------------------------------
def fig7_cloud_architecture():
    fig, ax, T = new_fig("Figure 7 - Offline-First Edge & Multi-AZ Cloud Deployment Architecture (D9 & D13)")

    def panel(x0, y0, x1, y1, title, fc="#f8fafc", ec=NAVY):
        ax.add_patch(FancyBboxPatch((x0, y0), x1 - x0, y1 - y0,
                                    boxstyle="round,pad=0,rounding_size=0.8",
                                    fc=fc, ec=ec, lw=1.5, zorder=0))
        add_text(ax, T, (x0 + x1) / 2, y1 - 2.0, title, fs=9.6, bold=True, color=NAVY)

    # Panels
    panel(2.0, 6.0, 22.0, 55.5, "Field Edge (Offline-First)")
    panel(28.0, 6.0, 44.0, 55.5, "Internet Perimeter")
    panel(50.0, 12.0, 74.0, 55.5, "Kubernetes Cluster\n(Stateless Pods, HPA >= 70% CPU)")
    panel(80.0, 2.0, 98.0, 55.5, "Multi-AZ Data Tier")

    # Edge contents
    boxc(ax, T, 12.0, 48.0, 17.0, 5.4, "Field Officer Mobile App\n(Offline Mode)", fc=LBLUE, ec=BLUE, fs=7.6, bold=True)
    db(ax, T, 12.0, 39.0, 17.0, 6.6, "SQLCipher AES-256\nLocal Store (14-day event log)", fc=LTEAL, ec=TEAL, fs=7.2)
    arrow(ax, [(12.0, 45.3), (12.0, 42.3)], color=GREY, lw=1.5)
    elabel(ax, T, 15.4, 43.8, "append event", fs=6.2, color=GREY)
    boxc(ax, T, 7.8, 25.0, 8.0, 6.0, "WebP Collateral\nCapture <= 500 KB\n+ SHA-256 hash", fc=LBLUE, ec=BLUE, fs=6.5)
    boxc(ax, T, 16.2, 25.0, 8.0, 6.0, "Hardware Ed25519\nKeystore + TEE\nBiometrics", fc=LBLUE, ec=BLUE, fs=6.5)
    # merge WebP + Keystore into SQLCipher bottom
    ax.plot([7.8, 7.8], [28.0, 32.0], color=GREY, lw=1.4, zorder=3)
    ax.plot([16.2, 16.2], [28.0, 32.0], color=GREY, lw=1.4, zorder=3)
    ax.plot([7.8, 16.2], [32.0, 32.0], color=GREY, lw=1.4, zorder=3)
    arrow(ax, [(12.0, 32.0), (12.0, 35.7)], color=GREY, lw=1.5)
    box(ax, T, 3.5, 10.6, 17.0, 5.0,
        "NFR-01: >= 14 days offline queue\nNFR-03: AES-256 at rest, TLS 1.3 + pinning",
        fc=LAMBER, ec=AMBER, lw=1.2, fs=6.5, color="#5c3d00", rounding=0.5)

    # Perimeter contents
    boxc(ax, T, 36.0, 46.5, 14.0, 6.0, "TLS 1.3 + Certificate\nPinning + mTLS", fc=LAMBER, ec=AMBER, fs=7.2)
    boxc(ax, T, 36.0, 35.5, 14.0, 6.0, "WAF Rate Limit\n100 req/min/IP", fc=LRED, ec=RED, fs=7.2)
    boxc(ax, T, 36.0, 24.5, 14.0, 6.0, "Load Balancer\nHTTPS /api/v1/mfi", fc=LBLUE, ec=BLUE, fs=7.2)
    arrow(ax, [(36.0, 43.5), (36.0, 38.5)], color=GREY, lw=1.5)
    arrow(ax, [(36.0, 32.5), (36.0, 27.5)], color=GREY, lw=1.5)
    # Edge -> TLS
    arrow(ax, [(20.5, 48.0), (29.0, 48.0)], color=NAVY, lw=1.8)
    elabel(ax, T, 25.0, 49.2, "HTTPS batch\nsync / retry", fs=6.3, color=NAVY, bold=True)

    # K8s pods
    pods = [
        (46.0, "sync-gateway Pod\nIdempotency Cache + back-pressure", LBLUE, BLUE),
        (36.5, "underwriting-engine Pod\nScoringStrategy + ScheduleFactory", LBLUE, BLUE),
        (27.0, "recon-service Pod\nAuto-Recon Matching", LBLUE, BLUE),
        (17.5, "audit-service Pod\nSHA-256 Hash Chain + Export", "#ede9fe", PURPLE),
    ]
    for y, txt, fc, ec in pods:
        boxc(ax, T, 62.0, y, 20.0, 6.0, txt, fc=fc, ec=ec, fs=7.0)
    # LB -> K8s branch bus
    arrow(ax, [(43.0, 24.5), (47.5, 24.5)], color=NAVY, lw=1.8)
    ax.plot([47.5, 47.5], [17.5, 46.0], color=NAVY, lw=1.8, zorder=3)
    for y, _, _, _ in pods:
        arrow(ax, [(47.5, y), (52.0, y)], color=NAVY, lw=1.5)
    elabel(ax, T, 45.3, 25.8, "routes", fs=6.0, color=NAVY, bold=True)
    # Data access bus in gap
    boxc(ax, T, 77.2, 32.5, 4.4, 32.0, "PgBouncer Pooler\n+ S3 Signed-URL\nGateway (TLS 1.3)",
         fc=LTEAL, ec=TEAL, fs=6.6, bold=True, color="#0b3d3a", rounding=0.6)
    for y, _, _, _ in pods:
        arrow(ax, [(72.0, y), (75.0, y)], color=GREY, lw=1.4, ms=10)

    # Data tier
    db(ax, T, 89.0, 46.0, 15.5, 7.2, "PostgreSQL Primary\nAZ-A | 3NF/BCNF Schema", fc=LBLUE, ec=BLUE, fs=6.8)
    db(ax, T, 89.0, 35.0, 15.5, 7.2, "PostgreSQL Standby\nAZ-B | Patroni Failover", fc=LBLUE, ec=BLUE, fs=6.8)
    arrow(ax, [(89.0, 42.4), (89.0, 38.6)], color=BLUE, lw=1.5, both=True)
    elabel(ax, T, 89.0, 40.5, "streaming replication", fs=6.1, color=BLUE)
    db(ax, T, 89.0, 22.0, 16.0, 8.0, "S3 / MinIO Bucket (AES-256)\nWebP <= 500 KB | 15-min\nsigned URLs | 7-year retention",
       fc=LTEAL, ec=TEAL, fs=6.6)
    arrow(ax, [(89.0, 31.4), (89.0, 26.0)], color=TEAL, lw=1.4, dashed=True)
    elabel(ax, T, 89.0, 28.7, "WAL / audit archive", fs=6.1, color=TEAL)
    box(ax, T, 81.0, 9.2, 16.0, 4.6, "RPO < 5 min   |   RTO < 30 min\nPatroni automated failover",
        fc=LGREEN, ec=GREEN, lw=1.2, fs=6.6, color="#14532d", rounding=0.5)
    # Bus -> Primary / S3
    arrow(ax, [(79.4, 46.0), (81.25, 46.0)], color=GREY, lw=1.6, ms=11)
    arrow(ax, [(79.4, 22.5), (81.0, 22.5)], color=GREY, lw=1.6, ms=11)
    elabel(ax, T, 89.0, 15.3, "SQL / TLS 1.3   |   signed URL media access", fs=6.4, color=GREY)

    # Central Bank Regulator
    boxc(ax, T, 62.0, 5.0, 34.0, 6.4,
         "Central Bank Regulator\nImmutable SHA-256 audit export | 7-year retention",
         fc="#ede9fe", ec=PURPLE, lw=1.6, fs=7.2, color="#3c1f78", bold=True)
    arrow(ax, [(62.0, 14.5), (62.0, 8.2)], color=PURPLE, lw=1.6)
    elabel(ax, T, 64.0, 11.0, "GET /api/v1/mfi/audit/export  (CSV / JSON / PDF)", fs=6.6, color=PURPLE,
           bold=True, ha="left")
    return finish(fig, T, "fig7_cloud_architecture")


# --------------------------------------------------------------------------------------
# Zoom callouts (presentation-ready)
# --------------------------------------------------------------------------------------
def big_table(ax, T, cx, cy, w, name, cols, header_h=3.6, row_h=2.5, fs=8.8,
              header_fc=NAVY, ec=BLUE):
    h = header_h + row_h * len(cols)
    x0, y0 = cx - w / 2, cy - h / 2
    ax.add_patch(Rectangle((x0, y0), w, h, fc=WHITE, ec=ec, lw=2.0, zorder=2))
    ax.add_patch(Rectangle((x0, y0 + h - header_h), w, header_h, fc=header_fc, ec=header_fc, lw=2.0, zorder=3))
    add_text(ax, T, cx, y0 + h - header_h / 2, name, fs=11.5, bold=True, color="white", z=7)
    for i, (tag, rest) in enumerate(cols):
        ry = y0 + h - header_h - row_h * (i + 0.5)
        if i > 0:
            ax.plot([x0, x0 + w], [ry + row_h / 2, ry + row_h / 2], color="#cbd5e1", lw=0.9, zorder=4)
        if tag:
            add_text(ax, T, x0 + 1.1, ry, tag, fs=fs, bold=True,
                     color=PURPLE if tag == "PK" else TEAL, ha="left", z=7)
        add_text(ax, T, x0 + 4.2, ry, rest, fs=fs, color=INK, ha="left", z=7)
    return {"x0": x0, "x1": x0 + w, "y0": y0, "y1": y0 + h, "cx": cx, "cy": cy}


def zoom_bpmn_bottleneck():
    fig, ax, T = new_fig("Zoom-In: As-Is Bottlenecks vs. To-Be Automated Gateways (BPMN D4)")
    # As-Is panel
    box(ax, T, 2.0, 6.0, 46.0, 48.0, "", fc="#fff5f4", ec=RED, lw=1.8, rounding=0.9, z=0)
    add_text(ax, T, 25.0, 51.4, "AS-IS (Paper + Manual Re-Entry)", fs=12.5, bold=True, color=RED)
    asis = [
        ("Paper loan application, KYC & collateral photos", LAMBER, AMBER, 1.4),
        ("BOTTLENECK: Manual branch data re-entry\n(10-day approval delay)", LRED, RED, 2.4),
        ("BOTTLENECK: Branch-specific DTI spreadsheet\n(~18% scoring variance across branches)", LRED, RED, 2.4),
        ("BOTTLENECK: Manual end-of-week reconciliation\n(3-5 day reconciliation lag)", LRED, RED, 2.4),
    ]
    ys = [43.5, 34.2, 24.9, 15.6]
    for (txt, fc, ec, lw), y in zip(asis, ys):
        boxc(ax, T, 25.0, y, 40.0, 7.0, txt, fc=fc, ec=ec, lw=lw, fs=9.6,
             bold=(ec == RED), color="#7b1d16" if ec == RED else "#5c3d00")
    for i in range(3):
        arrow(ax, [(25.0, ys[i] - 3.5), (25.0, ys[i + 1] + 3.5)], color=RED, lw=2.0, ms=15)

    # To-Be panel
    box(ax, T, 52.0, 6.0, 46.0, 48.0, "", fc="#f4fbf6", ec=GREEN, lw=1.8, rounding=0.9, z=0)
    add_text(ax, T, 75.0, 51.4, "TO-BE (Offline-First + Automated)", fs=12.5, bold=True, color=GREEN)
    tobe = [
        ("T-01: Offline KYC, Group Consent & WebP Collateral\n(SQLCipher edge queue, up to 14 days offline)", LBLUE, BLUE, 1.5),
        ("Idempotent Sync Gateway (UUID + Ed25519 + mTLS)\n<= 24 hours origination-to-approval post-sync", LBLUE, BLUE, 1.5),
        ("Green XOR Gateway: Auto-Approve vs. Checker Escalation\n100% standardized Strategy/Rules DTI engine", LGREEN, GREEN, 2.2),
        ("Automated Same-Day Reconciliation\nXOR Matched / Discrepancy -> AND Close Recon Batch", LGREEN, GREEN, 2.2),
    ]
    yt = [43.5, 34.2, 24.9, 15.6]
    for i, ((txt, fc, ec, lw), y) in enumerate(zip(tobe, yt)):
        if i == 2:
            diamond(ax, T, 75.0, y, 40.0, 8.2, txt, fc=fc, ec=ec, lw=lw, fs=8.8, bold=True, color="#14532d")
        else:
            boxc(ax, T, 75.0, y, 40.0, 7.0, txt, fc=fc, ec=ec, lw=lw, fs=9.4,
                 bold=(ec == GREEN), color="#14532d" if ec == GREEN else INK)
    arrows_yt = [(43.5 - (4.1 if False else 0), 0)]
    # vertical connectors between To-Be nodes
    arrow(ax, [(75.0, 40.0), (75.0, 38.3)], color=GREEN, lw=1.8, ms=13)
    arrow(ax, [(75.0, 30.7), (75.0, 29.1)], color=GREEN, lw=1.8, ms=13)
    arrow(ax, [(75.0, 20.8), (75.0, 19.1)], color=GREEN, lw=1.8, ms=13)

    # KPI strip
    box(ax, T, 2.0, 0.8, 96.0, 4.0,
        "KPI DELTA:   10-day approval delay  ->  <= 24 hours post-sync   |   ~18% branch DTI variance  ->  100% standardized   |   3-5 day manual recon  ->  automated same-day",
        fc=LGREEN, ec=GREEN, lw=1.5, fs=9.0, bold=True, color="#14532d", rounding=0.5)
    return finish(fig, T, "zoom_bpmn_bottleneck")


def zoom_erd_guarantees():
    fig, ax, T = new_fig("Zoom-In: Group Guarantee & Loan Linkage in 3NF/BCNF (D8)")
    b = big_table(ax, T, 18.0, 48.0, 29.0, "tbl_borrowers", [
        ("PK", "borrower_id  BIGINT"),
        ("", "full_name  VARCHAR(150)"),
        ("", "kyc_status  pending|verified|rejected"),
    ], header_h=3.6, row_h=2.6, fs=8.6)
    g = big_table(ax, T, 53.0, 48.0, 26.0, "tbl_groups", [
        ("PK", "group_id  BIGINT"),
        ("", "min_quorum  SMALLINT CHECK 3..50"),
    ], header_h=3.6, row_h=2.6, fs=8.6)
    gg = big_table(ax, T, 38.0, 29.5, 36.0, "tbl_group_guarantees", [
        ("PK", "guarantee_id  BIGINT"),
        ("FK", "group_id  -> tbl_groups"),
        ("FK", "borrower_id  -> tbl_borrowers"),
        ("", "guarantee_share_pct  DECIMAL(5,2) CHECK 1..100"),
    ], header_h=3.8, row_h=2.6, fs=8.4)
    ln = big_table(ax, T, 80.0, 29.5, 32.0, "tbl_loans", [
        ("PK", "loan_id  BIGINT"),
        ("FK", "borrower_id  -> tbl_borrowers"),
        ("FK", "group_id  -> tbl_groups"),
        ("FK", "strategy_id  -> tbl_loan_strategies"),
        ("", "status  draft..defaulted"),
    ], header_h=3.8, row_h=2.6, fs=8.4)
    # borrowers -> group_guarantees
    arrow(ax, [(9.0, b["y0"]), (9.0, 39.8), (24.0, 39.8), (24.0, gg["y1"])], color=BLUE, lw=2.0, ms=15)
    add_text(ax, T, 10.5, 41.0, "1", fs=10.5, bold=True, color=BLUE)
    add_text(ax, T, 25.5, 37.5, "0..*", fs=10.5, bold=True, color=BLUE)
    # groups -> group_guarantees
    arrow(ax, [(48.0, g["y0"]), (48.0, gg["y1"])], color=BLUE, lw=2.0, ms=15)
    add_text(ax, T, 49.5, 42.3, "1", fs=10.5, bold=True, color=BLUE)
    add_text(ax, T, 49.5, 37.4, "0..*", fs=10.5, bold=True, color=BLUE)
    # groups -> loans
    arrow(ax, [(g["x1"], 48.0), (90.0, 48.0), (90.0, ln["y1"])], color=BLUE, lw=2.0, ms=15)
    add_text(ax, T, 67.0, 49.4, "1", fs=10.5, bold=True, color=BLUE)
    add_text(ax, T, 91.5, 40.5, "0..*", fs=10.5, bold=True, color=BLUE)
    # borrowers -> loans
    arrow(ax, [(24.0, b["y0"]), (24.0, 40.8), (66.5, 40.8), (66.5, 32.5), (ln["x0"], 32.5)],
          color=BLUE, lw=2.0, ms=15)
    add_text(ax, T, 25.5, 41.6, "1", fs=10.5, bold=True, color=BLUE)
    add_text(ax, T, 61.6, 33.5, "0..*", fs=10.5, bold=True, color=BLUE)
    # rules panel
    box(ax, T, 3.0, 1.6, 94.0, 14.2, "", fc=LAMBER, ec=AMBER, lw=1.6, rounding=0.8, z=1)
    add_text(ax, T, 50.0, 13.4, "Integrity & Business Rules (3NF / BCNF)", fs=11.0, bold=True, color="#5c3d00")
    rules = [
        "1.  tbl_group_guarantees resolves the many-to-many Borrower <-> Group guarantee link; guarantee_share_pct must be > 0 and <= 100.",
        "2.  tbl_groups.min_quorum must be between 3 and 50; a loan submitted with quorum < 3 is rejected with HTTP 422 Unprocessable Entity.",
        "3.  tbl_loans references borrower_id, group_id and strategy_id; status is constrained to draft | synced | scored | pending | approved | active | closed | defaulted.",
        "4.  BCNF: every determinant is a candidate key - group attributes live only in tbl_groups, and guarantee share lives only in tbl_group_guarantees (no transitive dependency).",
    ]
    for i, r in enumerate(rules):
        add_text(ax, T, 5.2, 9.8 - i * 2.35, r, fs=8.3, color="#3d2c00", ha="left")
    return finish(fig, T, "zoom_erd_guarantees")


def zoom_sod_state():
    fig, ax, T = new_fig("Zoom-In: Maker-Checker Segregation of Duties - SM-01 SoD Guard (D7)")
    boxc(ax, T, 21.0, 42.0, 30.0, 11.0, "PendingApproval\nMaker submits loan\n+ Ed25519 signature", fc=LBLUE, ec=BLUE,
         lw=2.2, fs=11.0, bold=True, color=NAVY)
    boxc(ax, T, 79.0, 42.0, 30.0, 11.0, "Approved\nChecker counter-signs\n+ Ed25519 signature", fc=LGREEN, ec=GREEN,
         lw=2.2, fs=11.0, bold=True, color="#14532d")
    arrow(ax, [(36.0, 42.0), (64.0, 42.0)], color=GREEN, lw=3.0, ms=20)
    add_text(ax, T, 50.0, 47.2, "[maker_id != checker_id]", fs=12.5, bold=True, color="#14532d", z=9,
             bbox=dict(boxstyle="round,pad=0.45", fc=LGREEN, ec=GREEN, lw=1.8))
    add_text(ax, T, 50.0, 43.6, "Checker must be a different identity", fs=9.6, color="#14532d", bold=True)
    # blocked path
    arrow(ax, [(18.0, 36.5), (18.0, 28.5)], color=RED, lw=2.4, dashed=True, ms=18)
    boxc(ax, T, 29.0, 22.5, 42.0, 11.0,
         "BLOCKED: same user as Maker + Checker\nHTTP 403 Forbidden (SoD violation)\nViolation appended to hash-chained AuditLog",
         fc=LRED, ec=RED, lw=2.6, fs=9.8, bold=True, color="#7b1d16")
    # allowed path
    arrow(ax, [(79.0, 36.5), (79.0, 28.0)], color=GREEN, lw=2.4, ms=18)
    boxc(ax, T, 79.0, 22.5, 34.0, 11.0,
         "ALLOWED: distinct Checker\nLoan -> Approved -> Active\nScheduleFactory amortization persisted",
         fc=LGREEN, ec=GREEN, lw=2.2, fs=9.8, bold=True, color="#14532d")
    # bottom control cards
    cards = [
        ("Maker Control", "Maker signs payload with device\nEd25519 key; recorded in\ntbl_approval_logs.maker_id", LBLUE, BLUE),
        ("Checker Control", "Checker role (Risk & Credit\nCommittee) must differ from Maker;\ntable CHECK maker_id <> checker_id", LGREEN, GREEN),
        ("Audit & Test Evidence", "TC-05: same user submits Maker\n& Checker -> HTTP 403 SoD\nviolation logged and hash-chained", "#ede9fe", PURPLE),
        ("API Contract", "POST /api/v1/mfi/underwriting/\napprove records Checker approval\nand returns 403 on same user", LAMBER, AMBER),
    ]
    xs = [13.0, 38.0, 63.0, 88.0]
    for (title, body, fc, ec), x in zip(cards, xs):
        boxc(ax, T, x, 7.2, 23.0, 11.0, "", fc=fc, ec=ec, lw=1.5, rounding=0.6)
        add_text(ax, T, x, 11.2, title, fs=9.4, bold=True, color=NAVY)
        add_text(ax, T, x, 6.9, body, fs=7.9, color=INK)
    return finish(fig, T, "zoom_sod_state")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    funcs = [
        fig1_sdlc_roadmap,
        fig2a_as_is_bpmn,
        fig2b_to_be_bpmn,
        fig3_uml_class,
        fig4_seq_and_activity,
        fig5_loan_statemachine,
        fig6_erd_3nf,
        fig7_cloud_architecture,
        zoom_bpmn_bottleneck,
        zoom_erd_guarantees,
        zoom_sod_state,
    ]
    for fn in funcs:
        out = fn()
        print(f"wrote {out.name} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
