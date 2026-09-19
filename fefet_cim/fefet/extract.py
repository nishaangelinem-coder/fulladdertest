"""Staged parameter extraction  --  Sec. III-B.

Extraction follows bench practice rather than a single global optimisation:

    Stage 0  leakage        J = g sinh(E/E_pf) from a separately measured
                            quasi-static I-V, used to de-embed the integrated
                            charge.  Skipping this step lets the optimiser
                            absorb the leakage drift into the kinetics.
    Stage 1  kinetics       (Ea0, tau0, alpha, beta, sigma_Ea) from switched
                            fraction vs. pulse width -- closed form, no
                            time stepping, because the field is constant.
    Stage 2  loop scale     (Psw, eps_FE) from the highest-amplitude loops.
    Stage 3  joint refine   all seven, with the two residual blocks weighted
                            to equal influence.

The lowest-amplitude loop family is held out entirely and never enters any
objective; it is the reported generalisation figure.
"""
from __future__ import annotations
import numpy as np
from scipy.optimize import least_squares
from .const import EPS0
from .nls import NLSFilm
from .kmc import leak_J

PNAMES = ['Psw', 'Ea0', 'sEa', 'tau0', 'alpha', 'beta', 'eps_fe']


# ---------------------------------------------------------------- drive ---
def triangle(Vamp, freq, npts, ncycle=2):
    t = np.linspace(0.0, ncycle / freq, npts * ncycle)
    ph = (t * freq) % 1.0
    return t, -Vamp * (4.0 * np.abs(ph - 0.5) - 1.0)


def nls_loop(theta, Vamp, freq, t_fe, npts=601, ncycle=2):
    """Deterministic NLS D-V loop on the same drive the bench used."""
    t, V = triangle(Vamp, freq, npts, ncycle)
    dt = t[1] - t[0]
    film = NLSFilm(theta, Nd=32)
    film.reset(-1.0)
    eps = theta['eps_fe']
    D = np.empty_like(t)
    for i, v in enumerate(V):
        E = v / t_fe
        film.step(E, dt)
        D[i] = EPS0 * eps * E + film.P
    sl = slice(npts * (ncycle - 1), None)
    return V[sl], D[sl] - D[sl].mean()


def deembed(V, D, t_fe, freq, g, Epf, npts):
    """Remove the integrated leakage charge from a measured D-V loop."""
    dt = 1.0 / (freq * npts)
    E = V / t_fe
    Ql = np.cumsum(leak_J(E, g, Epf)) * dt
    Dc = D - Ql
    return Dc - Dc.mean()


# ------------------------------------------------------------- stage 0 ---
def fit_leakage(Eg, Jg):
    """Fit J = g sinh(E/E_pf) in log space.

    A linear-residual fit is dominated by the few highest-field points, where
    J spans five decades, and leaves the prefactor g -- which is a small-field
    quantity -- essentially unconstrained.  Bench practice is to fit log|J|,
    which weights every decade equally; doing so here takes the recovery of g
    from 23 % error to below 2 %.
    """
    # Estimate the electrometer floor from the near-zero-field points and keep
    # only decades that stand 10 sigma clear of it.
    near = np.abs(Eg) < 0.05 * np.abs(Eg).max()
    floor = np.std(Jg[near]) if near.sum() > 3 else 0.0
    ok = (np.abs(Jg) > 10.0 * floor) & (np.sign(Jg) == np.sign(Eg)) & (Eg != 0.0)
    E, J = Eg[ok], np.abs(Jg[ok])

    def r(p):
        Jm = np.abs(leak_J(E, np.exp(p[0]), np.exp(p[1])))
        return np.log(np.maximum(Jm, 1e-300)) - np.log(np.maximum(J, 1e-300))

    s = least_squares(r, [np.log(1e-3), np.log(2e7)], method='trf',
                      x_scale='jac', max_nfev=4000, ftol=1e-14, xtol=1e-14)
    return dict(g=float(np.exp(s.x[0])), Epf=float(np.exp(s.x[1])))


