#!/usr/bin/env python3
"""
Generate a publication-grade, IEEE/KiCad-style engineering Schematic Diagram
for the 4-Player First-Responder Quiz Lockout System (Course 240-228 Assignment 2,
Student ID 6810110571 Sec 02) matching the physical breadboard and stimulus.v 100%.

Outputs:
  - schematic.png (300 DPI high-resolution raster for reports)
  - schematic.svg (lossless scalable vector)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.path import Path as MplPath

OUT_DIR = Path(__file__).resolve().parent
OUT_PNG = OUT_DIR / "schematic.png"
OUT_SVG = OUT_DIR / "schematic.svg"

# Engineering color palette (clean KiCad-inspired schematic theme on crisp white)
C_BG       = "#FFFFFF"
C_BORDER   = "#1E293B"
C_WIRE     = "#0F4C81"   # Classic CAD schematic signal blue
C_PWR      = "#B91C1C"   # Power (+12V / +5V) crimson
C_GND      = "#1E293B"   # Ground dark slate
C_FB       = "#7C3AED"   # Lockout feedback / clk_latch distinct violet-indigo
C_COMP     = "#111827"   # Component outline ink
C_COMP_BG  = "#FFFDF7"   # Warm subtle cream IC body fill (classic KiCad yellow-ivory)
C_PIN      = "#991B1B"   # Pin number accent red-brown
C_NET      = "#0369A1"   # Net label cyan-blue
C_NOTE     = "#475569"   # Secondary technical note gray
C_ZONE_BG  = "#F8FAFC"   # Subtle block grouping tint


# -----------------------------------------------------------------------------
# Reusable IEEE / KiCad Schematic Drawing Primitives
# -----------------------------------------------------------------------------

def wire(ax, pts, color=C_WIRE, lw=1.7, ls="-", z=3):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs, ys, color=color, linewidth=lw, linestyle=ls, solid_capstyle="round", solid_joinstyle="round", zorder=z)


def dot(ax, x, y, color=C_WIRE, r=0.075, z=6):
    ax.add_patch(mpatches.Circle((x, y), r, facecolor=color, edgecolor="none", zorder=z))


def gnd_symbol(ax, x, y, scale=1.0, z=5):
    """Draw standard 3-bar IEEE GND symbol hanging down from (x, y)."""
    wire(ax, [(x, y), (x, y - 0.28 * scale)], color=C_GND, lw=1.6, z=z)
    for idx, half_w in enumerate([0.24, 0.15, 0.06]):
        yy = y - (0.28 + idx * 0.09) * scale
        wire(ax, [(x - half_w * scale, yy), (x + half_w * scale, yy)], color=C_GND, lw=1.7, z=z)


def pwr_flag(ax, x, y, label="+5V", direction="up", color=C_PWR, z=5):
    """Draw standard power rail bar flag."""
    if direction == "up":
        wire(ax, [(x, y), (x, y + 0.30)], color=color, lw=1.7, z=z)
        wire(ax, [(x - 0.22, y + 0.30), (x + 0.22, y + 0.30)], color=color, lw=2.3, z=z)
        ax.text(x, y + 0.39, label, ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=color, zorder=z + 1)
    else:
        wire(ax, [(x, y), (x, y - 0.30)], color=color, lw=1.7, z=z)
        wire(ax, [(x - 0.22, y - 0.30), (x + 0.22, y - 0.30)], color=color, lw=2.3, z=z)
        ax.text(x, y - 0.40, label, ha="center", va="top", fontsize=8.5, fontweight="bold", color=color, zorder=z + 1)


def resistor_h(ax, x1, x2, y, ref="", val="", z=5):
    """Draw IEEE zig-zag horizontal resistor between x1 and x2 at y."""
    mid = (x1 + x2) / 2.0
    body_w = 0.84
    bx1, bx2 = mid - body_w / 2.0, mid + body_w / 2.0
    wire(ax, [(x1, y), (bx1, y)], color=C_COMP, lw=1.6, z=z)
    wire(ax, [(bx2, y), (x2, y)], color=C_COMP, lw=1.6, z=z)

    n_peaks = 6
    xs = [bx1]
    ys = [y]
    step = body_w / (n_peaks + 1)
    amp = 0.16
    for k in range(1, n_peaks + 1):
        xs.append(bx1 + k * step)
        ys.append(y + (amp if k % 2 == 1 else -amp))
    xs.append(bx2)
    ys.append(y)
    ax.plot(xs, ys, color=C_COMP, lw=1.7, solid_joinstyle="miter", zorder=z + 1)

    if ref:
        ax.text(mid, y + 0.24, ref, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color=C_COMP, zorder=z + 2)
    if val:
        ax.text(mid, y - 0.24, val, ha="center", va="top", fontsize=7.2, color=C_NOTE, zorder=z + 2)


def capacitor_v(ax, x, y_top, y_bot, ref="", val="0.1µF\n(104)", label_side="right", z=5):
    """Draw non-polarized vertical capacitor between y_top and y_bot at x."""
    mid = (y_top + y_bot) / 2.0
    gap = 0.11
    pw = 0.26
    wire(ax, [(x, y_top), (x, mid + gap / 2)], color=C_COMP, lw=1.6, z=z)
    wire(ax, [(x, mid - gap / 2), (x, y_bot)], color=C_COMP, lw=1.6, z=z)
    wire(ax, [(x - pw, mid + gap / 2), (x + pw, mid + gap / 2)], color=C_COMP, lw=2.3, z=z + 1)
    wire(ax, [(x - pw, mid - gap / 2), (x + pw, mid - gap / 2)], color=C_COMP, lw=2.3, z=z + 1)

    if label_side == "right":
        ax.text(x + 0.34, mid + 0.12, ref, ha="left", va="bottom", fontsize=8.0, fontweight="bold", color=C_COMP, zorder=z + 2)
        ax.text(x + 0.34, mid + 0.05, val, ha="left", va="top", fontsize=7.0, color=C_NOTE, zorder=z + 2)
    else:
        ax.text(x - 0.34, mid + 0.12, ref, ha="right", va="bottom", fontsize=8.0, fontweight="bold", color=C_COMP, zorder=z + 2)
        ax.text(x - 0.34, mid + 0.05, val, ha="right", va="top", fontsize=7.0, color=C_NOTE, zorder=z + 2)


def pushbutton_h(ax, x_left, x_right, y, ref="", subtitle="", accent="#111827", z=5):
    """Draw momentary SPST NO tactile pushbutton horizontally from x_left to x_right."""
    mid = (x_left + x_right) / 2.0
    t1, t2 = mid - 0.32, mid + 0.32
    wire(ax, [(x_left, y), (t1, y)], color=C_COMP, lw=1.6, z=z)
    wire(ax, [(t2, y), (x_right, y)], color=C_COMP, lw=1.6, z=z)
    ax.add_patch(mpatches.Circle((t1, y), 0.065, facecolor="white", edgecolor=C_COMP, lw=1.5, zorder=z + 2))
    ax.add_patch(mpatches.Circle((t2, y), 0.065, facecolor="white", edgecolor=C_COMP, lw=1.5, zorder=z + 2))
    # Movable actuator bar above contacts
    wire(ax, [(t1 - 0.04, y + 0.19), (t2 + 0.04, y + 0.19)], color=C_COMP, lw=2.0, z=z + 2)
    wire(ax, [(mid, y + 0.19), (mid, y + 0.36)], color=C_COMP, lw=1.8, z=z + 2)
    wire(ax, [(mid - 0.14, y + 0.36), (mid + 0.14, y + 0.36)], color=accent, lw=2.8, z=z + 3)

    ax.text(mid, y + 0.43, ref, ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=C_COMP, zorder=z + 3)
    if subtitle:
        ax.text(mid, y - 0.16, subtitle, ha="center", va="top", fontsize=7.0, color=accent if accent != "#111827" else C_NOTE, fontweight="bold", zorder=z + 3)


def not_gate(ax, cx, cy, ref="", p_in="", p_out="", scale=1.0, z=5):
    """
    Draw IEEE Inverter (NOT) gate centered around (cx, cy).
    Returns (in_x, in_y), (out_x, out_y).
    """
    w = 0.72 * scale
    h = 0.68 * scale
    r_bub = 0.10 * scale
    x0 = cx - w / 2.0
    x_tip = cx + w / 2.0
    verts = [(x0, cy - h / 2), (x0, cy + h / 2), (x_tip, cy), (x0, cy - h / 2)]
    poly = mpatches.Polygon(verts[:-1], closed=True, facecolor=C_COMP_BG, edgecolor=C_COMP, lw=1.8, zorder=z)
    ax.add_patch(poly)
    bub_x = x_tip + r_bub
    ax.add_patch(mpatches.Circle((bub_x, cy), r_bub, facecolor="white", edgecolor=C_COMP, lw=1.7, zorder=z + 1))

    in_x = x0 - 0.25 * scale
    out_x = bub_x + r_bub + 0.22 * scale
    wire(ax, [(in_x, cy), (x0, cy)], color=C_COMP, lw=1.5, z=z)
    wire(ax, [(bub_x + r_bub, cy), (out_x, cy)], color=C_COMP, lw=1.5, z=z)

    if p_in:
        ax.text(x0 - 0.08, cy + 0.07, str(p_in), ha="right", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if p_out:
        ax.text(bub_x + r_bub + 0.07, cy + 0.07, str(p_out), ha="left", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if ref:
        ax.text(cx, cy + h / 2 + 0.08, ref, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=C_COMP, zorder=z + 2)

    return (in_x, cy), (out_x, cy)


def or_gate(ax, cx, cy, ref="", pin_a="", pin_b="", pin_y="", scale=1.0, z=5):
    """
    Draw IEEE 2-input OR gate centered around (cx, cy).
    Returns (in_a_xy, in_b_xy, out_xy).
    """
    w = 0.96 * scale
    h = 0.78 * scale
    x0 = cx - w / 2.0
    x1 = cx + w / 2.0
    y_top = cy + h / 2.0
    y_bot = cy - h / 2.0

    # Curved IEEE OR path
    verts = [
        (x0, y_bot),
        (x0 + 0.44 * w, y_bot), (x0 + 0.80 * w, y_bot + 0.14 * h), (x1, cy),
        (x0 + 0.80 * w, y_top - 0.14 * h), (x0 + 0.44 * w, y_top), (x0, y_top),
        (x0 + 0.24 * w, cy + 0.25 * h), (x0 + 0.24 * w, cy - 0.25 * h), (x0, y_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    patch = mpatches.PathPatch(MplPath(verts, codes), facecolor=C_COMP_BG, edgecolor=C_COMP, lw=1.8, zorder=z)
    ax.add_patch(patch)

    ya = cy + 0.23 * h
    yb = cy - 0.23 * h
    in_x = x0 - 0.24 * scale
    out_x = x1 + 0.24 * scale
    # Extend input stubs slightly into concave back curve
    wire(ax, [(in_x, ya), (x0 + 0.14 * w, ya)], color=C_COMP, lw=1.5, z=z - 1)
    wire(ax, [(in_x, yb), (x0 + 0.14 * w, yb)], color=C_COMP, lw=1.5, z=z - 1)
    wire(ax, [(x1, cy), (out_x, cy)], color=C_COMP, lw=1.5, z=z)

    if pin_a:
        ax.text(x0 - 0.04, ya + 0.06, str(pin_a), ha="right", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if pin_b:
        ax.text(x0 - 0.04, yb - 0.06, str(pin_b), ha="right", va="top", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if pin_y:
        ax.text(x1 + 0.06, cy + 0.06, str(pin_y), ha="left", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if ref:
        ax.text(cx + 0.04, y_top + 0.07, ref, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=C_COMP, zorder=z + 2)

    return (in_x, ya), (in_x, yb), (out_x, cy)


def and_gate(ax, cx, cy, ref="", pin_a="", pin_b="", pin_y="", scale=1.0, z=5):
    """
    Draw IEEE 2-input AND gate (D-shaped) centered around (cx, cy).
    Returns (in_a_xy, in_b_xy, out_xy).
    """
    w = 0.92 * scale
    h = 0.78 * scale
    r = h / 2.0
    x0 = cx - w / 2.0
    x_arc = cx + w / 2.0 - r
    x1 = cx + w / 2.0
    y_top = cy + r
    y_bot = cy - r

    # D-shape polygon using smooth semicircle samples
    angles = np.linspace(-np.pi / 2, np.pi / 2, 32)
    arc_pts = [(x_arc + r * np.cos(a), cy + r * np.sin(a)) for a in angles]
    pts = [(x0, y_bot), (x_arc, y_bot)] + arc_pts + [(x_arc, y_top), (x0, y_top)]
    poly = mpatches.Polygon(pts, closed=True, facecolor=C_COMP_BG, edgecolor=C_COMP, lw=1.8, zorder=z)
    ax.add_patch(poly)

    ya = cy + 0.23 * h
    yb = cy - 0.23 * h
    in_x = x0 - 0.24 * scale
    out_x = x1 + 0.24 * scale
    wire(ax, [(in_x, ya), (x0, ya)], color=C_COMP, lw=1.5, z=z)
    wire(ax, [(in_x, yb), (x0, yb)], color=C_COMP, lw=1.5, z=z)
    wire(ax, [(x1, cy), (out_x, cy)], color=C_COMP, lw=1.5, z=z)

    if pin_a:
        ax.text(x0 - 0.05, ya + 0.06, str(pin_a), ha="right", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if pin_b:
        ax.text(x0 - 0.05, yb - 0.06, str(pin_b), ha="right", va="top", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if pin_y:
        ax.text(x1 + 0.06, cy + 0.06, str(pin_y), ha="left", va="bottom", fontsize=7.2, fontweight="bold", color=C_PIN, zorder=z + 2)
    if ref:
        ax.text(cx - 0.04, y_top + 0.07, ref, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=C_COMP, zorder=z + 2)

    return (in_x, ya), (in_x, yb), (out_x, cy)


def led_h(ax, x_anode, x_cathode, y, ref="", color_hex="#DC2626", color_name="Red", z=5):
    """Draw horizontal LED diode with photon arrows pointing up-right."""
    mid = (x_anode + x_cathode) / 2.0
    tw = 0.34
    th = 0.34
    x1 = mid - tw / 2.0
    x2 = mid + tw / 2.0

    wire(ax, [(x_anode, y), (x1, y)], color=C_COMP, lw=1.6, z=z)
    wire(ax, [(x2, y), (x_cathode, y)], color=C_COMP, lw=1.6, z=z)

    tri = mpatches.Polygon([(x1, y - th / 2), (x1, y + th / 2), (x2, y)], closed=True, facecolor=color_hex, edgecolor=C_COMP, lw=1.6, alpha=0.88, zorder=z + 1)
    ax.add_patch(tri)
    wire(ax, [(x2, y - th / 2), (x2, y + th / 2)], color=C_COMP, lw=2.1, z=z + 2)

    # Photon emission arrows
    for dx in (-0.06, 0.12):
        ax.annotate(
            "",
            xy=(mid + dx + 0.20, y + 0.42),
            xytext=(mid + dx, y + 0.20),
            arrowprops=dict(arrowstyle="->", color=color_hex, lw=1.3, mutation_scale=8),
            zorder=z + 3,
        )

    ax.text(x1 - 0.04, y + 0.14, "+", ha="right", va="bottom", fontsize=7.5, fontweight="bold", color=C_PWR, zorder=z + 3)
    ax.text(x2 + 0.04, y + 0.14, "−", ha="left", va="bottom", fontsize=7.5, fontweight="bold", color=C_GND, zorder=z + 3)
    ax.text(mid, y - 0.26, f"{ref} ({color_name})", ha="center", va="top", fontsize=7.5, fontweight="bold", color=C_COMP, zorder=z + 3)


def npn_bjt(ax, cx, cy, ref="Q1", part="BC547 (NPN)", z=5):
    """
    Draw standard IEEE NPN BJT transistor centered at (cx, cy).
    Returns (base_xy, collector_xy, emitter_xy).
    """
    r = 0.46
    ax.add_patch(mpatches.Circle((cx, cy), r, facecolor=C_COMP_BG, edgecolor=C_COMP, lw=1.7, zorder=z))
    # Vertical base bar
    bx = cx - 0.14
    wire(ax, [(bx, cy - 0.26), (bx, cy + 0.26)], color=C_COMP, lw=2.4, z=z + 1)
    # Base lead
    base_x = cx - 0.68
    wire(ax, [(base_x, cy), (bx, cy)], color=C_COMP, lw=1.6, z=z + 1)
    # Collector lead
    col_x, col_y = cx + 0.22, cy + 0.66
    wire(ax, [(bx, cy + 0.11), (col_x, cy + 0.34), (col_x, col_y)], color=C_COMP, lw=1.6, z=z + 1)
    # Emitter lead with outward NPN arrow
    emi_x, emi_y = cx + 0.22, cy - 0.66
    wire(ax, [(bx, cy - 0.11), (emi_x, cy - 0.34), (emi_x, emi_y)], color=C_COMP, lw=1.6, z=z + 1)
    ax.annotate(
        "",
        xy=(emi_x, cy - 0.34),
        xytext=(bx + 0.08, cy - 0.16),
        arrowprops=dict(arrowstyle="-|>", color=C_COMP, lw=1.6, mutation_scale=11),
        zorder=z + 3,
    )

    # Pin numbers & C/B/E labels
    ax.text(cx - r - 0.08, cy + 0.14, "2 (B)", ha="right", va="bottom", fontsize=7.0, fontweight="bold", color=C_PIN, zorder=z + 3)
    ax.text(col_x + 0.12, cy + 0.44, "1 (C)", ha="left", va="center", fontsize=7.0, fontweight="bold", color=C_PIN, zorder=z + 3)
    ax.text(emi_x + 0.12, cy - 0.56, "3 (E)", ha="left", va="center", fontsize=7.0, fontweight="bold", color=C_PIN, zorder=z + 3)
    ax.text(cx + 0.54, cy + 0.08, ref, ha="left", va="bottom", fontsize=8.0, fontweight="bold", color=C_COMP, zorder=z + 3)
    ax.text(cx + 0.54, cy - 0.02, part, ha="left", va="top", fontsize=7.0, color=C_NOTE, zorder=z + 3)

    return (base_x, cy), (col_x, col_y), (emi_x, emi_y)


def buzzer_v(ax, cx, cy, ref="BZ1", label="Active\nBuzzer 5V", label_side="left", z=5):
    """Draw vertical schematic buzzer symbol. Returns (plus_top_xy, minus_bot_xy)."""
    r = 0.40
    ax.add_patch(mpatches.Circle((cx, cy), r, facecolor="#FEF3C7", edgecolor=C_COMP, lw=1.8, zorder=z))
    ax.add_patch(mpatches.Circle((cx, cy), 0.12, facecolor=C_COMP, edgecolor="none", zorder=z + 1))
    # Acoustic wave arcs on right
    for rad in (0.54, 0.67):
        arc = mpatches.Arc((cx, cy), rad * 2, rad * 2, theta1=-35, theta2=35, color="#D97706", lw=1.5, zorder=z + 1)
        ax.add_patch(arc)

    top_y = cy + 0.62
    bot_y = cy - 0.62
    wire(ax, [(cx, cy + r), (cx, top_y)], color=C_PWR, lw=1.7, z=z)
    wire(ax, [(cx, cy - r), (cx, bot_y)], color=C_COMP, lw=1.7, z=z)

    ax.text(cx + 0.14, cy + r + 0.11, "+", ha="left", va="center", fontsize=9.0, fontweight="bold", color=C_PWR, zorder=z + 2)
    ax.text(cx + 0.14, cy - r - 0.11, "−", ha="left", va="center", fontsize=9.0, fontweight="bold", color=C_GND, zorder=z + 2)
    if label_side == "left":
        ax.text(cx - 0.56, cy + 0.12, ref, ha="right", va="bottom", fontsize=8.2, fontweight="bold", color=C_COMP, zorder=z + 2)
        ax.text(cx - 0.56, cy + 0.02, label, ha="right", va="top", fontsize=7.2, color=C_NOTE, zorder=z + 2)
    else:
        ax.text(cx + 0.78, cy + 0.12, ref, ha="left", va="bottom", fontsize=8.2, fontweight="bold", color=C_COMP, zorder=z + 2)
        ax.text(cx + 0.78, cy + 0.02, label, ha="left", va="top", fontsize=7.2, color=C_NOTE, zorder=z + 2)

    return (cx, top_y), (cx, bot_y)


def group_box(ax, x, y, w, h, title, title_align="left", z=1):
    rect = mpatches.FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.14",
        facecolor=C_ZONE_BG,
        edgecolor="#CBD5E1",
        linestyle="--",
        linewidth=1.0,
        zorder=z,
    )
    ax.add_patch(rect)
    if title_align == "right":
        ax.text(x + w - 0.18, y + h - 0.14, title, ha="right", va="top", fontsize=7.8, fontweight="bold", color="#334155", zorder=z + 1)
    else:
        ax.text(x + 0.18, y + h - 0.14, title, ha="left", va="top", fontsize=7.8, fontweight="bold", color="#334155", zorder=z + 1)


def net_tag(ax, x, y, text, color=C_NET, ha="center", va="bottom", z=7):
    ax.text(
        x, y, text,
        ha=ha, va=va,
        fontsize=7.6,
        fontweight="bold",
        fontfamily="DejaVu Sans Mono",
        color=color,
        bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.88),
        zorder=z,
    )


# -----------------------------------------------------------------------------
# Main Schematic Composition
# -----------------------------------------------------------------------------

FONT_SCALE = 1.22


def draw_schematic() -> None:
    W, H = 28.5, 16.5
    fig, ax = plt.subplots(figsize=(20, 11.6), dpi=300)
    fig.patch.set_facecolor(C_BG)
    ax.set_facecolor(C_BG)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")

    plt.rcParams.update({"font.family": "DejaVu Sans"})

    # =========================================================================
    # 0. ISO/KiCad Outer Engineering Sheet Frame + Zone Reference Ticks
    # =========================================================================
    ax.add_patch(mpatches.Rectangle((0.30, 0.30), W - 0.60, H - 0.60, fill=False, edgecolor=C_BORDER, lw=2.0, zorder=10))
    ax.add_patch(mpatches.Rectangle((0.55, 0.55), W - 1.10, H - 1.10, fill=False, edgecolor=C_BORDER, lw=1.0, zorder=10))

    # Horizontal zone labels 1..6
    for i in range(6):
        zx = 0.55 + (i + 0.5) * (W - 1.10) / 6.0
        ax.text(zx, H - 0.425, str(i + 1), ha="center", va="center", fontsize=7.5, fontweight="bold", color=C_NOTE)
        ax.text(zx, 0.425, str(i + 1), ha="center", va="center", fontsize=7.5, fontweight="bold", color=C_NOTE)
        if i > 0:
            tx = 0.55 + i * (W - 1.10) / 6.0
            wire(ax, [(tx, H - 0.55), (tx, H - 0.30)], color=C_BORDER, lw=0.8, z=10)
            wire(ax, [(tx, 0.30), (tx, 0.55)], color=C_BORDER, lw=0.8, z=10)

    # Vertical zone labels A..D
    for i, ch in enumerate(["A", "B", "C", "D"]):
        zy = H - 0.55 - (i + 0.5) * (H - 1.10) / 4.0
        ax.text(0.425, zy, ch, ha="center", va="center", fontsize=7.5, fontweight="bold", color=C_NOTE)
        ax.text(W - 0.425, zy, ch, ha="center", va="center", fontsize=7.5, fontweight="bold", color=C_NOTE)
        if i > 0:
            ty = H - 0.55 - i * (H - 1.10) / 4.0
            wire(ax, [(0.30, ty), (0.55, ty)], color=C_BORDER, lw=0.8, z=10)
            wire(ax, [(W - 0.55, ty), (W - 0.30, ty)], color=C_BORDER, lw=0.8, z=10)

    # =========================================================================
    # 1. TOP-LEFT BLOCK: POWER SUPPLY (12V -> L7805CV -> +5V) & C1–C4 ONLY
    # =========================================================================
    group_box(ax, 0.85, 11.95, 10.75, 3.70, "1. POWER SUPPLY & DECOUPLING CAPACITORS (4 × 0.1µF / 104 ONLY)")

    # Adapter 12V DC Input Connector J1
    ax.add_patch(mpatches.Rectangle((1.15, 13.45), 1.05, 1.15, facecolor="#FEF2F2", edgecolor=C_COMP, lw=1.6, zorder=4))
    ax.text(1.675, 14.32, "PS1", ha="center", va="center", fontsize=8.0, fontweight="bold", color=C_COMP, zorder=5)
    ax.text(1.675, 13.98, "Adapter", ha="center", va="center", fontsize=7.2, color=C_NOTE, zorder=5)
    ax.text(1.675, 13.68, "12V DC", ha="center", va="center", fontsize=7.8, fontweight="bold", color=C_PWR, zorder=5)

    # +12V line into VR1 Pin 1
    wire(ax, [(2.20, 14.25), (4.05, 14.25)], color=C_PWR, lw=2.0)
    ax.text(2.55, 14.36, "+12V IN", ha="left", va="bottom", fontsize=7.5, fontweight="bold", color=C_PWR)
    # Adapter GND down to GND
    wire(ax, [(2.20, 13.68), (2.55, 13.68), (2.55, 12.68)], color=C_GND, lw=1.7)
    gnd_symbol(ax, 2.55, 12.68, scale=0.85)

    # C1 (0.1uF / 104) across Pin 1 (IN) and GND
    dot(ax, 3.15, 14.25, color=C_PWR)
    capacitor_v(ax, 3.15, 14.25, 12.68, ref="C1", val="0.1µF\n(104)", label_side="right")
    gnd_symbol(ax, 3.15, 12.68, scale=0.85)

    # VR1: L7805CV Voltage Regulator
    ax.add_patch(mpatches.Rectangle((4.05, 13.55), 1.85, 1.10, facecolor=C_COMP_BG, edgecolor=C_COMP, lw=1.9, zorder=5))
    ax.text(4.975, 14.32, "VR1", ha="center", va="center", fontsize=8.3, fontweight="bold", color=C_COMP, zorder=6)
    ax.text(4.975, 13.92, "L7805CV", ha="center", va="center", fontsize=8.4, fontweight="bold", color="#0F4C81", zorder=6)
    # Pin labels on VR1
    ax.text(4.14, 14.25, "IN", ha="left", va="center", fontsize=7.2, fontweight="bold", color=C_COMP, zorder=6)
    ax.text(3.98, 14.35, "1", ha="right", va="bottom", fontsize=7.5, fontweight="bold", color=C_PIN, zorder=6)
    ax.text(5.81, 14.25, "OUT", ha="right", va="center", fontsize=7.2, fontweight="bold", color=C_COMP, zorder=6)
    ax.text(5.97, 14.35, "3", ha="left", va="bottom", fontsize=7.5, fontweight="bold", color=C_PIN, zorder=6)
    ax.text(4.975, 13.66, "GND", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=C_COMP, zorder=6)
    ax.text(5.10, 13.45, "2", ha="left", va="top", fontsize=7.5, fontweight="bold", color=C_PIN, zorder=6)
    # VR1 Pin 2 GND
    wire(ax, [(4.975, 13.55), (4.975, 12.68)], color=C_GND, lw=1.7)
    gnd_symbol(ax, 4.975, 12.68, scale=0.85)

    # VR1 Pin 3 (+5V OUT)
    wire(ax, [(5.90, 14.25), (7.35, 14.25)], color=C_PWR, lw=2.0)
    dot(ax, 6.45, 14.25, color=C_PWR)
    capacitor_v(ax, 6.45, 14.25, 12.68, ref="C2", val="0.1µF\n(104)", label_side="right")
    gnd_symbol(ax, 6.45, 12.68, scale=0.85)
    pwr_flag(ax, 7.35, 14.25, label="+5V OUT", direction="up")

    # C3 (Near U4 SN74LS175N) & C4 (Near U3 SN74LS08N)
    pwr_flag(ax, 8.55, 14.25, label="+5V", direction="up")
    capacitor_v(ax, 8.55, 14.25, 12.68, ref="C3", val="0.1µF (104)\nNear U4", label_side="right")
    gnd_symbol(ax, 8.55, 12.68, scale=0.85)

    pwr_flag(ax, 10.25, 14.25, label="+5V", direction="up")
    capacitor_v(ax, 10.25, 14.25, 12.68, ref="C4", val="0.1µF (104)\nNear U3", label_side="right")
    gnd_symbol(ax, 10.25, 12.68, scale=0.85)

    # =========================================================================
    # 1B. TOP-CENTER: IC POWER PIN REFERENCE TABLE
    # =========================================================================
    group_box(ax, 11.90, 11.95, 7.25, 3.70, "IC POWER & GROUND PINS (CONNECTED TO +5V / GND RAILS)")

    tbl_x, tbl_y = 12.15, 14.88
    col_xs = [12.15, 12.85, 15.75, 16.85, 18.40]
    headers = ["Ref", "IC Part No.", "Package", "VCC (+5V)", "GND"]
    ax.add_patch(mpatches.Rectangle((12.10, 14.62), 6.85, 0.48, facecolor="#E2E8F0", edgecolor="#94A3B8", lw=0.9, zorder=3))
    for cx_t, htxt in zip(col_xs, headers):
        ax.text(cx_t, 14.86, htxt, ha="left", va="center", fontsize=7.6, fontweight="bold", color=C_BORDER, zorder=4)

    ic_rows = [
        ("U1", "HD74LS04P (Hex INV)",     "DIP-14", "Pin 14", "Pin 7"),
        ("U2", "HD74LS32P (Quad OR)",     "DIP-14", "Pin 14", "Pin 7"),
        ("U3", "SN74LS08N (Quad AND)",    "DIP-14", "Pin 14", "Pin 7"),
        ("U4", "SN74LS175N (Quad D-FF)",  "DIP-16", "Pin 16", "Pin 8"),
    ]
    for r_idx, row in enumerate(ic_rows):
        ry = 14.34 - r_idx * 0.56
        bg = "#FFFFFF" if r_idx % 2 == 0 else "#F8FAFC"
        ax.add_patch(mpatches.Rectangle((12.10, ry - 0.28), 6.85, 0.56, facecolor=bg, edgecolor="#CBD5E1", lw=0.7, zorder=3))
        for cx_t, val, c_idx in zip(col_xs, row, range(5)):
            col_c = C_PWR if c_idx == 3 else (C_BORDER if c_idx in (0, 1) else C_NOTE)
            fw = "bold" if c_idx in (0, 3, 4) else "normal"
            ax.text(cx_t, ry, val, ha="left", va="center", fontsize=7.5, fontweight=fw, color=col_c, zorder=4)

    # =========================================================================
    # 1C. TOP-RIGHT: ENGINEERING TITLE BLOCK (KiCad / ISO Standard)
    # =========================================================================
    tb_x, tb_y, tb_w, tb_h = 19.45, 11.95, 8.20, 3.70
    ax.add_patch(mpatches.Rectangle((tb_x, tb_y), tb_w, tb_h, facecolor="#FFFFFF", edgecolor=C_BORDER, lw=1.8, zorder=4))
    ax.add_patch(mpatches.Rectangle((tb_x, tb_y + 2.40), tb_w, 1.30, facecolor="#0F172A", edgecolor=C_BORDER, lw=1.2, zorder=5))
    ax.text(tb_x + tb_w / 2, tb_y + 3.22, "4-PLAYER FIRST-RESPONDER QUIZ LOCKOUT SYSTEM", ha="center", va="center", fontsize=9.2, fontweight="bold", color="#FFFFFF", zorder=6)
    ax.text(tb_x + tb_w / 2, tb_y + 2.74, "SCHEMATIC DIAGRAM — HARDWARE & VERILOG (quiz_lockout_4p)", ha="center", va="center", fontsize=7.5, color="#CBD5E1", zorder=6)

    # Title block metadata grid
    wire(ax, [(tb_x, tb_y + 1.60), (tb_x + tb_w, tb_y + 1.60)], color=C_BORDER, lw=0.9, z=5)
    wire(ax, [(tb_x, tb_y + 0.80), (tb_x + tb_w, tb_y + 0.80)], color=C_BORDER, lw=0.9, z=5)
    wire(ax, [(tb_x + 4.70, tb_y), (tb_x + 4.70, tb_y + 2.40)], color=C_BORDER, lw=0.9, z=5)

    ax.text(tb_x + 0.16, tb_y + 2.22, "COURSE (ASSIGNMENT 2):", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 0.16, tb_y + 1.90, "240-228 Digital Logic and Microcontroller", ha="left", va="center", fontsize=7.8, fontweight="bold", color=C_BORDER, zorder=6)

    ax.text(tb_x + 4.86, tb_y + 2.22, "STUDENT ID / SECTION:", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 4.86, tb_y + 1.90, "6810110571 (Sec 02)", ha="left", va="center", fontsize=8.0, fontweight="bold", color="#0F4C81", zorder=6)

    ax.text(tb_x + 0.16, tb_y + 1.42, "LOGIC FAMILY / BOARD:", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 0.16, tb_y + 1.10, "74LS TTL (5V DC) — Wish Board 206", ha="left", va="center", fontsize=7.6, fontweight="bold", color=C_BORDER, zorder=6)

    ax.text(tb_x + 4.86, tb_y + 1.42, "VERILOG MODULE:", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 4.86, tb_y + 1.10, "quiz_lockout_4p (stimulus.v)", ha="left", va="center", fontsize=7.5, fontweight="bold", fontfamily="DejaVu Sans Mono", color=C_NET, zorder=6)

    ax.text(tb_x + 0.16, tb_y + 0.62, "VERIFIED HARDWARE MATCH:", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 0.16, tb_y + 0.30, "No Pull-Up • 4× 0.1µF • BC547 Low-Side", ha="left", va="center", fontsize=7.1, fontweight="bold", color="#15803D", zorder=6)

    ax.text(tb_x + 4.86, tb_y + 0.62, "SHEET / REV:", ha="left", va="top", fontsize=6.6, color=C_NOTE, zorder=6)
    ax.text(tb_x + 4.86, tb_y + 0.30, "Sheet 1 of 1  |  Rev 1.0 (Final)", ha="left", va="center", fontsize=7.5, fontweight="bold", color=C_BORDER, zorder=6)

    # =========================================================================
    # 2. LEFT BLOCK: 5 PUSH BUTTONS (SW1–SW5, Active-Low Direct to GND, NO R)
    # =========================================================================
    group_box(ax, 0.85, 4.30, 3.55, 7.30, "2. INPUT SWITCHES (NO PULL-UP)")
    ax.text(2.52, 11.18, "Direct Active-Low to GND\n(TTL 74LS Floating-HIGH)", ha="center", va="top", fontsize=6.8, style="italic", color=C_NOTE, zorder=4)

    y_p = [10.10, 8.95, 7.80, 6.65]
    p_meta = [
        ("SW1", "P1 (Red)",    "#DC2626", "btn_n[0]"),
        ("SW2", "P2 (Yellow)", "#CA8A04", "btn_n[1]"),
        ("SW3", "P3 (Green)",  "#16A34A", "btn_n[2]"),
        ("SW4", "P4 (Orange)", "#EA580C", "btn_n[3]"),
    ]

    # Common vertical GND bus on left side of switches
    wire(ax, [(1.35, 10.10), (1.35, 4.95)], color=C_GND, lw=1.7)
    gnd_symbol(ax, 1.35, 4.95, scale=0.9)

    for idx, (ref, sub, col, net) in enumerate(p_meta):
        yy = y_p[idx]
        dot(ax, 1.35, yy, color=C_GND) if idx < 4 else None
        pushbutton_h(ax, 1.35, 3.55, yy, ref=ref, subtitle=sub, accent=col)

    # SW5 Host Reset at y = 5.20
    y_rst = 5.20
    dot(ax, 1.35, y_rst, color=C_GND)
    pushbutton_h(ax, 1.35, 3.55, y_rst, ref="SW5", subtitle="Host Reset", accent="#0284C7")

    # =========================================================================
    # 3. U1A–U1D: HD74LS04P (Inverters for btn_n[0..3] -> p[0..3])
    # =========================================================================
    group_box(ax, 4.65, 6.00, 2.50, 5.60, "U1: HD74LS04P (1/2)")
    ax.text(5.90, 11.18, "Active-Low → Active-High", ha="center", va="top", fontsize=6.8, color=C_NOTE, zorder=4)

    u1_pins = [
        ("U1A", 1, 2, "p[0]"),
        ("U1B", 3, 4, "p[1]"),
        ("U1C", 5, 6, "p[2]"),
        ("U1D", 9, 8, "p[3]"),
    ]
    u1_outs = []
    for idx, (gref, pin_i, pin_o, pnet) in enumerate(u1_pins):
        yy = y_p[idx]
        in_xy, out_xy = not_gate(ax, 5.82, yy, ref=gref, p_in=pin_i, p_out=pin_o, scale=0.92)
        # Connect SW -> U1 input
        wire(ax, [(3.55, yy), in_xy], color=C_WIRE)
        net_tag(ax, 4.25, yy + 0.08, p_meta[idx][3], color=C_NET)
        u1_outs.append(out_xy)

    # =========================================================================
    # 4. U4: SN74LS175N (Quad D Flip-Flop) — Centerpiece Latch
    # =========================================================================
    u4_x, u4_y, u4_w, u4_h = 13.75, 4.70, 3.30, 6.25
    ax.add_patch(mpatches.Rectangle((u4_x, u4_y), u4_w, u4_h, facecolor=C_COMP_BG, edgecolor=C_COMP, lw=2.0, zorder=5))
    ax.add_patch(mpatches.Rectangle((u4_x, u4_y + u4_h - 0.62), u4_w, 0.62, facecolor="#E0F2FE", edgecolor=C_COMP, lw=1.4, zorder=6))
    ax.text(u4_x + u4_w / 2, u4_y + u4_h - 0.22, "U4: SN74LS175N", ha="center", va="center", fontsize=8.8, fontweight="bold", color=C_BORDER, zorder=7)
    ax.text(u4_x + u4_w / 2, u4_y + u4_h - 0.47, "Quad D Flip-Flop (Async /CLR)", ha="center", va="center", fontsize=6.9, color="#0369A1", zorder=7)

    # U4 Left Pins: 1D..4D, CLK, /CLR
    u4_d_pins = [(4, "1D", y_p[0]), (5, "2D", y_p[1]), (12, "3D", y_p[2]), (13, "4D", y_p[3])]
    for idx, (pnum, pname, yy) in enumerate(u4_d_pins):
        wire(ax, [(u4_x - 0.30, yy), (u4_x, yy)], color=C_COMP, lw=1.6, z=5)
        ax.text(u4_x - 0.08, yy + 0.07, str(pnum), ha="right", va="bottom", fontsize=7.4, fontweight="bold", color=C_PIN, zorder=7)
        ax.text(u4_x + 0.14, yy, pname, ha="left", va="center", fontsize=7.8, fontweight="bold", color=C_COMP, zorder=7)
        # Straight wire from U1A–D out -> U4 D input
        wire(ax, [u1_outs[idx], (u4_x - 0.30, yy)], color=C_WIRE)
        net_tag(ax, 10.75, yy + 0.08, f"p[{idx}]", color=C_NET)

    # U4 Pin 9 (CLK) with clock triangle chevron
    y_clk = 5.95
    wire(ax, [(u4_x - 0.30, y_clk), (u4_x, y_clk)], color=C_COMP, lw=1.6, z=5)
    ax.plot([u4_x, u4_x + 0.20, u4_x], [y_clk + 0.13, y_clk, y_clk - 0.13], color=C_COMP, lw=1.6, zorder=7)
    ax.text(u4_x - 0.08, y_clk + 0.07, "9", ha="right", va="bottom", fontsize=7.4, fontweight="bold", color=C_PIN, zorder=7)
    ax.text(u4_x + 0.28, y_clk, "CLK", ha="left", va="center", fontsize=7.8, fontweight="bold", color=C_FB, zorder=7)

    # U4 Pin 1 (/CLR) with active-low bubble
    y_clr = y_rst  # 5.20 (straight horizontal line from SW5!)
    ax.add_patch(mpatches.Circle((u4_x - 0.10, y_clr), 0.10, facecolor="white", edgecolor=C_COMP, lw=1.6, zorder=7))
    wire(ax, [(u4_x - 0.30, y_clr), (u4_x - 0.20, y_clr)], color=C_COMP, lw=1.6, z=5)
    ax.text(u4_x - 0.14, y_clr + 0.11, "1", ha="right", va="bottom", fontsize=7.4, fontweight="bold", color=C_PIN, zorder=7)
    ax.text(u4_x + 0.14, y_clr, "/CLR", ha="left", va="center", fontsize=7.8, fontweight="bold", color=C_COMP, zorder=7)

    # Connect SW5 -> U4 Pin 1 (/CLR) directly horizontally
    wire(ax, [(3.55, y_clr), (u4_x - 0.30, y_clr)], color="#0284C7", lw=1.7)
    net_tag(ax, 5.80, y_clr + 0.08, "rst_n (Active-Low Clear)", color="#0284C7")

    # U4 Right Pins: Q1..Q4 (to LEDs) and /Q1../Q4 (to U3 74LS08N)
    u4_q_pins = [
        (2,  "1Q", y_p[0], "led[0]", "R1", "LED1", "#DC2626", "Red"),
        (7,  "2Q", y_p[1], "led[1]", "R2", "LED2", "#EAB308", "Yellow"),
        (10, "3Q", y_p[2], "led[2]", "R3", "LED3", "#16A34A", "Green"),
        (15, "4Q", y_p[3], "led[3]", "R4", "LED4", "#EA580C", "Orange"),
    ]

    # Output LED block box
    group_box(ax, 18.85, 6.10, 8.80, 5.50, "4. OUTPUT STAGE — PLAYER INDICATOR LEDs (R1–R4 = 330Ω)")
    led_gnd_x = 24.40
    wire(ax, [(led_gnd_x, y_p[0]), (led_gnd_x, y_p[3] - 0.35)], color=C_GND, lw=1.7)
    gnd_symbol(ax, led_gnd_x, y_p[3] - 0.35, scale=0.9)

    for idx, (pnum, qname, yy, lnet, rref, lref, lcol, lname) in enumerate(u4_q_pins):
        wire(ax, [(u4_x + u4_w, yy), (u4_x + u4_w + 0.30, yy)], color=C_COMP, lw=1.6, z=5)
        ax.text(u4_x + u4_w - 0.14, yy, qname, ha="right", va="center", fontsize=7.8, fontweight="bold", color=C_COMP, zorder=7)
        ax.text(u4_x + u4_w + 0.08, yy + 0.07, str(pnum), ha="left", va="bottom", fontsize=7.4, fontweight="bold", color=C_PIN, zorder=7)
        # Wire to R1–R4 -> LED1–LED4 -> GND
        wire(ax, [(u4_x + u4_w + 0.30, yy), (19.35, yy)], color=C_WIRE)
        net_tag(ax, 18.15, yy + 0.08, lnet, color=C_NET)
        resistor_h(ax, 19.35, 21.15, yy, ref=rref, val="330Ω")
        wire(ax, [(21.15, yy), (21.75, yy)], color=C_COMP, lw=1.6)
        led_h(ax, 21.75, 23.65, yy, ref=lref, color_hex=lcol, color_name=lname)
        wire(ax, [(23.65, yy), (led_gnd_x, yy)], color=C_GND, lw=1.6)
        dot(ax, led_gnd_x, yy, color=C_GND)

    # Note inside LED box on right side
    ax.text(
        26.05, 8.75,
        "Active-High Q Outputs\n"
        "from SN74LS175N\n\n"
        "• LED1 (Red)    = Player 1\n"
        "• LED2 (Yellow) = Player 2\n"
        "• LED3 (Green)  = Player 3\n"
        "• LED4 (Orange) = Player 4\n\n"
        "Current Limiting:\n"
        "R1–R4 = 330Ω each",
        ha="center", va="center",
        fontsize=7.3,
        color=C_NOTE,
        bbox=dict(boxstyle="round,pad=0.45", facecolor="white", edgecolor="#CBD5E1", lw=0.9),
        zorder=4,
    )

    # U4 Bottom-Right Pins: /1Q, /2Q, /3Q, /4Q (with active-low bubbles)
    u4_qb_pins = [
        (3,  "/1Q", 6.18),
        (6,  "/2Q", 5.76),
        (11, "/3Q", 5.34),
        (14, "/4Q", 4.92),
    ]
    u4_qb_outs = []
    for pnum, qbname, yy in u4_qb_pins:
        ax.add_patch(mpatches.Circle((u4_x + u4_w + 0.10, yy), 0.085, facecolor="white", edgecolor=C_COMP, lw=1.5, zorder=7))
        wire(ax, [(u4_x + u4_w + 0.185, yy), (u4_x + u4_w + 0.34, yy)], color=C_COMP, lw=1.5, z=5)
        ax.text(u4_x + u4_w - 0.14, yy, qbname, ha="right", va="center", fontsize=7.5, fontweight="bold", color=C_FB, zorder=7)
        ax.text(u4_x + u4_w + 0.20, yy + 0.07, str(pnum), ha="left", va="bottom", fontsize=7.1, fontweight="bold", color=C_PIN, zorder=7)
        u4_qb_outs.append((u4_x + u4_w + 0.34, yy))

    # =========================================================================
    # 5. LOWER-LEFT BLOCK: U2 (HD74LS32P — Quad 2-Input OR Tree -> any_press)
    # =========================================================================
    group_box(ax, 7.05, 1.50, 4.75, 3.15, "U2: HD74LS32P (OR Tree)", title_align="right")

    u2a_inA, u2a_inB, u2a_out = or_gate(ax, 8.95, 3.65, ref="U2A", pin_a=1, pin_b=2, pin_y=3, scale=0.88)
    u2b_inA, u2b_inB, u2b_out = or_gate(ax, 8.95, 2.22, ref="U2B", pin_a=4, pin_b=5, pin_y=6, scale=0.88)
    u2c_inA, u2c_inB, u2c_out = or_gate(ax, 10.90, 2.94, ref="U2C", pin_a=9, pin_b=10, pin_y=8, scale=0.88)

    # Connect U2A/U2B -> U2C
    wire(ax, [u2a_out, (9.90, u2a_out[1]), (9.90, u2c_inA[1]), u2c_inA], color=C_WIRE)
    wire(ax, [u2b_out, (9.90, u2b_out[1]), (9.90, u2c_inB[1]), u2c_inB], color=C_WIRE)

    # Clean vertical taps from p[0..3] down to U2A/U2B inputs
    tap_xs = [7.35, 7.62, 7.89, 8.16]
    u2_targets = [u2a_inA, u2a_inB, u2b_inA, u2b_inB]
    for idx in range(4):
        tx = tap_xs[idx]
        ty_src = y_p[idx]
        dot(ax, tx, ty_src, color=C_WIRE)
        wire(ax, [(tx, ty_src), (tx, u2_targets[idx][1]), u2_targets[idx]], color=C_WIRE)

    # =========================================================================
    # 6. U3D: SN74LS08N Gate 4 (Clock Gate: any_press Pin 12 & unlocked Pin 13 -> clk_latch Pin 11)
    # =========================================================================
    group_box(ax, 12.10, 1.50, 2.40, 2.80, "U3D: CLK Gate")
    u3d_in12, u3d_in13, u3d_out11 = and_gate(ax, 13.15, 2.80, ref="U3D (74LS08)", pin_a=12, pin_b=13, pin_y=11, scale=0.90)

    # any_press (U2C Pin 8) -> U3D Pin 12
    wire(ax, [u2c_out, (12.00, u2c_out[1]), (12.00, u3d_in12[1]), u3d_in12], color=C_WIRE)
    net_tag(ax, 11.84, 2.28, "any_press", color=C_NET, ha="right")

    # clk_latch (U3D Pin 11) -> U4 Pin 9 (CLK)
    wire(ax, [u3d_out11, (14.25, u3d_out11[1]), (14.25, 4.46), (13.05, 4.46), (13.05, y_clk), (u4_x - 0.30, y_clk)], color=C_FB, lw=1.9)
    net_tag(ax, 13.68, 4.54, "clk_latch", color=C_FB)

    # =========================================================================
    # 7. LOWER-RIGHT BLOCK: U3A–U3C (SN74LS08N Lockout Detect -> unlocked)
    # =========================================================================
    group_box(ax, 17.30, 1.50, 5.10, 3.15, "U3: SN74LS08N (AND Tree)", title_align="right")

    u3a_in1, u3a_in2, u3a_out3 = and_gate(ax, 19.45, 3.65, ref="U3A", pin_a=1, pin_b=2, pin_y=3, scale=0.88)
    u3b_in4, u3b_in5, u3b_out6 = and_gate(ax, 19.45, 2.22, ref="U3B", pin_a=4, pin_b=5, pin_y=6, scale=0.88)
    u3c_in9, u3c_in10, u3c_out8 = and_gate(ax, 21.40, 2.94, ref="U3C", pin_a=9, pin_b=10, pin_y=8, scale=0.88)

    # Connect U3A/U3B -> U3C
    wire(ax, [u3a_out3, (20.40, u3a_out3[1]), (20.40, u3c_in9[1]), u3c_in9], color=C_FB)
    wire(ax, [u3b_out6, (20.40, u3b_out6[1]), (20.40, u3c_in10[1]), u3c_in10], color=C_FB)

    # Route /1Q../4Q from U4 down cleanly into U3A (1,2) and U3B (4,5) with zero crossings
    qb_xs = [18.38, 18.12, 17.86, 17.60]
    u3_targets = [u3a_in1, u3a_in2, u3b_in4, u3b_in5]
    for idx in range(4):
        qx = qb_xs[idx]
        src = u4_qb_outs[idx]
        tgt = u3_targets[idx]
        wire(ax, [src, (qx, src[1]), (qx, tgt[1]), tgt], color=C_FB, lw=1.6)
    net_tag(ax, 18.60, 5.40, "/Q[0..3]", color=C_FB, ha="left")

    # Feedback return wire: unlocked (U3C Pin 8) -> clean bottom channel -> U3D Pin 13
    fb_junc_x = 22.25
    wire(ax, [u3c_out8, (fb_junc_x, u3c_out8[1])], color=C_FB, lw=1.9)
    dot(ax, fb_junc_x, u3c_out8[1], color=C_FB)
    wire(ax, [(fb_junc_x, u3c_out8[1]), (fb_junc_x, 1.12), (12.00, 1.12), (12.00, u3d_in13[1]), u3d_in13], color=C_FB, lw=1.9)
    net_tag(ax, 17.10, 1.19, "unlocked = /Q1 & /Q2 & /Q3 & /Q4  (Feedback to U3D Pin 13)", color=C_FB)

    # =========================================================================
    # 8. FAR-RIGHT LOWER BLOCK: U1E (74LS04 Pin 11->10) + R5 (1k) + Q1 (BC547) + BZ1 (5V)
    # =========================================================================
    group_box(ax, 22.65, 1.12, 5.05, 4.78, "U1E + BUZZER DRIVER")

    u1e_in11, u1e_out10 = not_gate(ax, 23.38, 2.94, ref="U1E\n(74LS04)", p_in=11, p_out=10, scale=0.78)
    wire(ax, [(fb_junc_x, u3c_out8[1]), u1e_in11], color=C_FB, lw=1.8)

    # R5 (1k Ohm) from U1E Pin 10 -> Q1 Base (Pin 2)
    q1_b, q1_c, q1_e = npn_bjt(ax, 26.05, 2.94, ref="Q1", part="BC547\n(NPN)")
    wire(ax, [u1e_out10, (24.08, 2.94)], color=C_WIRE, lw=1.7)
    resistor_h(ax, 24.08, 25.10, 2.94, ref="R5", val="1kΩ")
    wire(ax, [(25.10, 2.94), q1_b], color=C_COMP, lw=1.6)
    net_tag(ax, 24.58, 3.38, "buzzer", color="#B91C1C")

    # Q1 Emitter (Pin 3) -> GND
    wire(ax, [q1_e, (q1_e[0], 1.78)], color=C_GND, lw=1.7)
    gnd_symbol(ax, q1_e[0], 1.78, scale=0.85)

    # BZ1 Active Buzzer 5V above Q1 Collector (Pin 1) -> +5V (label placed cleanly on left!)
    bz_plus, bz_minus = buzzer_v(ax, q1_c[0], 4.46, ref="BZ1", label="Active\nBuzzer 5V", label_side="left")
    wire(ax, [q1_c, bz_minus], color=C_COMP, lw=1.7)
    pwr_flag(ax, bz_plus[0], bz_plus[1], label="+5V", direction="up")

    # =========================================================================
    # 9. Legend & Engineering Notes Footer Strip (Cleanly separated below feedback bus)
    # =========================================================================
    ax.text(
        0.95, 0.76,
        "NOTES:  1) All logic ICs are 5V TTL (74LS series).  "
        "2) SW1–SW5 connect directly to GND without external pull-up resistors (TTL floating-HIGH).  "
        "3) Exactly 4× 0.1µF (104) capacitors installed (C1, C2 on VR1; C3 near U4; C4 near U3).  "
        "4) Unused gates on U1 (Pin 12–13) & U2 (Pin 11–13) are left unconnected.",
        ha="left", va="center",
        fontsize=6.9,
        color=C_NOTE,
        zorder=8,
    )

    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    # ขยายตัวอักษรทั้งผังให้อ่านได้เมื่อพิมพ์ลง A4 แนวนอน
    from matplotlib.text import Text
    for t in fig.findobj(Text):
        t.set_fontsize(t.get_fontsize() * FONT_SCALE)

    fig.savefig(OUT_PNG, dpi=300, facecolor=C_BG, bbox_inches="tight", pad_inches=0.06)
    fig.savefig(OUT_SVG, facecolor=C_BG, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print(f"Saved high-res schematic PNG: {OUT_PNG}")
    print(f"Saved vector schematic SVG:   {OUT_SVG}")


if __name__ == "__main__":
    draw_schematic()
