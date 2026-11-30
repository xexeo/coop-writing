#!/usr/bin/env python3
"""Check nested block output, entity ownership and clean-mode suppression."""
from pathlib import Path
from dataclasses import dataclass, field
import argparse
import concurrent.futures
import csv
import hashlib
import importlib.util
import json
import re

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('focused', ROOT/'tests/v2/focused.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
MODES = ('editing', 'submit', 'publish', 'acceptingpublish')
KINDS = ('inline', 'comment', 'insert', 'remove', 'replace', 'main', 'anon')
SUFFIX = {'comment': 'rblock', 'insert': 'sugrblock',
          'remove': 'remrblock', 'replace': 'swaprblock'}


@dataclass
class Passage:
    kind: str
    owner: str = 'alice'
    state: str = 'open'
    children: list = field(default_factory=list)
    ident: str = ''


def fixtures():
    cases = []
    for outer in KINDS[1:]:
        for inner in KINDS:
            # A replacement has independently identified children on both sides.
            children = [Passage(inner, 'bob')]
            if outer == 'replace':
                children.append(Passage(inner, 'bob'))
            cases.append(Passage(outer, children=children))
    for outer in ('insert', 'remove', 'replace'):
        for state in ('accepted', 'rejected', 'deferred'):
            cases.append(Passage(outer, state=state,
                                 children=[Passage('comment', 'bob'),
                                           Passage('comment', 'bob')]))
    # Same-name environments and replacement collection at three levels.
    for kind in ('comment', 'insert', 'remove', 'replace', 'main', 'anon'):
        cases.append(Passage(kind, children=[Passage(kind, children=[
            Passage(kind, children=[Passage('inline', 'bob')])])]))
    nodes = []
    def identify(node):
        node.ident = 'n'+str(len(nodes)).zfill(3)
        nodes.append(node)
        for child in node.children:
            identify(child)
    for case in cases:
        identify(case)
    return cases, nodes


def token(node, side):
    return node.ident.upper()+side


def source(node):
    def body(side, children):
        return (r'\mbox{'+token(node, side)+'}\n\n'+
                '\n'.join(source(c) for c in children))
    if node.kind == 'inline':
        return '\\'+node.owner+'r{'+r'\mbox{'+token(node, 'NOTE')+'}'+'}{'+node.ident+'}\n'
    if node.kind in ('main', 'anon'):
        env = 'cw'+node.kind+'block'
        return '\\begin{'+env+'}\n'+body('BODY', node.children)+'\n\\end{'+env+'}\n'
    env = node.owner+SUFFIX[node.kind]
    decision = {'accepted': 'accept', 'rejected': 'reject', 'deferred': 'defer'}
    prefix = ('\\'+node.owner+decision[node.state]+'{'+node.ident+'}\n'
              if node.state != 'open' else '')
    if node.kind == 'replace':
        # With one child, put the recursive chain on the proposed side.
        old = node.children[:1] if len(node.children) > 1 else []
        new = node.children[1:] if len(node.children) > 1 else node.children
        content = ('\\begin{cwold}\n'+body('OLD', old)+'\n\\end{cwold}\n'+
                   '\\begin{cwnew}\n'+body('NEW', new)+'\n\\end{cwnew}')
    else:
        content = body('BODY', node.children)
    return prefix+'\\begin{'+env+'}{'+node.ident+'}\n'+content+'\n\\end{'+env+'}\n'


def expected(node, mode, visible, entities):
    if node.kind not in ('main', 'anon'):
        entities[node.ident] = node
    if node.kind in ('inline', 'comment'):
        if mode != 'editing':
            return
        visible.add(token(node, 'NOTE' if node.kind == 'inline' else 'BODY'))
    elif node.kind == 'anon':
        if mode == 'submit':
            return
        visible.add(token(node, 'BODY'))
    elif node.kind == 'main':
        visible.add(token(node, 'BODY'))
    else:
        # Documented selection policy, independent of implementation helpers.
        sides = ({'accepted': {'new'}, 'rejected': {'old'}, 'deferred': {'old', 'new'} if mode == 'editing' else {'old'},
                  'open': {'old', 'new'} if mode == 'editing' else
                          {'new'} if mode == 'acceptingpublish' else {'old'}}[node.state])
        if node.kind == 'replace':
            old = node.children[:1] if len(node.children) > 1 else []
            new = node.children[1:] if len(node.children) > 1 else node.children
            for side, children in [('old', old), ('new', new)]:
                if side in sides:
                    visible.add(token(node, side.upper()))
                    for child in children:
                        expected(child, mode, visible, entities)
            return
        if ('new' if node.kind == 'insert' else 'old') not in sides:
            return
        visible.add(token(node, 'BODY'))
    for child in node.children:
        expected(child, mode, visible, entities)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=4)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    cases, nodes = fixtures()
    def one(case):
        mode, engine = case
        path = out/(mode+'-'+engine)
        visible, entities = set(), {}
        for node in cases:
            expected(node, mode, visible, entities)
        body = '\n\\bigskip\n'.join(source(n) for n in cases)
        assertions = []
        for ident, node in entities.items():
            kind = 'comment' if node.kind in ('inline', 'comment') else 'suggestion'
            for query, value in [('owner', node.owner), ('state', node.state), ('kind', kind)]:
                assertions.append(r'\CWassert{\cwentity'+query+'{'+ident+'}}{'+value+'}')
        tex = (f.pre(mode, before=r'\usepackage{hyperref}')+
               r'\cwnamedef{alice}{red}{Alice}\cwnamedef{bob}{blue}{Bob}\marginsfalse'+
               '\n'+r'\begin{document}'+'\n'+body+'\n'+'\n'.join(assertions)+
               '\n'+r'\listofcomments\listofsubjects\cwenableexport\cwexport\end{document}')
        row = {'mode': mode, 'engine': engine, 'status': 'pass',
               'expected_entities': len(entities), 'expected_passages': len(visible)}
        try:
            log, text = f.run(engine, tex, path)
            actual = set(re.findall(r'N\d{3}(?:BODY|OLD|NEW|NOTE)', text))
            assert actual == visible, {'missing': sorted(visible-actual),
                                       'unexpected': sorted(actual-visible)}
            aux = (path/'case.aux').read_text()
            for ident in entities:
                assert aux.count(r'\newlabel{cw:'+ident+'}') <= 1, ident
            assert not re.search(r'N\d{3}(?:BODY|OLD|NEW)', aux), 'Block body leaked into a list'
            if mode == 'editing':
                with (path/'case.cw.csv').open(newline='') as handle:
                    records = list(csv.DictReader(handle))
                assert {r['id'] for r in records} == set(entities)
                assert all(r['owner'] == entities[r['id']].owner for r in records)
            else:
                assert not (path/'case.cw.csv').exists()
            assert 'There were undefined references' not in log
            assert 'Token not allowed in a PDF string' not in log
            assert 'multiply defined' not in log
        except Exception as exc:
            row.update(status='fail', detail=str(exc)[-5000:])
        print(mode, engine, row['status'], flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, [(m, e) for m in MODES
                                     for e in ('pdflatex', 'lualatex', 'xelatex')]))
    summary = {'package_sha256': hashlib.sha256(f.CANDIDATE).hexdigest(),
               'scenarios_per_document': len(cases), 'nodes_per_document': len(nodes),
               'counts': {s: sum(r['status'] == s for r in results) for s in ('pass', 'fail')},
               'results': results}
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary['counts']))
    for row in results:
        if row['status'] == 'fail':
            print(row)
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
