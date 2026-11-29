#!/usr/bin/env python3
"""Check aux-backed lists, legacy rendering, partial builds and latexmk.

The comparison baseline is the last alpha.2 commit, read locally from Git.
No upstream checkout or document-owned TOC machinery is modified.
"""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import json
import re
import shutil
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[2]
ENGINES = ['pdflatex', 'lualatex', 'xelatex']
BASELINE = '0acb7d70a43d1c8f8ac7b9cb162d6664e61ca5c9'
CANDIDATE = (ROOT/'coop-writing.sty').read_bytes()
TRACE = r'''
\makeatletter
\let\CWOriginalContentsline\contentsline
\renewcommand\contentsline[4]{%
 \typeout{CW-LIST:#1|#3|#4}%
 \CWOriginalContentsline{#1}{#2}{#3}{#4}}
\let\CWOriginalAddtocontents\addtocontents
\newcommand\CWCheckWriter{%
 \ifx\CWOriginalAddtocontents\addtocontents\else
 \errmessage{Document writer changed}\fi}
\makeatother
'''
LISTS = r'\listofsubjects\listofcomments\listofcitationneeds'


def invoke(argv, path, log):
    p = subprocess.run(argv, cwd=path, capture_output=True, timeout=90)
    output = (p.stdout+p.stderr).decode('utf8', 'replace')
    (path/log).write_text(output)
    assert p.returncode == 0, output[-3500:]
    return output


def compile(source, path, style=CANDIDATE, passes=3):
    path.mkdir(parents=True, exist_ok=True)
    (path/'case.tex').write_text(source)
    if style is not None:
        (path/'coop-writing.sty').write_bytes(style)
    for n in range(passes):
        log = invoke([ENGINE[path],
                      '-interaction=nonstopmode', '-halt-on-error', '-file-line-error', 'case.tex'],
                     path, 'pass'+str(n+1)+'.console.log')
    text = subprocess.check_output(['pdftotext', '-layout', 'case.pdf', '-'], cwd=path).decode()
    with fitz.open(path/'case.pdf') as doc:
        # Compare destinations, not producer-dependent PDF object numbers.
        links = [[(tuple(round(v, 2) for v in a['from']), a.get('page'))
                  for a in p.get_links() if a['kind'] == fitz.LINK_GOTO] for p in doc]
    return {'text': text, 'pages': len(links), 'links': links,
            'trace': re.findall(r'CW-LIST:[^\r\n]+', log), 'log': log}


# Each worker owns its path; the engine mapping is fixed before compilation.
ENGINE = {}


def check_no_streams(path):
    assert not [p.name for p in path.iterdir() if p.suffix in ['.aaa', '.ccc', '.ccr']]
    aux = (path/'case.aux').read_text()
    assert r'\cwauxlistentry{aaa}' in aux and r'\cwauxlistentry{ccc}' in aux and r'\cwauxlistentry{ccr}' in aux
    assert not re.search(r'\\@writefile\{(?:aaa|ccc|ccr)\}', aux)


def document(cls, order, position, mode='editing'):
    hyper = '' if order == 'none' else r'\usepackage{hyperref}'
    before, after = (hyper, '') if order == 'before' else ('', hyper)
    return r'\documentclass{'+cls+'}\n'+before+'\n'+r'\usepackage['+mode+r']{coop-writing}'+'\n'+after+r'''
\cwnamedef{alice}{red}{Alice}
''' + TRACE + r'\begin{document}' + (LISTS if position == 'front' else '') + r'''
\tableofcontents\listoffigures\listoftables
\ifdefined\chapter\chapter{First chapter}\fi
\section{Methods}\label{sec:methods}
\cwsubject{SUBJECTONE}\cwmain{MAINIDEAONE}
\alice{COMMENTONE}\alice[Selected]{COMMENTTWO}
The estimate.\pleasecite[CITATIONONE]
\cwtodo[inline]{TODOONE}\CWCheckWriter
\begin{figure}[p]\centering\rule{1cm}{1cm}
\cwsubject{FLOATSUBJECT}\label{float:subject}
\caption{PUBLICFIGURE}\end{figure}
\clearpage
\begin{table}[hbt!]\caption{PUBLICTABLE}\begin{tabular}{c}Value\end{tabular}\end{table}
\ifdefined\chapter\chapter{Second chapter}\fi
\section{Results}\cwsubject{SUBJECTTWO}\alice{COMMENTTHREE}
The result.\pleasecite[CITATIONTWO]\CWCheckWriter
''' + (LISTS if position == 'back' else '') + r'\end{document}'


