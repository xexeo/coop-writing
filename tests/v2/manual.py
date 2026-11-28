#!/usr/bin/env python3
"""Compile examples directly from the canonical manual and check its state rules."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import itertools
import json
import re

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('focused', ROOT/'tests/v2/focused.py')
focused = importlib.util.module_from_spec(spec)
spec.loader.exec_module(focused)


def examples(dtx):
    for match in re.finditer(r'CWDocExample:(\w+)\n% \\begin\{verbatim\}\n(.*?)% \\end\{verbatim\}', dtx, re.S):
        yield match[1], '\n'.join(line[2:] if line.startswith('% ') else ''
                                  for line in match[2].splitlines())+'\n'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    dtx = (ROOT/'coop-writing.dtx').read_text()
    sources = dict(examples(dtx))
    assert set(sources) == {'discussion', 'submission', 'portuguese',
                            'supervision', 'reviewers', 'interdisciplinary', 'peers'}, sources.keys()
    assertions = {
        'discussion': r'\CWassert{\cwentitystate{claim02}}{accepted}\CWassert{\cwentitystate{interval02}}{resolved}\CWassert{\cwentityactor{claim02}}{bob}',
        'submission': r'\CWassert{\cwentitystate{source03}}{resolved}\CWassert{\cwentitystate{wording03}}{accepted}',
        'portuguese': r'\CWassert{\cwentitystate{amostra04}}{deferred}\CWassert{\cwentitypriority{amostra04}}{high}',
        'supervision': r'\CWassert{\cwentitystate{scope05}}{resolved}\CWassert{\cwentitystate{wording05}}{accepted}\CWassert{\cwentityactor{wording05}}{diego}',
        'reviewers': r'\CWassert{\cwentitystate{external06}}{resolved}\CWassert{\cwentityowner{external06}}{elena}\CWassert{\cwentitycategory{external06}}{peerreview}',
        'interdisciplinary': r'\CWassert{\cwentitystate{analysis07}}{resolved}\CWassert{\cwentityassignee{analysis07}}{grace}\CWassert{\cwentitystate{domain07}}{resolved}\CWassert{\cwentitystate{claim07}}{accepted}\CWassert{\cwentityactor{claim07}}{ines}',
        'peers': r'\CWassert{\cwentitystate{peer08}}{accepted}\CWassert{\cwentityactor{peer08}}{bob}',
    }
    blocks = re.findall(r'% \\begin\{verbatim\}\n(.*?)% \\end\{verbatim\}', dtx, re.S)
    operation = next(b for b in blocks if r'\cwdefineoperation{reviewreply}' in b)
    operation = '\n'.join(line[2:] if line.startswith('% ') else '' for line in operation.splitlines())
    preamble, body = operation.split('% Body;', 1)
    body = '\n'.join(body.splitlines()[1:])
    sources['operation'] = r'\documentclass{article}\usepackage[editing]{coop-writing}'+r'\cwnamedef{alice}{red}{Alice}'+'\n'+preamble+\
        '\n'+r'\begin{document}\alicer{Review target}{claim02}'+'\n'+body+'\n'+r'\end{document}'
    assertions['operation'] = r'\CWassert{\cwentitystate{claim02}}{open}'
    transition = [focused.pre('publish'), r'\begin{document}',
                  r'\cwtask{Work}{t}\cwauthorr{Discuss}{c}\cwauthorswapr{Old}{New}{s}']
    for target, decisions in [('c', {'open':'reopen', 'resolved':'resolve', 'deferred':'defer'}),
                              ('t', {'open':'reopen', 'resolved':'resolve', 'deferred':'defer'}),
                              ('s', {'open':'reopen', 'accepted':'accept', 'rejected':'reject', 'deferred':'defer'})]:
        for before, after in itertools.product(decisions, repeat=2):
            transition += [r'\cw'+decisions[before]+'{'+target+'}',
                           r'\cwreply{'+target+'}{Discussion does not change the state.}',
                           r'\CWassert{\cwentitystate{'+target+'}}{'+before+'}',
                           r'\cw'+decisions[after]+'{'+target+'}',
                           r'\CWassert{\cwentitystate{'+target+'}}{'+after+'}']
    transition += [r'\end{document}']
    sources['transitions'] = '\n'.join(transition)
    results = []
    for name, source in sources.items():
        if name in assertions:
            source = source.replace(r'\begin{document}', focused.ASSERT+'\n'+r'\begin{document}', 1)
            source = source.replace(r'\end{document}', assertions[name]+'\n'+r'\end{document}', 1)
        for engine in ['pdflatex', 'lualatex', 'xelatex']:
            row = {'example': name, 'engine': engine, 'status': 'pass'}
            try:
                focused.run(engine, source, out/(engine+'-'+name))
            except Exception as exc:
                row.update(status='fail', detail=str(exc)[-3000:])
            results.append(row)
            print(name, engine, row['status'], flush=True)
    summary = {'source_sha256': hashlib.sha256(dtx.encode()).hexdigest(),
               'package_sha256': hashlib.sha256(focused.CANDIDATE).hexdigest(),
               'counts': {s: sum(r['status'] == s for r in results) for s in ['pass', 'fail']},
               'transition_pairs_per_engine': 34, 'results': results}
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary['counts']))
    for row in results:
        if row['status'] == 'fail': print(row)
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