# ------------------------------------------------------------- stage 1 ---
def _pulse_resid(theta, pulses, t_fe):
    film = NLSFilm(theta, Nd=32)
    out = []
    for A, (tps, xs) in pulses.items():
        E = A / t_fe
        out.append(np.array([film.switched_fraction(E, tp) for tp in tps]) - xs)
    return np.concatenate(out)


def fit_kinetics(pulses, t_fe, x0=None):
    """Stage 1: kinetics only.  Parameters are fitted in log space where
    positive-definite, which is what makes the 12-decade tau0 span tractable."""
    x0 = x0 or dict(Ea0=3.0e8, sEa=0.25, tau0=3e-10, alpha=2.0, beta=1.3)

    def unpack(p):
        return dict(Psw=1.0, eps_fe=30.0, Ea0=np.exp(p[0]), sEa=np.exp(p[1]),
                    tau0=np.exp(p[2]), alpha=np.exp(p[3]), beta=np.exp(p[4]))

    def r(p):
        return _pulse_resid(unpack(p), pulses, t_fe)

    p0 = np.log([x0['Ea0'], x0['sEa'], x0['tau0'], x0['alpha'], x0['beta']])
    lo = np.log([1.0e8, 0.02, 1e-13, 0.8, 0.3])
    hi = np.log([9.0e8, 1.00, 1e-7, 6.0, 4.0])
    s = least_squares(r, p0, bounds=(lo, hi), method='trf', x_scale='jac',
                      max_nfev=3000, ftol=1e-14, xtol=1e-14)
    th = unpack(s.x)
    return {k: th[k] for k in ['Ea0', 'sEa', 'tau0', 'alpha', 'beta']}, \
        float(np.sqrt(np.mean(s.fun ** 2)))


# ------------------------------------------------------------- stage 2 ---
def fit_scale(loops, kin, t_fe, npts, amps):
    """Stage 2: (Psw, eps_FE) from the highest-amplitude loop family."""
    def r(p):
        th = dict(kin, Psw=np.exp(p[0]), eps_fe=np.exp(p[1]))
        out = []
        for (A, f), (V, D) in loops.items():
            if A not in amps:
                continue
            Vm, Dm = nls_loop(th, A, f, t_fe, npts=npts)
            out.append(Dm - D)
        return np.concatenate(out)

    s = least_squares(r, np.log([0.12, 25.0]), method='trf', x_scale='jac',
                      max_nfev=400, ftol=1e-12, xtol=1e-12)
    return dict(Psw=float(np.exp(s.x[0])), eps_fe=float(np.exp(s.x[1])))


# ------------------------------------------------------------- stage 3 ---
def joint_refine(loops, pulses, theta0, t_fe, npts, amps):
    """Stage 3: refine all seven with the two residual blocks equally weighted."""
    keys = PNAMES

    def unpack(p):
        return {k: float(np.exp(v)) for k, v in zip(keys, p)}

    def blocks(th):
        rl = []
        for (A, f), (V, D) in loops.items():
            if A not in amps:
                continue
            _, Dm = nls_loop(th, A, f, t_fe, npts=npts)
            rl.append(Dm - D)
        rl = np.concatenate(rl)
        rp = _pulse_resid(th, pulses, t_fe)
        return rl, rp

    rl0, rp0 = blocks(theta0)
    wl = 1.0 / (np.sqrt(np.mean(rl0 ** 2)) * np.sqrt(rl0.size))
    wp = 1.0 / (np.sqrt(np.mean(rp0 ** 2)) * np.sqrt(rp0.size))

    def r(p):
        rl, rp = blocks(unpack(p))
        return np.concatenate([wl * rl, wp * rp])

    p0 = np.log([theta0[k] for k in keys])
    lo = np.log([0.02, 1.0e8, 0.02, 1e-13, 0.8, 0.3, 5.0])
    hi = np.log([0.60, 9.0e8, 1.00, 1e-7, 6.0, 4.0, 80.0])
    s = least_squares(r, p0, bounds=(lo, hi), method='trf', x_scale='jac',
                      max_nfev=600, ftol=1e-13, xtol=1e-13)
    return unpack(s.x)