def compare(path, engine, cls, order, position, baseline):
    source = document(cls, order, position)
    results = {}
    for label, style in [('baseline', baseline), ('candidate', CANDIDATE)]:
        p = path/label
        ENGINE[p] = engine
        results[label] = compile(source, p, style, passes=4)
    a, b = results['baseline'], results['candidate']
    for field in ['text', 'pages', 'trace', 'links']:
        assert a[field] == b[field], (field, a[field], b[field])
    for ext in ['toc', 'lof', 'lot']:
        assert (path/'baseline'/('case.'+ext)).read_bytes() == (path/'candidate'/('case.'+ext)).read_bytes(), ext
    check_no_streams(path/'candidate')
    # A figure delayed to a float page must retain its actual shipout page.
    aux = (path/'candidate/case.aux').read_text()
    label_page = re.search(r'\\newlabel\{float:subject\}\{\{[^}]*\}\{([^}]*)\}', aux)[1]
    stored_page = re.search(r'FLOATSUBJECT.*?\}\{([^}]*)\}', aux)[1]
    assert stored_page == label_page, (stored_page, label_page)


def lifecycle(path, engine):
    ENGINE[path] = engine
    source = document('article', 'after', 'front')
    result = compile(source, path)
    check_no_streams(path)
    aux = (path/'case.aux').read_bytes()
    # Same immutable snapshot is used by every list invocation in a pass.
    repeated = source.replace(LISTS, LISTS+LISTS)
    result = compile(repeated, path)
    assert result['text'].count('COMMENTONE') == 3, result['text']
    assert (path/'case.aux').read_text().count('Alice: COMMENTONE') == 1
    # Stale files must be neither read nor overwritten.
    for ext in ['aaa', 'ccc', 'ccr']:
        (path/('case.'+ext)).write_text(r'\errmessage{STALE DEDICATED FILE READ}')
    result = compile(source, path)
    for ext in ['aaa', 'ccc', 'ccr']:
        assert (path/('case.'+ext)).read_text() == r'\errmessage{STALE DEDICATED FILE READ}'
    # Source deletions disappear after normal auxiliary convergence.
    removed = source.replace(r'\alice{COMMENTONE}', '')
    result = compile(removed, path)
    assert 'COMMENTONE' not in result['text']
    # nofiles continues to read the prior snapshot but does not overwrite it.
    aux = (path/'case.aux').read_bytes()
    frozen = removed.replace(r'\begin{document}', r'\nofiles\begin{document}')
    compile(frozen, path)
    assert (path/'case.aux').read_bytes() == aux
    # No annotation text survives in newly written clean-mode auxiliary files.
    for mode in ['submit', 'publish', 'acceptingpublish']:
        result = compile(source.replace('[editing]', '['+mode+']'), path)
        for word in ['COMMENTONE', 'COMMENTTWO', 'COMMENTTHREE', 'SUBJECTONE', 'TODOONE', 'CITATIONONE']:
            assert word not in result['text'] and word not in (path/'case.aux').read_text(), (mode, word)
    # Remove the package and its source commands while retaining its old aux.
    compile(source, path)
    (path/'coop-writing.sty').unlink()
    result = compile(r'\documentclass{article}\begin{document}Package removed.\end{document}', path, style=None)
    assert 'Package removed.' in result['text']


