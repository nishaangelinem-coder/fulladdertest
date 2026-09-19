"""ngspice differential CIM macro  --  Sec. V-B, V-C, V-D.

Topology (Fig. 10).  A ternary weight w in {-1,0,+1} is two FeFETs on a shared
word line driving complementary bit lines:

    w = +1 : (LVT, HVT)      w = 0 : (HVT, HVT)      w = -1 : (HVT, LVT)

Both bit lines of every column are held at V_BLR by a current-conveyor clamp
that also acts as the ammeter, so the column output is the differential charge
Q_MAC = T_int (I_BL+ - I_BL-) = T_int I_on sum_i x_i w_i.

Parasitics.  BL+, BL- and the shared SL are distributed ladders with per-cell
series resistance and capacitance, grounded (SL) or clamped (BL) at the row-0
end.  The SL return is shared by every active cell in the column, so its IR
drop lowers V_GS for all of them at once -- the origin of the *superlinear*
gain compression in Hamming weight reported in Fig. 12(b).  A lumped BL model
cannot produce this; it has to be distributed.

The cell is emitted as a .subckt whose B-source evaluates the frozen-
polarization reduction of Eq. (11) followed by the unchanged EKV channel, so
the SPICE cell is exact with respect to the self-consistent device rather than
refitted.
"""
from __future__ import annotations
import os, subprocess, tempfile, re
import numpy as np

NGSPICE = os.environ.get('NGSPICE', 'ngspice')

# Interconnect per cell pitch.  NOTE: the manuscript gives the capacitances
# (2 fF and 0.2 fF per cell) but not the series resistances (REVIEW.md, R-4).
# 1 ohm per cell pitch corresponds to ~2 squares of a 28 nm-class M2 line.
WIRE = dict(Rbl=1.0, Cbl=2e-15, Rsl=1.0, Csl=0.2e-15, Rret=2.0)


def _cell_expr(p, ch):
    """B-source current expression for one cell, as a single ngspice string.

    Accepts either the 5-parameter Eq. (11) reduction or the 8-parameter
    two-knee extension needed for the HVT state (see fefet.mor).
    """
    Ut2 = 2.0 * ch.Ut
    g = "(V(wl)-dv)"
    if len(p) == 5:
        v0, khi, dk, vk, w = p
        vmos = (f"({v0:.10e} + {khi:.10e}*{g} - {dk:.10e}*{w:.10e}"
                f"*sp(({g}-{vk:.10e})/{w:.10e}))")
    else:
        v0, klo, dka, va, wa, dki, vi, wi = p
        vmos = (f"({v0:.10e} + {klo:.10e}*{g}"
                f" + {dka:.10e}*{wa:.10e}*sp(({g}-{va:.10e})/{wa:.10e})"
                f" - {dki:.10e}*{wi:.10e}*sp(({g}-{vi:.10e})/{wi:.10e}))")
    vp = f"(({vmos} - {ch.VT0:.10e})/{ch.n:.10e})"
    vs = "V(sl)"
    vd = "V(bl)"
    ifw = f"pow(sp(({vp} - {vs})/{Ut2:.10e}),2)"
    irv = f"pow(sp(({vp} - {vd})/{Ut2:.10e}),2)"
    mud = f"(1/(1 + {ch.theta_mob:.6e}*max({vp},0)))"
    vds = f"abs({vd} - {vs})"
    vsat = f"(1 + {vds}/{ch.Ec * ch.L:.10e})"
    clm = f"(1 + {ch.lam:.6e}*{vds})"
    return f"{ch.Ispec:.10e}*({ifw} - {irv})*{mud}*{clm}/{vsat}"


def subckt_text(p, ch):
    return (".subckt fecell bl sl wl dv=0\n"
            ".func sp(z) = {(z > 30) ? z : ln(1+exp(min(z,30)))}\n"
            "B1 bl sl I = {" + _cell_expr(p, ch) + "}\n"
            ".ends\n")


def build_macro(p_lvt, p_hvt, ch, rows, cols, VBLR=0.30, wire=None, dvt=None):
    """Return (netlist_prefix, node_names).  WL sources are emitted at 0 V and
    driven afterwards from the .control block, so one netlist serves many
    patterns."""
    wire = dict(WIRE, **(wire or {}))
    L = [".title FeFET differential CIM macro",
         ".option gmin=1e-15 reltol=1e-6 abstol=1e-15 vntol=1e-9",
         subckt_text(p_lvt, ch).replace('fecell', 'fecell_l'),
         subckt_text(p_hvt, ch).replace('fecell', 'fecell_h')]
    for i in range(rows):
        L.append(f"Vwl{i} wl{i} 0 DC 0")
    for j in range(cols):
        for s in ('p', 'n'):
            L.append(f"Vbl{s}{j} blh{s}{j} 0 DC {VBLR}")
            L.append(f"Rbl{s}{j}_0 blh{s}{j} bl{s}{j}_0 {wire['Rbl']:.6g}")
        L.append(f"Rsl{j}_ret 0 sl{j}_0 {wire['Rret']:.6g}")
        for i in range(rows):
            for s in ('p', 'n'):
                L.append(f"C{s}{j}_{i} bl{s}{j}_{i} 0 {wire['Cbl']:.6g}")
                if i < rows - 1:
                    L.append(f"R{s}{j}_{i} bl{s}{j}_{i} bl{s}{j}_{i+1} {wire['Rbl']:.6g}")
            L.append(f"Csl{j}_{i} sl{j}_{i} 0 {wire['Csl']:.6g}")
            if i < rows - 1:
                L.append(f"Rsl{j}_{i} sl{j}_{i} sl{j}_{i+1} {wire['Rsl']:.6g}")
    return L, wire


