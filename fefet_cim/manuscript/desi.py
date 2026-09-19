#!/usr/bin/env python3
"""desi.py -- expand siunitx markup into plain LaTeX.

siunitx produces an unbreakable box per quantity.  In this manuscript's
two-column measure, a quantity abutting an em-dash leaves TeX's line breaker
with no feasible break and the run does not terminate.  Rather than sprinkle
break hints around ~300 call sites, the markup is expanded once, here, into
ordinary LaTeX.  Every substitution uses \ensuremath so that a quantity
expands correctly whether or not the call site was already inside math mode.
The expansion is mechanical and is checked by
check_manuscript.py, which re-extracts every number from the output.
"""
import re, sys

PREFIX = {'yocto':'y','zepto':'z','atto':'a','femto':'f','pico':'p','nano':'n',
          'micro':r'\mu ','milli':'m','centi':'c','deci':'d','deca':'da',
          'hecto':'h','kilo':'k','mega':'M','giga':'G','tera':'T','peta':'P'}
UNIT = {'meter':'m','metre':'m','second':'s','volt':'V','ampere':'A',
        'coulomb':'C','farad':'F','ohm':r'\Omega ','siemens':'S','kelvin':'K',
        'joule':'J','watt':'W','electronvolt':'eV','hertz':'Hz','henry':'H',
        'percent':r'\%','year':'yr','decade':'dec','LSB':'LSB','TOPS':'TOPS',
        'gram':'g'}
POWER = {'squared':'^{2}','cubed':'^{3}'}


def unit(u):
    """Render a siunitx unit string as a math-mode fragment for \\un{}."""
    toks = re.findall(r'\\([A-Za-z]+)', u)
    out, i = [], 0
    while i < len(toks):
        t = toks[i]
        if t == 'per':
            out.append('/'); i += 1; continue
        if t in POWER:
            out.append(POWER[t]); i += 1; continue
        if t in PREFIX:
            pre = PREFIX[t]; i += 1
            out.append(pre + (UNIT[toks[i]] if i < len(toks) and toks[i] in UNIT else ''))
            if i < len(toks) and toks[i] in UNIT:
                i += 1
            continue
        if t in UNIT:
            out.append(UNIT[t]); i += 1; continue
        raise SystemExit('unknown unit macro: \\%s in %r' % (t, u))
    return ''.join(out)


def number(n):
    """Render a siunitx number; e-notation and leading signs become math."""
    n = n.strip()
    m = re.fullmatch(r'(-?[\d.]+)[eE]([+-]?\d+)', n)
    if m:
        return r'\ensuremath{%s\times10^{%s}}' % (m.group(1), str(int(m.group(2))))
    m = re.fullmatch(r'\\(pm|mp)(.*)', n)
    if m:
        return r'\ensuremath{\%s}%s' % (m.group(1), m.group(2))
    if n.startswith('-'):
        return r'\ensuremath{-}' + n[1:]
    return n


def qty(n, u):
    un = unit(u)
    return number(n) + (r'\un{%s}' % un if un else '')


def expand(s):
    # \SIlist{a;b;c}{unit}
    def f_list(m):
        parts = [p.strip() for p in m.group(1).split(';')]
        un = unit(m.group(2))
        head = ', '.join(number(p) for p in parts[:-1])
        return r'%s and %s\un{%s}' % (head, number(parts[-1]), un)
    s = re.sub(r'\\SIlist\{([^}]*)\}\{([^}]*)\}', f_list, s)
    # \SIrange{a}{b}{unit}
    s = re.sub(r'\\SIrange\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}',
               lambda m: r'%s--%s\un{%s}' % (number(m.group(1)),
                                                   number(m.group(2)),
                                                   unit(m.group(3))), s)
    # \numrange{a}{b}
    s = re.sub(r'\\numrange\{([^}]*)\}\{([^}]*)\}',
               lambda m: '%s--%s' % (number(m.group(1)), number(m.group(2))), s)
    # \SI{n}{unit}
    s = re.sub(r'\\SI\{([^}]*)\}\{([^}]*)\}',
               lambda m: qty(m.group(1), m.group(2)), s)
    # \si{unit} -- a bare unit, so no leading thin space
    s = re.sub(r'\\si\{([^}]*)\}',
               lambda m: r'\ensuremath{\mathrm{%s}}' % unit(m.group(1)), s)
    # \num{n}
    s = re.sub(r'\\num\{([^}]*)\}', lambda m: number(m.group(1)), s)
    # Drop the package and its configuration.  Line-based, because the
    # arguments contain braces and a brace-counting regex is not worth writing.
    # \un{} carries the unit: upright, thin-spaced, and valid in text or math.
    s = s.replace('\\begin{document}',
                  '\\newcommand{\\un}[1]{\\ensuremath{\\,\\mathrm{#1}}}\n\n'
                  '\\begin{document}', 1)
    keep, skipping = [], False
    for line in s.split('\n'):
        st = line.lstrip()
        if st.startswith(('\\usepackage{siunitx}', '\\sisetup{',
                          '\\DeclareSIUnit{')):
            continue
        if st.startswith('% Units that siunitx does not define'):
            skipping = True
            continue
        if skipping:
            if st.startswith('%'):
                continue
            skipping = False
        keep.append(line)
    return '\n'.join(keep)


if __name__ == '__main__':
    src = open(sys.argv[1]).read()
    out = expand(src)
    left = re.findall(r'\\(SI|SIrange|SIlist|si|num|numrange)\b', out)
    if left:
        raise SystemExit('unexpanded siunitx macros remain: %s' % set(left))
    open(sys.argv[2], 'w').write(out)
    print('expanded %s -> %s' % (sys.argv[1], sys.argv[2]))