def partial(path, engine, cls):
    ENGINE[path] = engine
    source = r'\documentclass{'+cls+r'}\usepackage[editing]{coop-writing}\cwnamedef{alice}{red}{Alice}'
    source += r'\begin{document}'+LISTS+r'\include{one}\include{two}\end{document}'
    path.mkdir(parents=True)
    (path/'one.tex').write_text(r'\chapter{One}\cwsubject{SUBJECTONE}\alice{ORIGINALONE}\pleasecite[CITATIONONE]')
    (path/'two.tex').write_text(r'\chapter{Two}\cwsubject{SUBJECTTWO}\alice{RETAINEDTWO}\pleasecite[CITATIONTWO]')
    compile(source, path)
    omitted = (path/'two.aux').read_bytes()
    (path/'one.tex').write_text(r'\chapter{One}\cwsubject{SUBJECTONE}\alice{UPDATEDONE}\pleasecite[CITATIONONE]')
    selected = source.replace(r'\begin{document}', r'\includeonly{one}\begin{document}')
    result = compile(selected, path)
    assert 'UPDATEDONE' in result['text'] and 'RETAINEDTWO' in result['text'] and 'ORIGINALONE' not in result['text'], result['text']
    assert (path/'two.aux').read_bytes() == omitted
    (path/'one.tex').write_text(r'\chapter{One}\cwsubject{SUBJECTONE}\pleasecite[CITATIONONE]')
    result = compile(selected, path)
    assert 'UPDATEDONE' not in result['text'] and 'RETAINEDTWO' in result['text'], result['text']
    result = compile(source.replace(r'\begin{document}', r'\includeonly{}\begin{document}'), path)
    assert 'RETAINEDTWO' in result['text'] and 'SUBJECTTWO' in result['text'], result['text']
    assert not list(path.glob('*.aaa')) and not list(path.glob('*.ccc')) and not list(path.glob('*.ccr'))


def standalone_aux(path, engine):
    ENGINE[path] = engine
    path.mkdir(parents=True)
    (path/'one.tex').write_text(r'\section{One}\cwauthor{CHAPTERPRIVATE}')
    source = r'\documentclass{article}\usepackage[comments]{coop-writing}\begin{document}\listofcomments\include{one}\end{document}'
    compile(source, path)
    child = (path/'one.aux').read_text()
    assert child.index(r'\providecommand\cwauxlistentry') < child.index(r'\cwauxlistentry{ccc}')
    # Read this file independently: no old main-aux fallback may mask the test.
    (path/'case.aux').unlink()
    removed = r'\documentclass{article}\begin{document}\makeatletter\input{one.aux}\makeatother Independent reader.\end{document}'
    result = compile(removed, path, style=None)
    assert 'Independent reader.' in result['text'] and 'CHAPTERPRIVATE' not in result['text']


def latexmk(path, engine):
    path.mkdir(parents=True)
    (path/'coop-writing.sty').write_bytes(CANDIDATE)
    (path/'case.tex').write_text(document('article', 'after', 'front'))
    flag = {'pdflatex': '-pdf', 'lualatex': '-lualatex', 'xelatex': '-xelatex'}[engine]
    argv = ['latexmk', flag, '-interaction=nonstopmode', '-halt-on-error', 'case.tex']
    log = invoke(argv, path, 'latexmk-first.log')
    assert 'Maximum runs' not in log
    pdf = (path/'case.pdf').read_bytes()
    log = invoke(argv, path, 'latexmk-settled.log')
    assert 'Nothing to do' in log and (path/'case.pdf').read_bytes() == pdf, log[-1000:]
    check_no_streams(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--baseline-ref', default=BASELINE)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    baseline = subprocess.check_output(['git', 'show', args.baseline_ref+':coop-writing.sty'], cwd=ROOT)
    cases = []
    for engine in ENGINES:
        for cls in ['article', 'book', 'memoir', 'scrbook']:
            for order in ['none', 'before', 'after']:
                for pos in ['front', 'back']:
                    cases.append((engine+'-'+cls+'-'+order+'-'+pos, compare, (engine, cls, order, pos, baseline)))
        cases.append((engine+'-lifecycle', lifecycle, (engine,)))
        cases.append((engine+'-latexmk', latexmk, (engine,)))
        cases.append((engine+'-standalone-aux', standalone_aux, (engine,)))
        for cls in ['book', 'memoir']:
            cases.append((engine+'-'+cls+'-includeonly', partial, (engine, cls)))
    def one(case):
        name, check, params = case
        row = {'name': name, 'status': 'pass'}
        try:
            check(out/name, *params)
        except Exception as exc:
            row.update(status='fail', detail=str(exc)[-5000:])
        print(name, row['status'], flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, cases))
    summary = {'package_sha256': hashlib.sha256(CANDIDATE).hexdigest(),
               'baseline_ref': args.baseline_ref, 'baseline_sha256': hashlib.sha256(baseline).hexdigest(),
               'counts': {s: sum(r['status'] == s for r in results) for s in ['pass', 'fail']}, 'results': results}
    (out/'summary.json').write_text(json.dumps(summary, indent=2, ensure_ascii=False)+'\n')
    print(summary['counts'])
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
