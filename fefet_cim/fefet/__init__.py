"""Physics-calibrated FeFET compute-in-memory modelling flow.

Reproduction of "From Polarization Kinetics to TOPS/W: A Physics-Calibrated,
Device-to-Algorithm Co-Design Study of FeFET Compute-in-Memory".

Layer map (paper section -> module):
    II-A  multi-domain NLS ferroelectric      -> fefet.nls
    II-B  MFIS electrostatics                 -> fefet.mos, fefet.device
    II-C  FE/IL interface-trap ensemble       -> fefet.traps
    II-E  EKV channel                         -> fefet.mos
    III-A stochastic KMC surrogate + bench    -> fefet.kmc
    III-B staged parameter extraction         -> fefet.extract
    V-A   frozen-polarization reduction       -> fefet.mor
    V-B   ngspice macro                       -> fefet.spice
    VI-B  behavioural macro model             -> fefet.macro
    VI-C  ternary MLP inference               -> fefet.nn
    VI-D  energy model / TOPS/W               -> fefet.energy
"""
__version__ = "1.0.0"