def place_cells(L, W, rows, cols, dvt=None):
    """Instantiate the two FeFETs of every ternary weight.

    W : (rows, cols) integer matrix in {-1, 0, +1}
    dvt : optional (rows, cols, 2) threshold offsets for Monte Carlo
    """
    for i in range(rows):
        for j in range(cols):
            w = int(W[i, j])
            kp = 'l' if w == +1 else 'h'
            kn = 'l' if w == -1 else 'h'
            dp = 0.0 if dvt is None else float(dvt[i, j, 0])
            dn = 0.0 if dvt is None else float(dvt[i, j, 1])
            L.append(f"Xp{i}_{j} blp{j}_{i} sl{j}_{i} wl{i} fecell_{kp} dv={dp:.8g}")
            L.append(f"Xn{i}_{j} bln{j}_{i} sl{j}_{i} wl{i} fecell_{kn} dv={dn:.8g}")
    return L


def run_patterns(L, rows, cols, patterns, VREAD, extra=()):
    """Run one .op per activation pattern inside a single ngspice invocation.

    Returns an array of shape (n_patterns, cols) of differential currents
    I_BL+ - I_BL-, in amperes.
    """
    ctl = ['.control', 'set noaskquit', 'set nobreak', 'set filetype=ascii']
    for k, x in enumerate(patterns):
        for i in range(rows):
            ctl.append(f"alter Vwl{i} dc = {VREAD if x[i] else 0.0:.8g}")
        ctl.append("op")
        for j in range(cols):
            ctl.append(f'let d{j} = i(Vblp{j}) - i(Vbln{j})')
            ctl.append(f'echo MACROW {k} {j}')
            ctl.append(f'print d{j}')
    ctl += list(extra) + ['quit', '.endc', '.end']
    txt = '\n'.join(L + ctl) + '\n'
    out = _ngspice(txt)
    res = np.zeros((len(patterns), cols))
    key = None
    for line in out.splitlines():
        mm = re.match(r'\s*MACROW\s+(\d+)\s+(\d+)\s*$', line)
        if mm:
            key = (int(mm.group(1)), int(mm.group(2))); continue
        if key is not None:
            vv = re.match(r'\s*d\d+\s*=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)', line)
            if vv:
                # ngspice reports source current flowing INTO the + terminal, so
                # the current delivered to the array is the negation.
                res[key] = -float(vv.group(1)); key = None
    return res, out, txt


def _ngspice(text):
    with tempfile.NamedTemporaryFile('w', suffix='.cir', delete=False) as fh:
        fh.write(text); path = fh.name
    try:
        r = subprocess.run([NGSPICE, '-b', path], capture_output=True, text=True,
                           timeout=1800)
        return r.stdout + '\n' + r.stderr
    finally:
        os.unlink(path)


def run_tran(L, rows, cols, x, VREAD, tstop=2e-9, tstep=1e-12, tr=50e-12):
    """Transient word-line step; returns (t, I_diff[cols]) for settling analysis."""
    L = [l for l in L]
    for i in range(rows):
        v = VREAD if x[i] else 0.0
        L = [(f"Vwl{i} wl{i} 0 PWL(0 0 {tr:.6g} {v:.8g})" if l.startswith(f"Vwl{i} ")
              else l) for l in L]
    ctl = ['.control', 'set noaskquit', f'tran {tstep:.6g} {tstop:.6g} 0 {tstep:.6g}']
    for j in range(cols):
        ctl.append(f'let d{j} = i(Vblp{j}) - i(Vbln{j})')
    ctl.append('set wr_singlescale')
    ctl.append('wrdata /dev/stdout ' + ' '.join(f'd{j}' for j in range(cols)))
    ctl += ['quit', '.endc', '.end']
    out = _ngspice('\n'.join(L + ctl) + '\n')
    rowsv = []
    for line in out.splitlines():
        p = line.split()
        if len(p) == cols + 1:
            try:
                rowsv.append([float(v) for v in p])
            except ValueError:
                pass
    if not rowsv:
        return np.array([]), np.array([])
    A = np.array(rowsv)
    return A[:, 0], -A[:, 1:]


def single_cell_Ion(p_lvt, ch, VREAD, VBLR):
    """On-current of one LVT cell at the read point, with no parasitics."""
    L = ['.title ion', '.option gmin=1e-15', subckt_text(p_lvt, ch),
         f'Vwl wl 0 DC {VREAD:.8g}', f'Vd bl 0 DC {VBLR:.8g}', 'Vs sl 0 DC 0',
         'X1 bl sl wl fecell dv=0',
         '.control', 'set noaskquit', 'op', 'let dd = i(Vd)',
         'echo MACROW 0 0', 'print dd', 'quit', '.endc', '.end']
    out = _ngspice('\n'.join(L) + '\n')
    m = re.search(r'dd\s*=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)', out)
    return -float(m.group(1)) if m else float('nan')
