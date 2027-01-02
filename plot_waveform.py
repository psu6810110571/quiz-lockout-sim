#!/usr/bin/env python3
"""
Parse dump.vcd from the 4-Player First-Responder Quiz Lockout System simulation
and render a high-resolution digital waveform figure (waveform.png) suitable for
inclusion in the Assignment 2 (240-228) report.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches


VCD_PATH = Path(__file__).resolve().parent / "dump.vcd"
OUT_PATH = Path(__file__).resolve().parent / "waveform.png"

UNIT_TO_NS = {
    "s": 1e9,
    "ms": 1e6,
    "us": 1e3,
    "ns": 1.0,
    "ps": 1e-3,
    "fs": 1e-6,
}


def expand_vcd_bits(bits: str, width: int) -> str:
    """Expand left-truncated IEEE 1364 VCD bit string to full bit width."""
    if len(bits) < width:
        pad = bits[0] if bits[0] in ("x", "X", "z", "Z") else "0"
        bits = pad * (width - len(bits)) + bits
    return bits[-width:]


def parse_vcd(path: Path) -> Tuple[float, Dict[str, Tuple[int, List[Tuple[float, str]]]]]:
    """
    Parse a VCD file and return:
      (end_time_ns, {full_signal_name: (width, [(time_ns, bitstring), ...])})
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()

    timescale_ns = 1.0
    scope_stack: List[str] = []
    id_to_names: Dict[str, List[Tuple[str, int]]] = {}
    id_to_width: Dict[str, int] = {}
    id_to_events: Dict[str, List[Tuple[float, str]]] = {}

    in_header = True
    in_timescale = False
    current_time_ns = 0.0

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if in_header:
            if line.startswith("$timescale"):
                in_timescale = True
                rest = line[len("$timescale") :].replace("$end", "").strip()
                if rest:
                    m = re.match(r"(\d+)\s*([a-zA-Z]+)", rest)
                    if m:
                        timescale_ns = int(m.group(1)) * UNIT_TO_NS[m.group(2)]
                    if "$end" in line:
                        in_timescale = False
                continue

            if in_timescale:
                if "$end" in line:
                    in_timescale = False
                cleaned = line.replace("$end", "").strip()
                if cleaned:
                    m = re.match(r"(\d+)\s*([a-zA-Z]+)", cleaned)
                    if m:
                        timescale_ns = int(m.group(1)) * UNIT_TO_NS[m.group(2)]
                continue

            if line.startswith("$scope"):
                parts = line.split()
                if len(parts) >= 3:
                    scope_stack.append(parts[2])
            elif line.startswith("$upscope"):
                if scope_stack:
                    scope_stack.pop()
            elif line.startswith("$var"):
                # $var <type> <size> <id> <reference> [range] $end
                parts = line.split()
                width = int(parts[2])
                sig_id = parts[3]
                ref = parts[4]
                full_name = ".".join(scope_stack + [ref])
                id_to_names.setdefault(sig_id, []).append((full_name, width))
                id_to_width[sig_id] = width
                id_to_events.setdefault(sig_id, [])
            elif line.startswith("$enddefinitions"):
                in_header = False
            continue

        # Simulation value change section
        if line.startswith("$"):
            # Skip $dumpvars, $end, $comment, etc.
            continue
        if line.startswith("#"):
            current_time_ns = int(line[1:]) * timescale_ns
            continue

        if line[0] in ("b", "B"):
            val_part, sig_id = line[1:].split(None, 1)
            sig_id = sig_id.strip()
            if sig_id in id_to_width:
                bits = expand_vcd_bits(val_part.lower(), id_to_width[sig_id])
                events = id_to_events[sig_id]
                if events and events[-1][0] == current_time_ns:
                    events[-1] = (current_time_ns, bits)
                else:
                    events.append((current_time_ns, bits))
        elif line[0] in ("0", "1", "x", "X", "z", "Z"):
            val = line[0].lower()
            sig_id = line[1:].strip()
            if sig_id in id_to_width:
                events = id_to_events[sig_id]
                if events and events[-1][0] == current_time_ns:
                    events[-1] = (current_time_ns, val)
                else:
                    events.append((current_time_ns, val))

    signals: Dict[str, Tuple[int, List[Tuple[float, str]]]] = {}
    for sig_id, name_list in id_to_names.items():
        events = id_to_events[sig_id]
        for full_name, width in name_list:
            signals[full_name] = (width, list(events))

    return current_time_ns, signals