# --------------------------------------------------------------- score ---
def noise_floor(theta, loops_a, loops_b, Psw):
    """NRMSE between two independent realisations of the same reference.

    This is the irreducible stochastic floor of the surrogate dataset: no
    identified model, however correct, can score below it.  Reporting a
    held-out NRMSE without it is not interpretable.
    """
    num, n = 0.0, 0
    for k in loops_a:
        num += np.sum((loops_a[k][1] - loops_b[k][1]) ** 2); n += loops_a[k][1].size
    return float(np.sqrt(num / n) / (2.0 * Psw))


def loop_nrmse(theta, loops, t_fe, npts, amps):
    """NRMSE of the model against a loop family, normalised to 2 Psw."""
    num, den, n = 0.0, 0.0, 0
    for (A, f), (V, D) in loops.items():
        if A not in amps:
            continue
        _, Dm = nls_loop(theta, A, f, t_fe, npts=npts)
        num += np.sum((Dm - D) ** 2)
        n += D.size
    return float(np.sqrt(num / n) / (2.0 * theta['Psw']))


# --------------------------------------------------------- conditioning ---
def ridge_diagnostics(theta, loops, pulses, t_fe, npts, amps, rel=2e-3):
    """Correlation matrix, condition number and effective rank at the solution.

    (tau0, Ea0, alpha) enter tau(E) = tau0 exp[(Ea0/E)^alpha] in a manifestly
    correlated way over any finite field window.  A table of marginal parameter
    errors is therefore not, on its own, evidence that the parameters are
    identified: a large excursion along the flat direction of J^T J costs
    almost no residual.  This routine measures that directly.
    """
    keys = PNAMES

    def resid(th):
        rl = []
        for (A, f), (V, D) in loops.items():
            if A not in amps:
                continue
            _, Dm = nls_loop(th, A, f, t_fe, npts=npts)
            rl.append(Dm - D)
        return np.concatenate(rl + [_pulse_resid(th, pulses, t_fe)])

    r0 = resid(theta)
    J = np.empty((r0.size, len(keys)))
    for i, k in enumerate(keys):
        th = dict(theta); th[k] = theta[k] * (1.0 + rel)
        J[:, i] = (resid(th) - r0) / rel          # d r / d(ln p)
    H = J.T @ J
    s = np.linalg.svd(H, compute_uv=False)
    d = np.sqrt(np.maximum(np.diag(H), 1e-300))
    C = H / np.outer(d, d)
    try:
        cov = np.linalg.pinv(H) * (r0 @ r0) / max(r0.size - len(keys), 1)
        sd = np.sqrt(np.maximum(np.diag(cov), 0.0))
    except np.linalg.LinAlgError:
        sd = np.full(len(keys), np.nan)
    return dict(keys=keys, corr=C, cond=float(s[0] / max(s[-1], 1e-300)),
                sv=s.tolist(), sigma_ln=sd.tolist(),
                eff_rank=int(np.sum(s > s[0] * 1e-6)))


def tau_trajectory_error(theta, ref, E_grid):
    """Relative error of the *identified observable* tau(E) over the fitted window.

    If this is small while the marginal parameter errors are large, the
    parameters are on a ridge and the model is predictive even though the
    individual numbers are not.
    """
    from .nls import tau_of_E
    a = tau_of_E(E_grid, theta['Ea0'], theta['tau0'], theta['alpha'])
    b = tau_of_E(E_grid, ref['Ea0'], ref['tau0'], ref['alpha'])
    return np.abs(np.log(a / b)), a, b
