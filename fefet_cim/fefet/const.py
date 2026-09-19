"""Physical constants and nominal 28 nm-class stack parameters (Sec. II-E)."""
import numpy as np

Q        = 1.602176634e-19      # C
KB_J     = 1.380649e-23         # J/K
KB_EV    = 8.617333262e-5       # eV/K
EPS0     = 8.8541878128e-12     # F/m
EPS_SI   = 11.7 * EPS0
EPS_SIO2 = 3.9 * EPS0
NI_300   = 1.0e16               # /m^3 intrinsic carrier density in Si at 300 K

# ---- Nominal gate stack (Sec. II-E) -------------------------------------
NOMINAL = dict(
    t_fe   = 10.0e-9,           # HZO thickness                        [m]
    t_il   = 0.8e-9,            # SiO2 interfacial layer               [m]
    eps_fe = 30.0,              # relative permittivity of HZO         [-]
    eps_il = 3.9,               # relative permittivity of SiO2        [-]
    Na     = 5.0e23,            # channel doping 5e17 /cm^3            [/m^3]
    T      = 300.0,             # temperature                          [K]
    phi_ms = -0.05,             # metal-semiconductor work-fn diff     [V]
                                #  (band-edge TiN HKMG gate; centres the VT
                                #   window -- see REVIEW.md finding R-2)
    Qf     = 1.0e-4,            # fixed oxide charge (1e-5 C/m^2 ~ 6e10/cm^2)
)

# ---- Reference ferroelectric parameter set (Table I "Reference") --------
# These are the values fed to the stochastic KMC hysteron surrogate. They are
# NOT visible to the extraction; they exist only to score it.
THETA_REF = dict(
    Psw    = 0.1550,            # switchable polarization              [C/m^2]
    Ea0    = 3.40e8,            # median activation field              [V/m]
    sEa    = 0.200,             # ln-normal sigma of Ea                [-]
    tau0   = 1.00e-10,          # attempt time                         [s]
    alpha  = 2.500,             # Merz exponent                        [-]
    eps_fe = 30.00,             # relative permittivity                [-]
    beta   = 1.000,             # Avrami exponent (mean-field limit of
                                #   independent Poisson hysterons)
)
LEAK_REF = dict(g=2.000e-3, Epf=3.000e7)   # J = g sinh(E/Epf)

Ea_TH = 0.60                    # thermal activation energy of tau0    [eV]

def ut(T=300.0):
    """Thermal voltage kT/q."""
    return KB_J * T / Q