def extract_bit_series(
    events: List[Tuple[float, str]], width: int, bit_index: int, end_time_ns: float
) -> Tuple[List[float], List[int]]:
    """
    Build step-post (t, y) coordinates for a single bit from VCD events.
    bit_index=0 is LSB, width-1 is MSB.
    """
    times: List[float] = []
    vals: List[int] = []

    char_pos = width - 1 - bit_index
    for t, bitstr in events:
        ch = bitstr[char_pos]
        v = 1 if ch == "1" else 0
        if not times:
            times.append(t)
            vals.append(v)
        elif v != vals[-1]:
            times.append(t)
            vals.append(v)

    if times and times[-1] < end_time_ns:
        times.append(end_time_ns)
        vals.append(vals[-1])

    return times, vals


def shade_active_intervals(
    ax: plt.Axes,
    times: List[float],
    vals: List[int],
    active_level: int,
    color: str,
    alpha: float = 0.16,
) -> None:
    """Shade horizontal spans where a digital signal is in its active state."""
    for i in range(len(times) - 1):
        if vals[i] == active_level:
            ax.axvspan(times[i], times[i + 1], ymin=0.08, ymax=0.92, color=color, alpha=alpha, lw=0)


def plot_waveform() -> None:
    if not VCD_PATH.exists():
        raise FileNotFoundError(f"VCD file not found: {VCD_PATH}")

    end_time_ns, signals = parse_vcd(VCD_PATH)

    # Resolve top-level stimulus signals
    rst_w, rst_ev = signals["stimulus.rst_n"]
    btn_w, btn_ev = signals["stimulus.btn_n"]
    led_w, led_ev = signals["stimulus.led"]
    buz_w, buz_ev = signals["stimulus.buzzer"]

    tracks = [
        # (label, subtitle, events, width, bit_idx, color, active_level, group)
        ("rst_n", "Reset (Active-Low)", rst_ev, rst_w, 0, "#C0392B", 0, "Control"),
        ("btn_n[0]", "Player 1 Btn (Active-Low)", btn_ev, btn_w, 0, "#1F618D", 0, "Input"),
        ("btn_n[1]", "Player 2 Btn (Active-Low)", btn_ev, btn_w, 1, "#2471A3", 0, "Input"),
        ("btn_n[2]", "Player 3 Btn (Active-Low)", btn_ev, btn_w, 2, "#2980B9", 0, "Input"),
        ("btn_n[3]", "Player 4 Btn (Active-Low)", btn_ev, btn_w, 3, "#3498DB", 0, "Input"),
        ("led[0]", "Player 1 LED (Output)", led_ev, led_w, 0, "#1E8449", 1, "Output"),
        ("led[1]", "Player 2 LED (Output)", led_ev, led_w, 1, "#239B56", 1, "Output"),
        ("led[2]", "Player 3 LED (Output)", led_ev, led_w, 2, "#28B463", 1, "Output"),
        ("led[3]", "Player 4 LED (Output)", led_ev, led_w, 3, "#2ECC71", 1, "Output"),
        ("buzzer", "Lockout Buzzer (Output)", buz_ev, buz_w, 0, "#8E44AD", 1, "Alarm"),
    ]

    # Test phase annotations for the top banner
    phases = [
        (0, 20, "Case 1\nInit Reset", "#FADBD8"),
        (20, 40, "Case 2\nP1 Latch", "#D4EFDF"),
        (40, 80, "Case 3\nP2 & P3 Locked Out", "#FCF3CF"),
        (80, 100, "Case 4\nReset", "#FADBD8"),
        (100, 120, "Case 5a\nP3 Latch", "#D4EFDF"),
        (120, 140, "Case 5b\nP4 Locked", "#FCF3CF"),
        (140, 160, "Case 6\nReset", "#FADBD8"),
        (160, 180, "Case 7a\nP2 Latch", "#D4EFDF"),
        (180, 200, "Case 7b\nP1 Locked", "#FCF3CF"),
        (200, 220, "Case 7c\nReset", "#FADBD8"),
        (220, 240, "Case 8a\nP4 Latch", "#D4EFDF"),
        (240, 260, "Case 8b\nP3 Locked", "#FCF3CF"),
        (260, 280, "Case 8c\nReset", "#FADBD8"),
    ]

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.edgecolor": "#BDC3C7",
            "axes.linewidth": 0.8,
        }
    )

    n_tracks = len(tracks)
    height_ratios = [0.65] + [1.0] * n_tracks
    fig, axes = plt.subplots(
        n_tracks + 1,
        1,
        figsize=(15, 11.2),
        sharex=True,
        gridspec_kw={"height_ratios": height_ratios, "hspace": 0.14},
        dpi=300,
    )

    fig.patch.set_facecolor("white")

    # Main title
    fig.suptitle(
        "4-Player First-Responder Quiz Lockout System — Digital Timing Waveform",
        fontsize=14,
        fontweight="bold",
        color="#1B2631",
        y=0.975,
    )
    fig.text(
        0.5,
        0.946,
        "Course 240-228 Assignment 2  |  ICs: 74LS04 (INV), 74LS32 (OR), 74LS08 (AND), 74LS175 (Quad D-FF)  |  Source: dump.vcd",
        ha="center",
        fontsize=9.5,
        color="#566573",
    )

    # Top phase banner axis
    banner_ax = axes[0]
    banner_ax.set_ylim(0, 1)
    banner_ax.set_xlim(0, end_time_ns)
    banner_ax.axis("off")

    for start_t, stop_t, label, bg_color in phases:
        clamped_stop = min(stop_t, end_time_ns)
        if start_t >= end_time_ns:
            continue
        rect = mpatches.FancyBboxPatch(
            (start_t + 0.4, 0.08),
            (clamped_stop - start_t) - 0.8,
            0.84,
            boxstyle="round,pad=0.02,rounding_size=0.15",
            facecolor=bg_color,
            edgecolor="#95A5A6",
            linewidth=0.8,
        )
        banner_ax.add_patch(rect)
        banner_ax.text(
            (start_t + clamped_stop) / 2.0,
            0.50,
            label,
            ha="center",
            va="center",
            fontsize=8.3,
            fontweight="bold",
            color="#2C3E50",
        )

    # Major phase boundary times for subtle vertical guide lines
    phase_boundaries = [10, 20, 40, 80, 100, 120, 140, 160, 180, 200, 220, 240, 260]

    for idx, (name, subtitle, events, width, bit_idx, color, active_lvl, _group) in enumerate(
        tracks
    ):
        ax = axes[idx + 1]
        times, vals = extract_bit_series(events, width, bit_idx, end_time_ns)

        # Light background alternation for readability
        ax.set_facecolor("#FAFBFC" if idx % 2 == 0 else "#FFFFFF")

        # Vertical grid and phase boundary lines
        ax.set_xticks(range(0, int(end_time_ns) + 1, 10))
        ax.grid(axis="x", which="major", linestyle=":", linewidth=0.6, color="#D5D8DC", zorder=0)
        for boundary in phase_boundaries:
            if boundary < end_time_ns:
                ax.axvline(boundary, color="#ABB2B9", linestyle="--", linewidth=0.75, zorder=1)

        # Shade active pulses
        shade_active_intervals(ax, times, vals, active_lvl, color, alpha=0.16)

        # Plot crisp digital step waveform
        ax.step(times, vals, where="post", color=color, linewidth=2.1, zorder=3)

        # Y-axis formatting (0 and 1 logic levels)
        ax.set_ylim(-0.22, 1.25)
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["0", "1"], fontsize=8, color="#566573")
        ax.tick_params(axis="y", length=3, pad=3)

        # Signal name label on the left
        ax.set_ylabel(
            f"{name}\n{subtitle}",
            rotation=0,
            ha="right",
            va="center",
            labelpad=10,
            fontsize=8.5,
            fontweight="bold",
            color="#1B2631",
        )

        # Clean top/right spines
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        if idx < n_tracks - 1:
            ax.tick_params(axis="x", bottom=False, labelbottom=False)
        else:
            ax.set_xlabel("Simulation Time (ns)", fontsize=10.5, fontweight="bold", color="#1B2631", labelpad=8)
            ax.tick_params(axis="x", labelsize=9, colors="#2C3E50")

    # Legend at the bottom
    legend_handles = [
        mpatches.Patch(facecolor="#C0392B", alpha=0.25, edgecolor="#C0392B", label="Active-Low Reset Pulse (rst_n = 0)"),
        mpatches.Patch(facecolor="#2980B9", alpha=0.25, edgecolor="#2980B9", label="Active-Low Button Press (btn_n[i] = 0)"),
        mpatches.Patch(facecolor="#28B463", alpha=0.25, edgecolor="#28B463", label="Latched Player LED ON (led[i] = 1)"),
        mpatches.Patch(facecolor="#8E44AD", alpha=0.25, edgecolor="#8E44AD", label="Lockout Buzzer Active (buzzer = 1)"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        ncol=4,
        frameon=True,
        facecolor="#F8F9F9",
        edgecolor="#D5D8DC",
        fontsize=8.5,
        bbox_to_anchor=(0.54, 0.008),
    )

    fig.subplots_adjust(left=0.21, right=0.975, top=0.925, bottom=0.085)
    fig.savefig(OUT_PATH, dpi=300, facecolor="white")
    plt.close(fig)
    print(f"Saved high-resolution waveform to: {OUT_PATH}")


if __name__ == "__main__":
    plot_waveform()
