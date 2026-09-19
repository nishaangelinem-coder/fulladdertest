#!/usr/bin/env python3
"""exp1_device.py  --  Section IV: device-level characterisation.

Regenerates Figs. 4-8 and Table II, plus the two constraint checks of
Sec. II-B and II-D that the paper states as requirements rather than choices:

  R2  transfer characteristics, memory window, subthreshold swing
  R3  the depolarization catastrophe  (trap ensemble disabled -> no retention)
  R4  write energy / latency / window trade-off
  R5  retention 1 ns -> 10 yr at 300/358/398 K
  R6  ferroelectric thickness scaling
  R7  Monte Carlo variability (300 samples)
  R2d the write/retention compatibility bound, Eq. (10)
"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt

from fefet.const import THETA_REF, NOMINAL, EPS0
from fefet.device import MFISDevice, _cc_threshold

R = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
FIG = os.path.join(R, 'figures'); TAB = os.path.join(R, 'tables')
SCALED = dict(W=80e-9, L=30e-9)      # aggressively scaled cell
CIMCELL = dict(W=200e-9, L=200e-9)   # 0.040 um^2 CIM cell


def _theta():
    p = os.path.join(R, 'calibration.json')
    if os.path.exists(p):
        return json.load(open(p))['theta']
    return dict(THETA_REF)


def poled(theta, sign, geom, tp=100e-9, Vw=4.5, relax=1.0, T=300.0, **kw):
    d = MFISDevice(theta, T=T, **geom, **kw)
    d.write(sign * Vw, tp)
    d.relax(relax)
    return d


# ------------------------------------------------- R2: transfer / window ---
def r2_transfer(theta, geom, tag):
    vg = np.linspace(-1.0, 4.0, 501)
    out = {}
    for s, lbl in ((+1, 'LVT'), (-1, 'HVT')):
        d = poled(theta, s, geom)
        vmos = d.vmos_curve(vg)
        i = d.ch.id(vmos, 0.1)
        out[lbl] = dict(vg=vg, i=i, vmos=vmos,
                        vt=_cc_threshold(vg, i, 1e-7 * d.ch.W / d.ch.L),
                        P=float(d.fe.P), sig=float(d.tr.sigma))
        # subthreshold swing over the decade below threshold
        li = np.log10(np.maximum(i, 1e-300))
        m = (li > li.min() + 2) & (li < np.log10(1e-7 * d.ch.W / d.ch.L))
        out[lbl]['ss'] = float(1e3 / np.gradient(li, vg)[m].max()) if m.sum() > 4 else float('nan')
        out[lbl]['ion'] = float(np.interp(1.2, vg, i))
    mw = out['HVT']['vt'] - out['LVT']['vt']
    ion_off = out['LVT']['ion'] / max(out['HVT']['ion'], 1e-300)

    fig, ax = plt.subplots(1, 2, figsize=(9.2, 3.7))
    for lbl, c in (('LVT', 'C0'), ('HVT', 'C3')):
        ax[0].semilogy(vg, np.maximum(out[lbl]['i'], 1e-20), c, label=lbl)
        ax[1].plot(vg, out[lbl]['i'] * 1e6, c, label=lbl)
    ax[0].axhline(1e-7 * CIMCELL['W'] / CIMCELL['L'] if geom is CIMCELL else
                  1e-7 * geom['W'] / geom['L'], color='k', ls=':', lw=.8)
    ax[0].set_xlabel('$V_G$ (V)'); ax[0].set_ylabel('$I_D$ (A)')
    ax[0].set_title('(a) log, MW = %.3f V' % mw); ax[0].legend(); ax[0].grid(alpha=.3)
    ax[0].set_ylim(1e-20, 1e-3)
    ax[1].set_xlabel('$V_G$ (V)'); ax[1].set_ylabel(r'$I_D$ ($\mu$A)')
    ax[1].set_title('(b) linear'); ax[1].legend(); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig4_transfer_%s.png' % tag), dpi=170)
    return dict(mw=float(mw), on_off=float(ion_off),
                **{k: {kk: (float(vv) if np.isscalar(vv) else None)
                       for kk, vv in v.items() if kk in ('vt', 'ss', 'ion', 'P', 'sig')}
                   for k, v in out.items()})


# --------------------------------------- R3: the depolarization catastrophe ---
def r3_depolarization(theta, geom):
    """Is interfacial charge compensation *required* for retention (Sec. II-B)?

    The manuscript states the constraint absolutely: an MFIS stack without
    interfacial trapping "back-switches in nanoseconds regardless of the
    ferroelectric quality".  The decision-relevant observable is the memory
    window, not the bare polarization, so both are reported here with the trap
    ensemble enabled and disabled.
    """
    res = {}
    for name, tkw in (('with traps', {}), ('no traps', dict(smax_total=1e-12))):
        vt, Pfin, sfin, Edep, traces = {}, {}, {}, {}, {}
        for sgn, lbl in ((+1, 'LVT'), (-1, 'HVT')):
            d = MFISDevice(theta, **geom, trap_kw=tkw)
            d.write(sgn * 4.5, 100e-9)
            P0 = float(d.fe.P)
            grid = np.logspace(-12, 2, 113)
            prev, Ps, t10 = 0.0, [], None
            for t in grid:
                st = d.solve(0.0, t - prev); prev = t
                Ps.append(float(st['P']))
                if t10 is None and abs(st['P']) < 0.1 * abs(P0):
                    t10 = t
            vt[lbl] = d.vt(); Pfin[lbl] = float(d.fe.P); sfin[lbl] = float(d.tr.sigma)
            Edep[lbl] = float(abs(d.solve(0.0, 0.0, commit=False)['E_fe']))
            traces[lbl] = dict(P0=P0, t10=t10, t=grid.tolist(), P=Ps)
        res[name] = dict(MW=vt['HVT'] - vt['LVT'], vt=vt, P=Pfin, sigma=sfin,
                         Edep=Edep, traces=traces,
                         Pr_uC_cm2={k: 1e2 * v for k, v in Pfin.items()})
    Pr = theta['Psw']
    C_il = EPS0 * NOMINAL['eps_il'] / NOMINAL['t_il']
    res['V_IL_required_full_Psw'] = float(Pr / C_il)
    res['V_IL_required_stabilised'] = float(
        abs(res['with traps']['P']['HVT']) / C_il)
    res['MW_ratio'] = res['with traps']['MW'] / max(res['no traps']['MW'], 1e-9)

    fig, ax = plt.subplots(figsize=(5.4, 3.8))
    for name, ls in (('with traps', '-'), ('no traps', '--')):
        for lbl, c in (('LVT', 'C0'), ('HVT', 'C3')):
            tr = res[name]['traces'][lbl]
            ax.semilogx(tr['t'], np.array(tr['P']) * 1e2, ls, color=c, lw=1.3,
                        label='%s, %s' % (lbl, name))
    ax.set_xlabel('time after write (s)')
    ax.set_ylabel(r'$P$ ($\mu$C/cm$^2$)')
    ax.set_title('Depolarization self-limitation')
    ax.legend(fontsize=7); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig_depolarization.png'), dpi=170)
    return res


# ------------------------------------------------- R4: write energy/window ---
def r4_write(theta, geom, tag):
    amps = np.array([2.5, 3.0, 3.5, 4.0, 4.5, 5.0])
    widths = np.logspace(-9, -5, 13)
    MW = np.zeros((amps.size, widths.size)); EW = np.zeros_like(MW)
    area = geom['W'] * geom['L']
    for i, A in enumerate(amps):
        for j, tp in enumerate(widths):
            vts, ew = [], 0.0
            for s in (+1, -1):
                d = MFISDevice(theta, **geom)
                e = _write_energy(d, s * A, tp, area)
                d.relax(1.0); vts.append(d.vt())
                ew += e
            MW[i, j] = vts[1] - vts[0]; EW[i, j] = ew / 2.0
    # Minimum-energy point subject to MW > 1 V.  A latency bound is applied as
    # well: without one the optimiser walks out to the multi-microsecond
    # plateau, which is energetically optimal and useless for a CIM write.
    best = {}
    for crit, tmax in (('unbounded', np.inf), ('tp<=100ns', 100e-9)):
        ok = (MW > 1.0) & (np.broadcast_to(widths, MW.shape) <= tmax)
        if ok.any():
            k = np.argmin(np.where(ok, EW, np.inf))
            i, j = np.unravel_index(k, EW.shape)
            best[crit] = dict(V=float(amps[i]), tp=float(widths[j]),
                              E=float(EW[i, j]), MW=float(MW[i, j]))

    fig, ax = plt.subplots(1, 3, figsize=(13.2, 3.8))
    for i, A in enumerate(amps):
        ax[0].semilogx(widths, MW[i], 'o-', ms=3, label='%.1f V' % A)
        ax[1].loglog(widths, EW[i] * 1e15, 'o-', ms=3, label='%.1f V' % A)
    ax[0].axhline(1.0, color='k', ls=':'); ax[0].set_xlabel('$t_p$ (s)')
    ax[0].set_ylabel('MW (V)'); ax[0].set_title('(a) memory window')
    ax[0].legend(fontsize=7); ax[0].grid(alpha=.3)
    ax[1].set_xlabel('$t_p$ (s)'); ax[1].set_ylabel('$E_w$ (fJ/bit)')
    ax[1].set_title('(b) write energy'); ax[1].legend(fontsize=7); ax[1].grid(alpha=.3)
    sc = ax[2].scatter(EW.ravel() * 1e15, MW.ravel(),
                       c=np.log10(np.broadcast_to(widths, MW.shape)).ravel(),
                       s=18, cmap='viridis')
    ax[2].set_xscale('log'); ax[2].set_xlabel('$E_w$ (fJ/bit)'); ax[2].set_ylabel('MW (V)')
    ax[2].set_title('(c) energy-window trade-off')
    plt.colorbar(sc, ax=ax[2], label=r'$\log_{10} t_p$'); ax[2].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig5_write_%s.png' % tag), dpi=170)
    return dict(amps=amps.tolist(), widths=widths.tolist(),
                MW=MW.tolist(), EW=EW.tolist(), best=best)


def _write_energy(d, Vg, tp, area, nsub=24):
    """E_w = A * int V_G dQ_g, the work done by the gate driver.

    Q_g is the charge on the metal gate, i.e. the displacement in the
    ferroelectric, Q_g = eps0 eps_FE E_FE + P.  It is NOT Q_MOS: the two differ
    by the trapped sheet charge sigma_it, which the driver does not supply.
    The driver holds V_G constant for the duration of the pulse, so the work is
    V_G times the net charge delivered from the pre-pulse state to the end of
    the pulse; taking the sum of |dQ| over sub-steps would double-count any
    non-monotone excursion of the displacement during switching.
    """
    st0 = d.solve(0.0, 0.0, commit=False)
    Qg0 = EPS0 * d.eps_fe * float(st0['E_fe']) + float(st0['P'])
    edges = np.concatenate(([0.0], np.logspace(np.log10(tp) - 6, np.log10(tp), nsub)))
    for a, b in zip(edges[:-1], edges[1:]):
        st = d.solve(Vg, b - a)
    Qg1 = EPS0 * d.eps_fe * float(st['E_fe']) + float(st['P'])
    return abs(Vg) * abs(Qg1 - Qg0) * area


# -------------------------------------------------------------- R5: retention ---
def r5_retention(theta, geom, tag):
    Ts = (300.0, 358.0, 398.0)
    grid = np.logspace(-9, np.log10(3.1536e8), 96)
    out = {}
    for T in Ts:
        vt = {}
        for s, lbl in ((+1, 'LVT'), (-1, 'HVT')):
            d = MFISDevice(theta, T=T, **geom)
            d.write(s * 4.5, 100e-9)
            prev, v = 0.0, []
            for t in grid:
                d.solve(0.0, t - prev); prev = t
                v.append(d.vt(n=601, Vg_lo=-2.0, Vg_hi=4.5))
            vt[lbl] = np.array(v)
        out[T] = dict(t=grid, LVT=vt['LVT'], HVT=vt['HVT'], MW=vt['HVT'] - vt['LVT'])
    m300 = out[300.0]['MW']
    i1, i10 = np.argmin(abs(grid - 1.0)), -1
    slope = (m300[i1] - m300[i10]) / (np.log10(grid[i10]) - np.log10(grid[i1]))

    fig, ax = plt.subplots(1, 2, figsize=(9.6, 3.8))
    for T, c in zip(Ts, ('C0', 'C1', 'C3')):
        ax[0].semilogx(grid, out[T]['MW'], c, label='%d K' % T)
        ax[1].semilogx(grid, out[T]['LVT'], c, lw=1.2)
        ax[1].semilogx(grid, out[T]['HVT'], c, lw=1.2, ls='--')
    for x, lbl in ((1.0, '1 s'), (3.1536e8, '10 yr')):
        ax[0].axvline(x, color='k', ls=':', lw=.7)
    ax[0].set_xlabel('time (s)'); ax[0].set_ylabel('MW (V)')
    ax[0].set_title('(a) window retention (%.0f mV/dec)' % (1e3 * slope))
    ax[0].legend(); ax[0].grid(alpha=.3)
    ax[1].set_xlabel('time (s)'); ax[1].set_ylabel('$V_T$ (V)')
    ax[1].set_title('(b) state thresholds (solid LVT, dashed HVT)'); ax[1].grid(alpha=.3)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig6_retention_%s.png' % tag), dpi=170)

    ser = {str(int(T)): dict(MW_1s=float(np.interp(1.0, grid, out[T]['MW'])),
                             MW_10yr=float(out[T]['MW'][-1]),
                             dLVT_10yr=float(out[T]['LVT'][-1] -
                                             np.interp(1.0, grid, out[T]['LVT'])))
           for T in Ts}
    return dict(per_T=ser, slope_mV_dec=float(1e3 * slope),
                t=grid.tolist(), MW300=m300.tolist())


# ------------------------------------------------------------ R6: thickness ---
def r6_thickness(theta, geom):
    rows = []
    for tfe in (5e-9, 7e-9, 10e-9, 13e-9, 16e-9):
        Vw = 0.55e9 * tfe          # hold E_w constant at 5.5 MV/cm
        vt1s, vt10, ew = [], [], 0.0
        for s in (+1, -1):
            d = MFISDevice(theta, t_fe=tfe, **geom)
            ew += _write_energy(d, s * Vw, 100e-9, geom['W'] * geom['L'])
            d.relax(1.0); vt1s.append(d.vt())
            d2 = MFISDevice(theta, t_fe=tfe, T=358.0, **geom)
            d2.write(s * Vw, 100e-9); d2.relax(3.1536e8); vt10.append(d2.vt())
        rows.append(dict(t_fe_nm=tfe * 1e9, Vwrite=Vw,
                         MW_1s=vt1s[1] - vt1s[0], MW_10yr=vt10[1] - vt10[0],
                         Ew_fJ=ew / 2.0 * 1e15))
    fig, ax = plt.subplots(figsize=(5.2, 3.8))
    t = [r['t_fe_nm'] for r in rows]
    ax.plot(t, [r['MW_1s'] for r in rows], 'o-', label='MW (1 s)')
    ax.plot(t, [r['MW_10yr'] for r in rows], 's--', label='MW (10 yr, 358 K)')
    ax.set_xlabel('$t_{FE}$ (nm)'); ax.set_ylabel('MW (V)'); ax.grid(alpha=.3)
    a2 = ax.twinx(); a2.plot(t, [r['Ew_fJ'] for r in rows], '^-', color='C3')
    a2.set_ylabel('$E_w$ (fJ)', color='C3')
    ax.legend(loc='upper left', fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig7_thickness.png'), dpi=170)
    with open(os.path.join(TAB, 'table2_thickness.md'), 'w') as fh:
        fh.write('# Table II -- ferroelectric thickness scaling (reproduction)\n\n'
                 '| t_FE (nm) | V_write (V) | MW 1 s (V) | MW 10 yr/358 K (V) | E_w (fJ) |\n'
                 '|---|---|---|---|---|\n')
        for r in rows:
            fh.write('| %.0f | %.2f | %.2f | %.2f | %.2f |\n' %
                     (r['t_fe_nm'], r['Vwrite'], r['MW_1s'], r['MW_10yr'], r['Ew_fJ']))
    return rows


# ---------------------------------------------------------- R7: variability ---
def r7_variability(theta, geom, tag, n=300, seed=31415):
    """300-sample Monte Carlo, advanced as one batched solve.

    Every spread in the ensemble is an areal average over the gate footprint
    -- grain-to-grain scatter of the activation field, of the switchable
    polarization and of the trap capacity, plus random dopant fluctuation --
    so all of them scale as (WL)^-1/2 by Pelgrom's law.  The spreads are
    therefore declared at one reference area and transported to the geometry
    under test.  This is the entire basis of the area/aspect-ratio decoupling
    of Sec. VI-A: sigma_VT is set by WL, the read current by W/L, and the two
    can be chosen independently.
    """
    A_REF = 80e-9 * 30e-9                 # spreads below are quoted at this area
    SPREAD = dict(Ea0=0.05, Psw=0.04, trap=0.10, W=0.03, rdf=35e-3)
    area = geom['W'] * geom['L']
    k = np.sqrt(A_REF / area)             # Pelgrom transport factor

    rng = np.random.default_rng(seed)
    ea = rng.normal(1.0, SPREAD['Ea0'] * k, n)
    ps = rng.normal(1.0, SPREAD['Psw'] * k, n)
    tc = np.clip(rng.normal(1.0, SPREAD['trap'] * k, n), 0.05, None)
    ww = np.clip(rng.normal(1.0, SPREAD['W'] * k, n), 0.2, None)
    rdf = rng.normal(0.0, SPREAD['rdf'] * k, n)

    vg = np.linspace(-1.5, 4.5, 301)
    res = {}
    for s, lbl in ((+1, 'LVT'), (-1, 'HVT')):
        d = MFISDevice(theta, **geom, batch=n)
        d.fe.spread(ea_scale=ea, psw_scale=ps)
        d.tr.scale_capacity(tc)
        d.write(s * 4.5, 100e-9); d.relax(1.0)
        vmos = d.vmos_curve(vg)
        # RDF enters as a rigid shift of the channel threshold; the width
        # spread scales the current but not the threshold.
        i = d.ch.id(vmos - rdf[:, None], 0.1) * ww[:, None]
        icrit = 1e-7 * d.ch.W / d.ch.L
        vt = np.array([_cc_threshold(vg, i[q], icrit) for q in range(n)])
        ion = np.array([np.interp(1.2, vg, i[q]) for q in range(n)])
        res[lbl] = dict(vt=vt, ion=ion)
    mw = res['HVT']['vt'] - res['LVT']['vt']
    cv = float(np.std(res['LVT']['ion']) / np.mean(res['LVT']['ion']))

    fig, ax = plt.subplots(1, 3, figsize=(13.0, 3.7))
    for lbl, c in (('LVT', 'C0'), ('HVT', 'C3')):
        ax[0].hist(res[lbl]['vt'], bins=28, alpha=.65, color=c,
                   label=r'%s  $\sigma$=%.1f mV' % (lbl, 1e3 * np.std(res[lbl]['vt'])))
    ax[0].set_xlabel('$V_T$ (V)'); ax[0].set_ylabel('count')
    ax[0].set_title('(a) threshold'); ax[0].legend(fontsize=8)
    ax[1].hist(mw, bins=28, color='C2')
    ax[1].set_xlabel('MW (V)')
    ax[1].set_title(r'(b) window  $\sigma$=%.1f mV' % (1e3 * mw.std()))
    from scipy import stats
    stats.probplot(res['LVT']['ion'] / res['LVT']['ion'].mean(), plot=ax[2])
    ax[2].set_title('(c) read current, CV = %.1f %%' % (100 * cv))
    for a_ in ax:
        a_.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, 'fig8_variability_%s.png' % tag), dpi=170)
    return dict(sigma_VT_LVT=float(np.std(res['LVT']['vt'])),
                sigma_VT_HVT=float(np.std(res['HVT']['vt'])),
                sigma_MW=float(mw.std()), CV_Ion=cv, n=n,
                pelgrom_factor=float(k), area_um2=float(area * 1e12),
                mean_Ion=float(res['LVT']['ion'].mean()),
                mean_VT_LVT=float(res['LVT']['vt'].mean()),
                mean_VT_HVT=float(res['HVT']['vt'].mean()))


# ------------------------------------------- R2d: write/retention bound Eq.(10) ---
def r2d_bound(theta):
    tr, tw, tau0 = 3.1536e8, 10e-9, theta['tau0']
    a = np.linspace(1.0, 4.0, 121)
    ratio = (np.log(tr / tau0) / np.log(tw / tau0)) ** (1.0 / a)
    fig, ax = plt.subplots(figsize=(5.0, 3.6))
    ax.plot(a, ratio, 'C0')
    ax.axhline(2.45, color='k', ls=':'); ax.axvline(2.5, color='k', ls=':')
    ax.axvline(theta['alpha'], color='C3', ls='--',
               label=r'extracted $\alpha$ = %.2f' % theta['alpha'])
    ax.set_xlabel(r'Merz exponent $\alpha$'); ax.set_ylabel(r'required $E_w/E_{dep}$')
    ax.set_yscale('log'); ax.legend(); ax.grid(alpha=.3)
    ax.set_title('Eq. (10): 10 ns write with 10 yr retention')
    fig.tight_layout(); fig.savefig(os.path.join(FIG, 'fig_eq10_bound.png'), dpi=170)
    f = lambda al: float((np.log(tr / tau0) / np.log(tw / tau0)) ** (1.0 / al))
    return dict(ratio_at_alpha1=f(1.0), ratio_at_alpha25=f(2.5),
                ratio_at_extracted=f(theta['alpha']), alpha=theta['alpha'],
                lnratio=float(np.log(tr / tau0) / np.log(tw / tau0)))


def main():
    t0 = time.time(); th = _theta(); out = {'theta': th}
    print('== R2  transfer / memory window =============================')
    out['r2_cim'] = r2_transfer(th, CIMCELL, 'cim')
    out['r2_scaled'] = r2_transfer(th, SCALED, 'scaled')
    for k in ('r2_cim', 'r2_scaled'):
        o = out[k]
        print('  %-10s LVT %.3f V  HVT %.3f V  MW %.3f V  SS %.1f/%.1f mV/dec  on/off %.2e'
              % (k, o['LVT']['vt'], o['HVT']['vt'], o['mw'],
                 o['LVT']['ss'], o['HVT']['ss'], o['on_off']))
    print('== R2d write/retention bound, Eq. (10) ======================')
    out['r2d'] = r2d_bound(th)
    print('  required Ew/Edep : alpha=1 -> %.2f | alpha=2.5 -> %.2f | extracted %.2f -> %.2f'
          % (out['r2d']['ratio_at_alpha1'], out['r2d']['ratio_at_alpha25'],
             th['alpha'], out['r2d']['ratio_at_extracted']))
    print('== R3  depolarization catastrophe ===========================')
    out['r3'] = r3_depolarization(th, CIMCELL)
    for k in ('with traps', 'no traps'):
        o = out['r3'][k]
        print('  %-11s MW=%.3f V  P_LVT=%+.2f / P_HVT=%+.2f uC/cm^2  '
              'Edep=%.2f/%.2f MV/cm'
              % (k, o['MW'], o['Pr_uC_cm2']['LVT'], o['Pr_uC_cm2']['HVT'],
                 o['Edep']['LVT'] / 1e8, o['Edep']['HVT'] / 1e8))
    print('  traps raise the window by %.2fx' % out['r3']['MW_ratio'])
    print('  V_IL to screen full Psw through 0.8 nm IL   = %.2f V  (unavailable)'
          % out['r3']['V_IL_required_full_Psw'])
    print('  V_IL to screen the *stabilised* charge      = %.2f V'
          % out['r3']['V_IL_required_stabilised'])
    print('== R4  write energy =========================================')
    out['r4'] = r4_write(th, SCALED, 'scaled')
    for tag, b in out['r4']['best'].items():
        print('  min-energy MW>1 V [%-9s]: %.1f V / %-8.4g ns -> %.3f fJ/bit (MW %.2f V)'
              % (tag, b['V'], b['tp'] * 1e9, b['E'] * 1e15, b['MW']))
    print('== R5  retention ============================================')
    out['r5'] = r5_retention(th, CIMCELL, 'cim')
    for T, v in out['r5']['per_T'].items():
        print('  %s K : MW(1 s)=%.3f V  MW(10 yr)=%.3f V  dVT_LVT(10 yr)=%+.3f V'
              % (T, v['MW_1s'], v['MW_10yr'], v['dLVT_10yr']))
    print('  window closure = %.0f mV/decade' % out['r5']['slope_mV_dec'])
    print('== R6  thickness scaling ====================================')
    out['r6'] = r6_thickness(th, CIMCELL)
    for r in out['r6']:
        print('  t_FE=%2.0f nm Vw=%.2f V  MW(1s)=%.2f V  MW(10yr,358K)=%.2f V  Ew=%.2f fJ'
              % (r['t_fe_nm'], r['Vwrite'], r['MW_1s'], r['MW_10yr'], r['Ew_fJ']))
    print('== R7  variability ==========================================')
    out['r7_scaled'] = r7_variability(th, SCALED, 'scaled')
    out['r7_cim'] = r7_variability(th, CIMCELL, 'cim')
    for k in ('r7_scaled', 'r7_cim'):
        o = out[k]
        print('  %-10s area=%.4f um^2  sigma_VT=%.1f mV  sigma_MW=%.1f mV  CV(Ion)=%.1f %%  Ion=%.3f uA'
              % (k, o['area_um2'], 1e3 * o['sigma_VT_LVT'], 1e3 * o['sigma_MW'],
                 100 * o['CV_Ion'], 1e6 * o['mean_Ion']))
    print('\nwall time %.1f s' % (time.time() - t0))
    with open(os.path.join(R, 'device.json'), 'w') as fh:
        json.dump(out, fh, indent=2, default=lambda o: None)
    return out


if __name__ == '__main__':
    main()
