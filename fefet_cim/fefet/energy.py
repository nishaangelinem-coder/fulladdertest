"""Energy model and TOPS/W  --  Sec. VI-D.

Every term is accounted explicitly; the breakdown is the result, not the
headline number.

    bit line        V_BLR I_on T_int
    word line       (1/2) C_WL V_READ^2  amortised over the columns driven
    ADC             FoM * 2^B / N_rows       (per binary MAC)
    digital         shift-add accumulation

C_WL is the series FE/MOS gate capacitance of the driven cells plus wire, not
the ferroelectric capacitance alone: during a read the stack is a capacitive
divider and the driver charges the series combination.
"""
from __future__ import annotations
import numpy as np
from .const import EPS0


def wordline_cap(C_fe, C_il, area, cols, C_wire_per_cell=0.5e-15):
    """Series FE/MOS gate capacitance of the driven cells plus word-line wire."""
    c_cell = area * (C_fe * C_il) / (C_fe + C_il)
    return 2.0 * cols * (c_cell + C_wire_per_cell)      # 2 FeFETs per weight


def breakdown(Ion, VBLR, Tint, C_wl, VREAD, cols, rows, adc_bits,
              adc_fom=3e-15, e_digital=0.05e-15):
    """Energy per 1b x 1b MAC, in joules, term by term."""
    e_bl = VBLR * Ion * Tint                             # per active cell
    e_wl = 0.5 * C_wl * VREAD ** 2 / cols                # amortised over columns
    e_adc = adc_fom * (2 ** adc_bits) / rows             # amortised over rows
    e = dict(bitline=e_bl, wordline=e_wl, adc=e_adc, digital=e_digital)
    e['total'] = sum(e.values())
    e['frac'] = {k: v / e['total'] for k, v in e.items() if k != 'total'}
    e['TOPSW'] = 2.0 / e['total'] / 1e12                 # 1 MAC = 2 ops
    return e


def tops_sensitivity(Ion, VBLR, Tint, C_wl, VREAD, cols, adc_bits,
                     foms=(1e-15, 3e-15, 10e-15), rows=(32, 64, 128)):
    """Table IV: efficiency vs. the two assumptions that actually move it."""
    return {int(r): {float(f * 1e15):
                     breakdown(Ion, VBLR, Tint, C_wl, VREAD, cols, r,
                               adc_bits, f)['TOPSW']
                     for f in foms} for r in rows}
