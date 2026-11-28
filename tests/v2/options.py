#!/usr/bin/env python3
"""Exhaust actual option processing, without claiming PDF coverage for each set."""
from pathlib import Path
import argparse
import hashlib
import itertools
import json
import subprocess

ROOT = Path(__file__).resolve().parents[2]
MODES = ['editing', 'submit', 'publish', 'acceptingpublish']
FLAGS = ['comments', 'suggestions', 'subjects', 'drafts', 'todos',
         'changecolor', 'anonymize', 'noanonymize', 'nopdfbookmarks',
         'cwavoidhyperref', 'toclofttitles']
LOAD = ['cwloadhyperref', 'cwloadcsquotes', 'cwloadmarkup']


def expected(options):
    """Public precedence contract, independent of the extracted TeX code."""
    o = set(options)
    publish = bool(o & {'publish', 'acceptingpublish'})
    clean = publish or 'submit' in o
    editing = 'editing' in o and not clean
    visible = {f: editing or (not clean and f in o) for f in FLAGS[:6]}
    visible['comments'] |= visible['todos']
    anonymous = ('submit' in o and not publish)
    if 'noanonymize' in o:
        anonymous = False
    if 'anonymize' in o:
        anonymous = True
    result = dict(zip(['@showcomentario', '@showsugestao', '@showsubjects',
                           '@showdraft', '@showtodo', '@changecolor'], visible.values()))
    result.update({'@beanonymous': anonymous, 'showednotes': True, 'margins': True,
                   'ednotebookmarks': 'nopdfbookmarks' not in o,
                   'cw@avoidhyperref': 'cwavoidhyperref' in o,
                   '@cwtoclofttitles': 'toclofttitles' in o,
                   '@modoedicao': 'editing' in o, '@modosubmeter': 'submit' in o,
                   '@modopublicar': publish,
                   '@modopublicaraceitando': 'acceptingpublish' in o})
    result.update({f'cw@load{name}': f'cwload{name}' in o
                   for name in ['hyperref', 'csquotes', 'markup']})
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    package = (ROOT / 'coop-writing.sty').read_bytes()
    source = package.decode('utf8')
    start = source.index('\\newif\\ifshowednotes')
    end = source.index('\\RequirePackage{xcolor}', start)
    policy = source[start:end]
    (out / 'policy.tex').write_text(policy)
    canonical = [tuple(o for o, bit in zip(MODES + FLAGS, bits) if bit)
                 for bits in itertools.product([False, True], repeat=15)]
    supplements = [tuple([m] if m else []) + tuple(o for o, b in zip(LOAD, bits) if b)
                   for m in ['', *MODES] for bits in itertools.product([False, True], repeat=3)]
    cases = canonical + supplements
    flags = list(expected([]))
    # Store the unmodified policy tokens once. Doubling parameter characters
    # only quotes them for the enclosing TeX definition; execution is unchanged.
    tex = ['\\documentclass{article}\\makeatletter',
           '\\long\\def\\CWPolicy{\n' + policy.replace('#', '##') + '\n}',
           r'\def\CWCase#1#2#3{\begingroup\def\@currname{coop-writing}\def\@currext{sty}',
           # The real package loader resets this global list for each package.
           # Without the reset, DeclareOption's xdef accumulates prior cases.
           r'\global\let\@declaredoptions\@empty',
           r'\global\expandafter\let\csname coop-writing.sty-h@@k\endcsname\@empty',
           r'\def\@classoptionslist{}\expandafter\def\csname opt@coop-writing.sty\endcsname{#1}',
           r'\CWPolicy\csname coop-writing.sty-h@@k\endcsname\edef\CWActual{' + ''.join('\\if' + f + '1\\else0\\fi' for f in flags) + '}',
           r'\def\CWExpected{#2}\ifx\CWActual\CWExpected\else',
           r'\errmessage{Option contract failed: case #3, options #1, expected #2, actual \CWActual}',
           r'\fi\endgroup}']
    for i, options in enumerate(cases):
        bits = ''.join(str(int(v)) for v in expected(options).values())
        for order in [options, tuple(reversed(options))]:
            tex.append('\\CWCase{' + ','.join(order) + '}{' + bits + '}{' + str(i) + '}')
        if i % 4096 == 0:
            tex.append('\\typeout{CWOPTIONSPROGRESS:' + str(i) + '}')
    tex += ['\\typeout{CWOPTIONSPASSED:' + str(len(cases)*2) + '}',
            '\\begin{document}Option policy verified.\\end{document}']
    (out / 'case.tex').write_text('\n'.join(tex) + '\n')
    p = subprocess.run(['pdflatex', '-halt-on-error', '-interaction=nonstopmode', 'case.tex'],
                       cwd=out, capture_output=True, timeout=300)
    (out / 'console.log').write_bytes(p.stdout + p.stderr)
    passed = p.returncode == 0 and ('CWOPTIONSPASSED:' + str(len(cases)*2)).encode() in p.stdout
    result = {'status': 'pass' if passed else 'fail',
              'package_sha256': hashlib.sha256(package).hexdigest(),
              'policy_sha256': hashlib.sha256(policy.encode()).hexdigest(),
              'canonical_option_sets': len(canonical), 'load_option_cases': len(supplements),
              'orders_per_set': 2, 'executed_policy_cases': len(cases)*2,
              'scope': 'Actual extracted option processing and Boolean policy only; not per-set PDF rendering.',
              'returncode': p.returncode}
    (out / 'summary.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    if not passed:
        print(p.stdout.decode('utf8', 'replace')[-3000:])
    raise SystemExit(not passed)


if __name__ == '__main__':
    main()
