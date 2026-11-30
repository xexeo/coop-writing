#!/usr/bin/env python3
"""Compile every LaTeX teaching example extracted from the manual's paired blocks.

Fragments use the prerequisites stated in their surrounding lesson: an editing
document, named contributors, or the explicitly selected alternative mode.
The three shell-command blocks are audited, not compiled as LaTeX; generation
and documentation builds validate those commands separately.
"""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('focused', ROOT/'tests/v2/focused.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)

# Observable text contracts complement successful compilation. Other lessons
# teach colors, file selection, counters and suppression, checked by the focused
# and extended suites and the rendered manual review.
EXPECTED = {
    0: ['new text', 'task01'], 5: ['The method always improves accuracy.'],
    7: ['The data are public.', 'Add the repository address.'],
    8: ['The threshold was calibrated.', 'The procedure is now in Section 3.'],
    9: ['deposit'], 10: ['recruited.', 'clear.', 'narrow'],
    11: ['schools.', 'approximately', 'kilometres'],
    12: ['archive'], 13: ['First estimate', 'Second estimate'],
    14: ['replication01', 'Evidence needed'],
    19: ['is associated with better outcomes'],
    20: ['Example University'], 21: ['Rivera', '[1]'],
    22: ['resolved', 'open', 'rejected'], 23: ['old statement'],
    24: ['Current before decision: open.', 'Rendered here: accepted.', 'Current after decision: accepted.'],
    25: ['the calibrated estimate'], 26: ['sample-total'],
    27: ['sample, recruitment', '2028-02-29'], 29: ['Deferred'],
    30: ['suggestion', 'rejected', 'alice', 'bob', 'Local sample', 'unknown'],
    31: ['units', 'counts'], 32: ['replication-task'],
    33: ['Verify the denominator.', 'Choice of sample'],
    36: ['Verify the interval.'], 37: ['Check the tables.'],
    38: ['Working draft. Draft.'], 39: ['Rascunho. Draft. Rascunho.'],
    40: ['Preuve requise', 'Différé'], 41: ['Amostra', 'Fonte das datas.'],
    43: ['Lee: Reviewed the calculation.'], 44: ['The reasoning has been checked.'],
    45: ['Verify the sample count.', 'Add the recruitment dates.'],
    46: ['Alternative interpretation', 'The observed difference depends on the sample.'],
    47: ['Sampling', 'Recruitment covered three sites.'],
    48: ['Earlier work [withheld].', 'The authors reported the estimate.'],
    49: ['Example University Laboratory'], 50: ['decreased', 'increased'],
    51: ['Working copy. Team notes.'], 52: ['Working chapter.'],
    53: ['Meeting material.'], 54: ['First.', 'Fifth.'],
    55: ['Methods', 'Use metres throughout.'], 56: ['Footnote only.', 'Visible again.'],
    57: ['List of Comments', 'List of Subjects', 'List of Citation Needs'],
    58: ['Short: '+re.search(rb'\\def\\cw@version\{([^}]+)\}', f.CANDIDATE)[1].decode()+'.'], 59: ['Section 1 starts on', 'Clarify the sampling procedure.'],
    61: ['Did everyone complete the survey?'], 62: ['Only respondents expressed a preference.'],
    63: ['Accepted:', 'All survey respondents'],
    60: ['sample-xyz', 'units-xyz', 'Check the sample.', 'Check the units.'],
    64: ['Clarify the limitations', 'The initial estimates follow a heuristic.',
         'Its precision increases with the number of independent responses.'],
    65: ['The wolf was responsible.', 'Identify the action', 'the disguise contributed'],
    66: ['Original', 'Proposed', 'The wolf deceived Little Red Riding Hood'],
    67: ['Main idea', 'Example University'],
    68: ['Identify the disguise.', 'Separate actions from intentions.',
         'The disguise provides evidence of deception.',
         'The proposed passage continues after the nested discussion.'],
}


def prepare(block, index):
    if r'\documentclass' in block:
        return block
    # Body delimiters are comments printed in the verbatim lesson itself.
    match = re.search(r'^% Body[^\n]*\n', block, re.M)
    pre, body = (block[:match.start()], block[match.end():]) if match else ('', block)
    if index in [4, 6]:
        pre, body = block, 'Example.'
    if index == 25:
        pre, body = r'\nofiles', body
    mode = 'submit' if index in [34, 48] else 'editing'
    # An explicitly loaded package is the authoritative selection in a lesson.
    load = '' if re.search(r'^\\usepackage.*\{coop-writing\}', pre, re.M) else r'\usepackage['+mode+']{coop-writing}'
    setup = r'\documentclass{article}\usepackage[brazilian,english]{babel}\selectlanguage{english}\usepackage{hyperref}'
    setup += '\n'+load+'\n'+pre
    for prefix, color, name in [('alice', 'red', 'Alice Smith'), ('bob', 'blue', 'Bob Jones'),
                                ('ava', 'blue', 'Ava'), ('ravi', 'red', 'Ravi'), ('lee', 'red', 'Lee'),
                                ('tricia', 'blue', 'Tricia'), ('susan', 'red', 'Susan')]:
        if not re.search(r'\\cwnamedef\{'+prefix+r'\}', pre):
            setup += '\n'+r'\cwnamedef{'+prefix+'}{'+color+'}{'+name+'}'
    if index == 29:
        body = r'\alicetaskr{Interval}{interval02}\aliceswapr{old}{new}{claim02}'+body+r'\cwreport'
    if index == 44:
        body = r'\alicer{Review target}{claim02}'+body
    return setup+'\n'+r'\begin{document}'+'\n'+body+'\n'+r'\end{document}'


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=4)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    dtx = (ROOT/'coop-writing.dtx').read_text().split('% \\StopEventually', 1)[0]
    blocks = ['\n'.join(line[2:] for line in m[1].splitlines())
              for m in re.finditer(r'% \\begin\{verbatim\}\n(.*?)% \\end\{verbatim\}', dtx, re.S)]
    assert len(blocks) == 69, 'Update lesson prerequisites when the manual changes.'
    results = []
    def one(case):
        i, engine = case
        path = out/(str(i).zfill(2)+'-'+engine)
        path.mkdir()
        fixtures = {'working': 'Working copy.', 'review': 'Review copy.',
                    'published': 'Published copy.', 'notes': 'Team notes.',
                    'review-note': 'Review note.', 'public-note': 'Public note.',
                    'work-chapter': 'Working chapter.', 'review-chapter': 'Review chapter.',
                    'public-chapter': 'Public chapter.', 'meeting': 'Meeting material.',
                    'anonymous-appendix': 'Anonymous appendix.', 'acknowledgments': 'Acknowledgments.'}
        for name, text in fixtures.items():
            (path/(name+'.tex')).write_text(text+'\n')
        source = prepare(blocks[i], i)
        row = {'example': i, 'engine': engine, 'status': 'pass'}
        try:
            if i == 21:
                (path/'references.bib').write_text('@article{team2025,author={Rivera, Maria},title={An Example},journaltitle={Example Journal},date={2020}}')
                (path/'coop-writing.sty').write_bytes(f.CANDIDATE)
                (path/'case.tex').write_text(source)
                for argv in [[engine, '-interaction=nonstopmode', '-halt-on-error', 'case.tex'], ['biber', 'case']]:
                    p = subprocess.run(argv, cwd=path, capture_output=True, timeout=90)
                    (path/(Path(argv[0]).name+'.first.log')).write_bytes(p.stdout+p.stderr)
                    assert p.returncode == 0, p.stdout.decode()[-2000:]
            log, text = f.run(engine, source, path, expected_error='Pending editorial issues' if i == 34 else None)
            normal = unicodedata.normalize('NFC', ' '.join(text.split()))
            for expected in EXPECTED.get(i, []):
                assert expected in normal, (expected, normal)
            if i == 56:
                assert 'Hidden note.' not in normal
            if i in [36, 37]:
                csv = (path/'case.cw.csv').read_text()
                assert ('text,old,new' in csv) == (i == 36)
            if i != 34:
                assert 'There were undefined references' not in log
        except Exception as exc:
            row.update(status='fail', detail=str(exc)[-3500:])
        print(i, engine, row['status'], flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, [(i, e) for i in range(len(blocks)) if i not in [1, 2, 3]
                                     for e in ['pdflatex', 'lualatex', 'xelatex']]))
    summary = {'source_sha256': hashlib.sha256(dtx.encode()).hexdigest(),
               'package_sha256': hashlib.sha256(f.CANDIDATE).hexdigest(),
               'counts': {s: sum(r['status'] == s for r in results) for s in ['pass', 'fail']},
               'paired_blocks': len(blocks), 'shell_blocks': [1, 2, 3], 'results': results}
    (out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print(summary['counts'])
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
