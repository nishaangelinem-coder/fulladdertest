#!/usr/bin/env python3
"""run_all.py  --  regenerate every figure and table in one pass.

Order matters: calibration produces the parameter set the device layer uses,
the device layer produces the frozen-polarization state the SPICE cell is
reduced from, and the macro layer produces the compression data the
behavioural model is calibrated against.
"""
import subprocess, sys, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = [
    ('fe_calibrate.py',   'Sec. III  staged extraction from surrogate KMC data'),
    ('exp1_device.py',    'Sec. IV   device characterisation'),
    ('exp1b_cimcell.py',  'Sec. V-A  frozen-polarization reduction to SPICE'),
    ('exp2b_readpoint.py','Sec. V-C  read-point design space'),
    ('exp2_array.py',     'Sec. V-D  ngspice differential macro'),
    ('exp3_inference.py', 'Sec. VI   inference, energy, TOPS/W'),
    ('exp4_validate.py',  '          cross-layer validation and sensitivities'),
]


def main():
    t0 = time.time()
    for script, what in STEPS:
        print('\n' + '=' * 72)
        print('>> %-22s %s' % (script, what))
        print('=' * 72)
        r = subprocess.run([sys.executable, os.path.join(HERE, script)],
                           cwd=HERE)
        if r.returncode != 0:
            print('!! %s failed with exit code %d' % (script, r.returncode))
            return r.returncode
    print('\nall steps complete in %.1f s' % (time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
