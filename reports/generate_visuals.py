"""
generate_visuals.py
===================
Generates two figures:
  1. full_adder_schematic.png  — gate-level circuit diagram
  2. full_adder_waveform.png   — simulation waveform (all 8 input vectors)

Run:
    python3 generate_visuals.py
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, Arc
import numpy as np
import os

OUT = os.path.dirname(os.path.abspath(__file__))

# ─────────────────────────────────────────────────────────────
# HELPERS – draw logic gates using matplotlib patches + lines
# ─────────────────────────────────────────────────────────────

def wire(ax, x0, y0, x1, y1, color="#1a1a2e", lw=2.2):
    ax.plot([x0, x1], [y0, y1], color=color, lw=lw, solid_capstyle="round", zorder=2)

def label(ax, x, y, txt, fs=11, ha="center", va="center", color="#1a1a2e", bold=False):
    w = "bold" if bold else "normal"
    ax.text(x, y, txt, fontsize=fs, ha=ha, va=va, color=color,
            fontweight=w, fontfamily="monospace")

# --- XOR gate (body + arcs) ---
def draw_xor(ax, cx, cy, w=1.1, h=0.7, color="#2d6a4f", fill="#d8f3dc"):
    """Draw XOR gate centred at (cx, cy)."""
    # curved body
    theta = np.linspace(-35, 35, 60)
    r_back  = 1.35 * w
    r_front = 0.65 * w
    # back arc (left side)
    back_x  = cx - w/2 + r_back  * (np.cos(np.radians(theta)) - np.cos(np.radians(35)))
    back_y  = cy + h/2 * np.sin(np.radians(theta)) / np.sin(np.radians(35))
    # front arc (right side, pointed)
    front_x = cx + w/2 - r_front * (np.cos(np.radians(theta)) - np.cos(np.radians(35)))
    front_y = cy + h/2 * np.sin(np.radians(theta)) / np.sin(np.radians(35))
    # build closed polygon
    px = np.concatenate([back_x, front_x[::-1]])
    py = np.concatenate([back_y, front_y[::-1]])
    ax.fill(px, py, color=fill, zorder=3, ec=color, lw=2)
    ax.plot(px, py, color=color, lw=2, zorder=4)
    # extra XOR arc behind input
    extra_x = cx - w/2 - 0.12 + r_back * (np.cos(np.radians(theta)) - np.cos(np.radians(35)))
    ax.plot(extra_x, back_y, color=color, lw=2, zorder=4)

# --- AND gate ---
def draw_and(ax, cx, cy, w=1.0, h=0.7, color="#1d3557", fill="#a8dadc"):
    left_x = cx - w/2
    right_x = cx + w/2
    top_y   = cy + h/2
    bot_y   = cy - h/2
    # flat left side
    ax.plot([left_x, left_x], [bot_y, top_y], color=color, lw=2, zorder=4)
    # top/bottom straights to arc
    ax.plot([left_x, cx], [top_y, top_y], color=color, lw=2, zorder=4)
    ax.plot([left_x, cx], [bot_y, bot_y], color=color, lw=2, zorder=4)
    # semicircle right side
    theta = np.linspace(-90, 90, 80)
    ax.fill(
        np.concatenate([[left_x, left_x], cx + h/2 * np.sin(np.radians(theta))]),
        np.concatenate([[bot_y,   top_y],  cy + h/2 * np.cos(np.radians(theta))]),
        color=fill, zorder=3, ec=color, lw=2
    )
    ax.plot(cx + h/2 * np.sin(np.radians(theta)),
            cy + h/2 * np.cos(np.radians(theta)),
            color=color, lw=2, zorder=4)

# --- OR gate ---
def draw_or(ax, cx, cy, w=1.0, h=0.7, color="#e63946", fill="#ffe8e8"):
    theta = np.linspace(-35, 35, 60)
    r_back  = 1.35 * w
    r_front = 0.65 * w
    back_x  = cx - w/2 + r_back  * (np.cos(np.radians(theta)) - np.cos(np.radians(35)))
    back_y  = cy + h/2 * np.sin(np.radians(theta)) / np.sin(np.radians(35))
    front_x = cx + w/2 - r_front * (np.cos(np.radians(theta)) - np.cos(np.radians(35)))
    front_y = cy + h/2 * np.sin(np.radians(theta)) / np.sin(np.radians(35))
    px = np.concatenate([back_x, front_x[::-1]])
    py = np.concatenate([back_y, front_y[::-1]])
    ax.fill(px, py, color=fill, zorder=3, ec=color, lw=2)
    ax.plot(px, py, color=color, lw=2, zorder=4)


# ─────────────────────────────────────────────────────────────
# FIGURE 1 – SCHEMATIC
# ─────────────────────────────────────────────────────────────

def draw_schematic():
    fig, ax = plt.subplots(figsize=(18, 11))
    ax.set_xlim(0, 18)
    ax.set_ylim(0, 11)
    ax.axis("off")
    ax.set_facecolor("#f8f9fa")
    fig.patch.set_facecolor("#f8f9fa")

    # ── Title & subtitle ──
    ax.text(9, 10.4, "Full Adder – Gate-Level Schematic (SystemVerilog RTL)",
            fontsize=16, ha="center", va="center", fontweight="bold",
            color="#1a1a2e", fontfamily="sans-serif")
    ax.text(9, 9.9, "sum = a ⊕ b ⊕ cin     cout = (a·b) + (b·cin) + (a·cin)",
            fontsize=12, ha="center", va="center", color="#555",
            fontfamily="monospace",
            bbox=dict(boxstyle="round,pad=0.4", facecolor="#e9ecef", edgecolor="#aaa"))

    # ══════════════════════════════════════════════
    # Gate positions (cx, cy)
    # ══════════════════════════════════════════════
    # SUM path:
    XOR1 = (5.5, 7.2)    # XOR(a, b)
    XOR2 = (9.5, 6.5)    # XOR(xor1, cin) -> sum

    # COUT path:
    AND1 = (5.5, 4.5)    # AND(a, b)
    AND2 = (5.5, 3.1)    # AND(b, cin)
    AND3 = (5.5, 1.8)    # AND(a, cin)
    OR1  = (11.5, 3.0)   # OR(and1, and2, and3) -- implemented as two-input chain

    # ── Draw gates ──
    draw_xor(ax, *XOR1, w=1.2, h=0.72)
    draw_xor(ax, *XOR2, w=1.2, h=0.72)
    draw_and(ax, *AND1, w=1.1, h=0.68)
    draw_and(ax, *AND2, w=1.1, h=0.68)
    draw_and(ax, *AND3, w=1.1, h=0.68)
    draw_or (ax, *OR1,  w=1.2, h=0.72)

    # ── Gate labels ──
    label(ax, XOR1[0], XOR1[1], "XOR", fs=9, bold=True, color="#2d6a4f")
    label(ax, XOR2[0], XOR2[1], "XOR", fs=9, bold=True, color="#2d6a4f")
    label(ax, AND1[0], AND1[1], "AND", fs=9, bold=True, color="#1d3557")
    label(ax, AND2[0], AND2[1], "AND", fs=9, bold=True, color="#1d3557")
    label(ax, AND3[0], AND3[1], "AND", fs=9, bold=True, color="#1d3557")
    label(ax, OR1[0],  OR1[1],  "OR",  fs=9, bold=True, color="#e63946")

    # ══════════════════════════════════════════════
    # Input bus lines
    # ══════════════════════════════════════════════
    IN_X = 1.2
    A_Y, B_Y, C_Y = 7.9, 6.5, 2.5

    for y, lbl in [(A_Y, "a"), (B_Y, "b"), (C_Y, "cin")]:
        wire(ax, IN_X, y, IN_X + 0.8, y, color="#555")   # stub
        label(ax, IN_X - 0.5, y, lbl, fs=13, bold=True, color="#c0392b")
        # input port box
        ax.add_patch(mpatches.FancyBboxPatch(
            (IN_X - 0.95, y - 0.22), 0.7, 0.44,
            boxstyle="round,pad=0.05", linewidth=1.5,
            edgecolor="#c0392b", facecolor="#fdecea"))

    # ══════════════════════════════════════════════
    # Wiring: SUM path
    # ══════════════════════════════════════════════
    gw = 0.6   # half-gate-width

    # a → XOR1 top input
    wire(ax, IN_X + 0.8, A_Y, 3.0, A_Y)
    wire(ax, 3.0, A_Y, 3.0, XOR1[1]+0.2)
    wire(ax, 3.0, XOR1[1]+0.2, XOR1[0]-gw, XOR1[1]+0.2)

    # b → XOR1 bottom input
    wire(ax, IN_X + 0.8, B_Y, 2.6, B_Y)
    wire(ax, 2.6, B_Y, 2.6, XOR1[1]-0.2)
    wire(ax, 2.6, XOR1[1]-0.2, XOR1[0]-gw, XOR1[1]-0.2)

    # XOR1 output → XOR2 top input
    wire(ax, XOR1[0]+gw, XOR1[1], 7.8, XOR1[1])
    wire(ax, 7.8, XOR1[1], 7.8, XOR2[1]+0.2)
    wire(ax, 7.8, XOR2[1]+0.2, XOR2[0]-gw, XOR2[1]+0.2)

    # cin → XOR2 bottom input
    wire(ax, IN_X + 0.8, C_Y, 2.2, C_Y)
    wire(ax, 2.2, C_Y, 2.2, XOR2[1]-0.2)
    wire(ax, 2.2, XOR2[1]-0.2, XOR2[0]-gw, XOR2[1]-0.2)

    # XOR2 → SUM output
    wire(ax, XOR2[0]+gw, XOR2[1], 14.5, XOR2[1])
    label(ax, 15.5, XOR2[1], "sum", fs=13, bold=True, color="#1565c0")
    ax.add_patch(mpatches.FancyBboxPatch(
        (14.5, XOR2[1]-0.22), 1.7, 0.44,
        boxstyle="round,pad=0.05", linewidth=1.5,
        edgecolor="#1565c0", facecolor="#e3f2fd"))

    # ══════════════════════════════════════════════
    # Wiring: COUT path
    # ══════════════════════════════════════════════
    agw = 0.55

    # AND1: a & b
    wire(ax, 3.0, A_Y, 3.0, AND1[1]+0.2)
    wire(ax, 3.0, AND1[1]+0.2, AND1[0]-agw, AND1[1]+0.2)
    wire(ax, 2.6, B_Y, 2.6, AND1[1]-0.2)
    wire(ax, 2.6, AND1[1]-0.2, AND1[0]-agw, AND1[1]-0.2)

    # AND2: b & cin
    wire(ax, 2.6, B_Y, 2.6, AND2[1]+0.2)
    wire(ax, 2.6, AND2[1]+0.2, AND2[0]-agw, AND2[1]+0.2)
    wire(ax, 2.2, C_Y, 2.2, AND2[1]-0.2)
    wire(ax, 2.2, AND2[1]-0.2, AND2[0]-agw, AND2[1]-0.2)

    # AND3: a & cin
    wire(ax, 3.0, A_Y, 3.0, AND3[1]+0.2)
    wire(ax, 3.0, AND3[1]+0.2, AND3[0]-agw, AND3[1]+0.2)
    wire(ax, 2.2, C_Y, 2.2, AND3[1]-0.2)
    wire(ax, 2.2, AND3[1]-0.2, AND3[0]-agw, AND3[1]-0.2)

    # AND1 out → OR top
    wire(ax, AND1[0]+agw, AND1[1], 9.0, AND1[1])
    wire(ax, 9.0, AND1[1], 9.0, OR1[1]+0.2)
    wire(ax, 9.0, OR1[1]+0.2, OR1[0]-0.6, OR1[1]+0.2)

    # AND2 out → OR mid (straight)
    wire(ax, AND2[0]+agw, AND2[1], 9.5, AND2[1])
    wire(ax, 9.5, AND2[1], 9.5, OR1[1])
    wire(ax, 9.5, OR1[1], OR1[0]-0.6, OR1[1])

    # AND3 out → OR bottom
    wire(ax, AND3[0]+agw, AND3[1], 9.0, AND3[1])
    wire(ax, 9.0, AND3[1], 9.0, OR1[1]-0.2)
    wire(ax, 9.0, OR1[1]-0.2, OR1[0]-0.6, OR1[1]-0.2)

    # OR → COUT output
    wire(ax, OR1[0]+0.6, OR1[1], 14.5, OR1[1])
    label(ax, 15.6, OR1[1], "cout", fs=13, bold=True, color="#6a0dad")
    ax.add_patch(mpatches.FancyBboxPatch(
        (14.5, OR1[1]-0.22), 1.9, 0.44,
        boxstyle="round,pad=0.05", linewidth=1.5,
        edgecolor="#6a0dad", facecolor="#f3e5f5"))

    # ── junction dots ──
    for x, y in [(3.0, A_Y), (2.6, B_Y), (2.2, C_Y),
                 (3.0, AND1[1]+0.2), (2.6, AND2[1]+0.2),
                 (3.0, AND3[1]+0.2), (2.2, AND2[1]-0.2),
                 (2.2, AND3[1]-0.2), (2.6, AND1[1]-0.2)]:
        ax.plot(x, y, 'o', color="#1a1a2e", ms=5, zorder=5)

    # ── section labels ──
    ax.text(7.5, 8.6, "SUM  path", fontsize=10, color="#2d6a4f",
            fontstyle="italic", ha="center",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#d8f3dc", alpha=0.7))
    ax.text(7.5, 5.3, "COUT path", fontsize=10, color="#e63946",
            fontstyle="italic", ha="center",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#ffe8e8", alpha=0.7))

    # ── legend ──
    legend_items = [
        mpatches.Patch(facecolor="#d8f3dc", edgecolor="#2d6a4f", label="XOR Gate"),
        mpatches.Patch(facecolor="#a8dadc", edgecolor="#1d3557", label="AND Gate"),
        mpatches.Patch(facecolor="#ffe8e8", edgecolor="#e63946", label="OR Gate"),
        mpatches.Patch(facecolor="#fdecea", edgecolor="#c0392b", label="Primary Input"),
        mpatches.Patch(facecolor="#e3f2fd", edgecolor="#1565c0", label="sum  output"),
        mpatches.Patch(facecolor="#f3e5f5", edgecolor="#6a0dad", label="cout output"),
    ]
    ax.legend(handles=legend_items, loc="lower right", fontsize=10,
              framealpha=0.9, edgecolor="#aaa")

    # ── border ──
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.add_patch(mpatches.FancyBboxPatch(
        (0.05, 0.05), 17.9, 10.8,
        boxstyle="round,pad=0.1", linewidth=2,
        edgecolor="#aaa", facecolor="none", zorder=0))

    plt.tight_layout(pad=0.3)
    out_path = os.path.join(OUT, "full_adder_schematic.png")
    plt.savefig(out_path, dpi=180, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close()
    print(f"[OK] Schematic saved → {out_path}")


# ─────────────────────────────────────────────────────────────
# FIGURE 2 – SIMULATION WAVEFORM
# ─────────────────────────────────────────────────────────────

def step_wave(times, values, period=10):
    """Convert sample list to step waveform (t, v) arrays."""
    t, v = [], []
    for i, (ti, vi) in enumerate(zip(times, values)):
        t.append(ti)
        v.append(vi)
        t.append(ti + period - 0.01)
        v.append(vi)
    return np.array(t), np.array(v)


def draw_waveform():
    # All 8 input combinations
    vectors = [
        # a  b  cin  sum  cout
        (0, 0, 0,   0,   0),
        (0, 0, 1,   1,   0),
        (0, 1, 0,   1,   0),
        (0, 1, 1,   0,   1),
        (1, 0, 0,   1,   0),
        (1, 0, 1,   0,   1),
        (1, 1, 0,   0,   1),
        (1, 1, 1,   1,   1),
    ]

    N     = len(vectors)
    PERIOD = 10   # ns per vector
    PROP   = 2    # propagation delay (ns)
    total  = N * PERIOD

    a_v    = [v[0] for v in vectors]
    b_v    = [v[1] for v in vectors]
    cin_v  = [v[2] for v in vectors]
    sum_v  = [v[3] for v in vectors]
    cout_v = [v[4] for v in vectors]

    t_in  = [i * PERIOD         for i in range(N)]
    t_out = [i * PERIOD + PROP  for i in range(N)]

    signals = [
        ("a",    a_v,    t_in,  "#c0392b", "#fdecea"),
        ("b",    b_v,    t_in,  "#e67e22", "#fef9e7"),
        ("cin",  cin_v,  t_in,  "#8e44ad", "#f5eef8"),
        ("sum",  sum_v,  t_out, "#1565c0", "#e3f2fd"),
        ("cout", cout_v, t_out, "#2e7d32", "#e8f5e9"),
    ]

    fig_h = 1.0 + len(signals) * 1.45
    fig, axes = plt.subplots(len(signals), 1, figsize=(16, fig_h),
                              sharex=True, gridspec_kw={"hspace": 0.08})
    fig.patch.set_facecolor("#0d1117")

    # ── title ──
    fig.suptitle("Full Adder – Simulation Waveform  |  All 8 Input Vectors",
                 fontsize=15, fontweight="bold", color="#e6edf3",
                 fontfamily="monospace", y=0.99)

    for ax, (name, vals, t_pts, clr, fillclr) in zip(axes, signals):
        ax.set_facecolor("#161b22")
        for sp in ax.spines.values():
            sp.set_color("#30363d")

        # build step waveform
        tw, vw = step_wave(t_pts, vals, period=PERIOD)
        # clip to total
        tw = np.clip(tw, 0, total)
        vw = np.clip(vw, 0, 1)

        # fill under curve
        ax.fill_between(tw, 0, vw * 0.75,
                        color=fillclr, alpha=0.18, step=None, zorder=1)
        ax.step(tw, vw, where="post", color=clr, lw=2.5, zorder=3)

        # grid lines at each vector boundary
        for i in range(N + 1):
            ax.axvline(i * PERIOD, color="#30363d", lw=0.8, ls="--", zorder=0)

        # signal name
        ax.text(-0.8, 0.38, name, fontsize=12, color=clr,
                fontweight="bold", fontfamily="monospace",
                va="center", ha="right")

        # logic level annotations per cycle
        for i, v in enumerate(vals):
            tc = t_pts[i] + PERIOD / 2
            lv = "1" if v else "0"
            fg = clr if v else "#8b949e"
            ax.text(tc, 0.38, lv, ha="center", va="center",
                    fontsize=10, color=fg, fontweight="bold",
                    fontfamily="monospace", zorder=4)

        ax.set_ylim(-0.15, 1.0)
        ax.set_yticks([])
        ax.tick_params(colors="#8b949e")

    # ── x-axis labels ──
    axes[-1].set_xlim(0, total)
    axes[-1].set_xticks([i * PERIOD + PERIOD/2 for i in range(N)])
    axes[-1].set_xticklabels(
        [f"#{i+1}\na={v[0]} b={v[1]}\ncin={v[2]}" for i, v in enumerate(vectors)],
        fontsize=9, color="#8b949e", fontfamily="monospace")
    axes[-1].set_xlabel("Time (ns)  —  Test Vector", color="#8b949e",
                         fontsize=11, labelpad=6)
    axes[-1].tick_params(axis="x", colors="#8b949e", length=4)

    # ── truth table annotation (right side) ──
    col_hdr = "#e6edf3"
    tbl_x = 1.02
    row_h = 1.0 / (N + 1)
    bbox_ax = axes[2]   # anchor table to middle axes

    tbl_data = [["#", "a", "b", "cin", "sum", "cout"]] + \
               [[str(i+1)] + [str(x) for x in v] for i, v in enumerate(vectors)]

    for ri, row in enumerate(tbl_data):
        for ci, cell in enumerate(row):
            bg = "#21262d" if ri == 0 else ("#0d1117" if ri % 2 == 0 else "#161b22")
            clr_cell = col_hdr if ri == 0 else \
                       ("#1565c0" if ci == 4 and ri > 0 else
                        "#2e7d32" if ci == 5 and ri > 0 else "#c9d1d9")
            fig.text(tbl_x + ci * 0.018, 0.94 - ri * 0.083,
                     cell, fontsize=8.5, color=clr_cell,
                     fontweight="bold" if ri == 0 else "normal",
                     fontfamily="monospace", ha="center",
                     transform=fig.transFigure)

    fig.text(tbl_x + 0.045, 0.98, "Truth Table",
             fontsize=9, color="#8b949e", ha="center",
             fontfamily="monospace", transform=fig.transFigure)

    # ── propagation delay arrow on sum ──
    sum_ax = axes[3]
    sum_ax.annotate(
        "", xy=(PROP, 0.75), xytext=(0, 0.75),
        arrowprops=dict(arrowstyle="->", color="#f0e68c", lw=1.5))
    sum_ax.text(PROP / 2, 0.88, f"tpd={PROP}ns", fontsize=8,
                color="#f0e68c", ha="center", fontfamily="monospace")

    plt.tight_layout(rect=[0, 0, 1.0, 0.98])
    out_path = os.path.join(OUT, "full_adder_waveform.png")
    plt.savefig(out_path, dpi=180, bbox_inches="tight",
                facecolor=fig.get_facecolor())
    plt.close()
    print(f"[OK] Waveform  saved → {out_path}")


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Generating Full Adder visuals...")
    draw_schematic()
    draw_waveform()
    print("\nDone. Open the PNG files in the reports/ directory.")
