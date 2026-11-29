#!/usr/bin/env python3
"""Release checks for real bibliographies, publisher classes and clean artifacts.

Every case gets an isolated directory and frozen candidate bytes. Rollback tests
exercise latexrelease with the installed dependency versions, not a historical
TeX distribution. The summary preserves that distinction explicitly.
"""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import time
import fitz

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('focused', ROOT/'tests/v2/focused.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
ENGINES = ['pdflatex', 'lualatex', 'xelatex']
MODES = ['editing', 'submit', 'publish', 'acceptingpublish']
BIB = r'''@article{public2020,
  author = {Rivera, Maria}, title = {Public Evidence for Learning},
  journaltitle = {Example Journal}, journal = {Example Journal},
  date = {2020}, year = {2020}, volume = {12}, pages = {1--10}}
@article{private2021,
  author = {Privateidentity, Secretperson}, title = {{PRIVATEBIBTITLE}},
  journaltitle = {Example Journal}, journal = {Example Journal},
  date = {2021}, year = {2021}, volume = {13}, pages = {11--20}}
'''


def invoke(argv, path, stem):
    result = subprocess.run(argv, cwd=path, capture_output=True, timeout=90)
    output = result.stdout + result.stderr
    (path/(stem+'.console.log')).write_bytes(output)
    if result.returncode:
        raise AssertionError(output.decode('utf8', 'replace')[-3000:])
    return output.decode('utf8', 'replace')


def clean_pdf(path, forbidden):
    with fitz.open(path/'case.pdf') as doc:
        content = '\n'.join(p.get_text() for p in doc)
        content += json.dumps(doc.metadata) + json.dumps(doc.get_toc())
        # Text extraction alone misses links, annotations and PDF object strings.
        for n in range(1, doc.xref_length()):
            content += doc.xref_object(n)
            if doc.xref_is_stream(n):
                content += doc.xref_stream(n).decode('latin1')
    for word in forbidden:
        assert word not in content, ('PDF leak', word)
    return content


def bibliography(path, engine, mode, backend, order):
    assert shutil.which(backend), 'Missing bibliography processor: '+backend
    (path/'refs.bib').write_text(BIB)
    if backend == 'biber':
        package = r'\usepackage[backend=biber,style=authoryear,natbib=true]{biblatex}\addbibresource{refs.bib}'
        ending = r'\printbibliography'
    else:
        package = r'\usepackage[round,authoryear]{natbib}'
        ending = r'\bibliographystyle{plainnat}\bibliography{refs}'
    source = f.pre(mode, **{order: package}) + r'''
\begin{document}
Public evidence~\citep{public2020}.
Protected~\cwanoncitep{private2021}.
\cwanoncitet{private2021} reports related evidence.
''' + ending + r'\end{document}'
    (path/'case.tex').write_text(source)
    invoke([engine, '-interaction=nonstopmode', '-halt-on-error', 'case.tex'], path, 'first')
    invoke([backend, 'case'], path, backend)
    log, text = f.run(engine, source, path)
    assert 'Rivera' in text and '2020' in text, text
    assert 'undefined citations' not in log and 'Citation ' not in log, log[-1500:]
    if mode == 'submit':
        clean_pdf(path, ['Privateidentity', 'Secretperson', 'PRIVATEBIBTITLE'])
        aux = (path/('case.bcf' if backend == 'biber' else 'case.aux')).read_text()
        assert 'private2021' not in aux, aux
        assert 'PRIVATEBIBTITLE' not in (path/'case.bbl').read_text()
    else:
        assert 'Privateidentity' in text and 'PRIVATEBIBTITLE' in text, text


def publisher(path, engine, mode, cls):
    assert subprocess.run(['kpsewhich', cls+'.cls'], capture_output=True).returncode == 0, 'Missing class: '+cls
    options = {'acmart': 'manuscript,nonacm', 'revtex4-2': 'aps,preprint',
               'IEEEtran': 'journal', 'elsarticle': 'preprint'}[cls]
    source = r'\documentclass['+options+']{'+cls+'}\n'+r'\usepackage['+mode+']{coop-writing}'
    if cls == 'elsarticle':
        # Select scalable Latin Modern fonts explicitly, as a document may.
        source += r'\usepackage{lmodern}'
    source += r'''
\cwnamedef{alice}{red}{Alice}
\begin{document}
\section{Methods}
Main text.\alicer[Selected passage]{EDITORIALSECRET}{c}
\cwresolve{c}\aliceswapr{OLDWORDING}{NEWWORDING}{s}\cwaccept{s}
\alicetaskr{TASKSECRET}{t}\cwresolve{t}
\cwreport
\end{document}
'''
    if cls == 'revtex4-2':
        # REVTeX collects footnotes into its bibliography; render that pipeline.
        (path/'refs.bib').write_text(BIB)
        source = source.replace(r'\end{document}', r'\cite{public2020}\bibliography{refs}\end{document}')
        (path/'case.tex').write_text(source)
        invoke([engine, '-interaction=nonstopmode', '-halt-on-error', 'case.tex'], path, 'first')
        invoke(['bibtex', 'case'], path, 'bibtex')
    log, text = f.run(engine, source, path)
    assert 'Main text' in text and 'Selected passage' in text and 'NEWWORDING' in text, text
    assert 'OLDWORDING' not in text, text
    if mode == 'editing':
        assert 'EDITORIALSECRET' in text and 'TASKSECRET' in text, text
    else:
        clean_pdf(path, ['EDITORIALSECRET', 'TASKSECRET', 'Alice'])


def privacy(path, engine, mode):
    body = r'''
\cwnamedef{alice}{red}{CONTRIBUTORSECRET}
\cwblind{\lab}{AFFILIATIONSECRET}{Anonymous laboratory}
\begin{document}
\tableofcontents
\section{Public title}
\alicer[Public passage]{COMMENTSECRET}{IDENTIFIERSECRET}
\cwresolve{IDENTIFIERSECRET}
\aliceswapr{Original wording}{Accepted wording}{change}\cwaccept{change}
\cwreply{IDENTIFIERSECRET}{REPLYSECRET}
\cwset{IDENTIFIERSECRET}{category=CATEGORYSECRET}
\lab.\cwanon{IDENTITYSECRET}.
\cwtodo[inline]{TODOSECRET}
\begin{cwdraft}DRAFTSECRET\end{cwdraft}
\cwlist\cwreport\listofcomments
\cwenableexport\cwexport[text=true]
\end{document}
'''
    secrets = ['CONTRIBUTORSECRET', 'COMMENTSECRET', 'IDENTIFIERSECRET',
               'REPLYSECRET', 'CATEGORYSECRET', 'TODOSECRET', 'DRAFTSECRET']
    source = f.pre(mode, before=r'\usepackage{hyperref}') + body
    log, text = f.run(engine, source, path)
    clean_pdf(path, secrets + (['AFFILIATIONSECRET', 'IDENTITYSECRET'] if mode == 'submit' else []))
    assert not (path/'case.cw.csv').exists()
    for ext in ['aux', 'out', 'toc', 'lof', 'lot', 'aaa', 'ccc', 'ccr']:
        artifact = path/('case.'+ext)
        if artifact.exists():
            for word in secrets:
                assert word not in artifact.read_text(), (ext, word)
    # The documented stale-file contract must be observable on a reused directory.
    for ext in ['cw.csv', 'ccc']:
        (path/('case.'+ext)).write_text('STALEEDITORIALFILE')
    f.run(engine, source, path)
    for ext in ['cw.csv', 'ccc']:
        assert (path/('case.'+ext)).read_text() == 'STALEEDITORIALFILE'
    clean_pdf(path, secrets + ['STALEEDITORIALFILE'])


def complex_markup(path, engine, mode):
    source = f.pre(mode, before=r'\usepackage{hyperref}') + r'''
\cwnamedef{alice}{red}{Alice}
\makeatletter\@ifundefined{SOUL@cmds}{}{\edef\CWOriginalSoul{\the\SOUL@cmds}}\makeatother
\begin{document}
\tableofcontents\listoffigures
\section[Public heading]{Public \texorpdfstring{\textbf{heading}}{heading}}
\alicer[Text with \textbf{bold} and \emph{emphasis}.]{Check the units.}{c}
\cwresolve{c}
\aliceswapr{A \textbf{broad} claim}{A \emph{narrow} claim}{s}\cwaccept{s}
Inline mathematics remains outside the selection: $x^2+y^2=z^2$.
\begin{figure}[hbt!]\centering\rule{1cm}{1cm}
\caption[Public caption]{Public \textbf{caption}.}\label{fig:public}
\end{figure}
\alicer[Figure~\ref{fig:public}, page~\pageref{fig:public}; \autoref{fig:public}]{Check the caption.}{f}\cwresolve{f}
\makeatletter\@ifundefined{SOUL@cmds}{}{\edef\CWAfterSoul{\the\SOUL@cmds}
\ifx\CWOriginalSoul\CWAfterSoul\else\errmessage{Soul registration leaked}\fi}\makeatother
\end{document}
'''
    log, text = f.run(engine, source, path)
    assert 'narrow' in text and 'broad' not in text, text
    assert 'There were undefined references' not in log, log[-1000:]
    assert 'Token not allowed in a PDF string' not in log, log[-1000:]


def rollback(path, engine, mode):
    # Require an actually applied rollback, not just an accepted option string.
    source = r'\RequirePackage[2020-10-01]{latexrelease}' + f.pre(mode) + r'''
\makeatletter
\typeout{CW-FORMAT:\fmtversion}
\ifnum\pdfstrcmp{\fmtversion}{2020-10-01}=0\else\errmessage{Wrong rollback date}\fi
\makeatother
\cwnamedef{alice}{red}{Alice}
\begin{document}\aliceswapr{OLD}{NEW}{s}\cwaccept{s}
\alicetaskr{TASKSECRET}{t}\cwresolve{t}
\cwreport\cwstrictsubmission Text.\end{document}
'''
    # pdfstrcmp is pdfTeX-specific; the expandable expl3 comparison is portable.
    source = source.replace(r'\ifnum\pdfstrcmp{\fmtversion}{2020-10-01}=0\else\errmessage{Wrong rollback date}\fi',
                            r'\CWassert{\fmtversion}{2020-10-01}')
    log, text = f.run(engine, source, path)
    assert 'CW-FORMAT:2020-10-01' in log
    assert 'NEW' in text and 'OLD' not in text, text


def manual_contract(path):
    dtx = (ROOT/'coop-writing.dtx').read_text().split('% \\StopEventually', 1)[0]
    blocks = list(re.finditer(r'% \\begin\{verbatim\}.*?% \\end\{verbatim\}', dtx, re.S))
    assert len(blocks) >= 59
    for i, block in enumerate(blocks):
        end = blocks[i+1].start() if i+1 < len(blocks) else len(dtx)
        result = dtx[block.end():end]
        assert r'\CWExampleResult' in result, 'Missing result for example '+str(i+1)
    assert r'\cwprintresponses' not in dtx and r'\cwresponse' not in dtx
    (path/'audit.json').write_text(json.dumps({'paired_verbatim_examples': len(blocks)}))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=4)
    ap.add_argument('--group', choices=['all', 'bibliography', 'publisher', 'privacy', 'markup', 'rollback', 'manual'], default='all')
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    cases = []
    for engine in ENGINES:
        for mode in MODES:
            for backend in ['biber', 'bibtex']:
                for order in ['before', 'after']:
                    cases.append(('bibliography', engine+'-'+mode+'-'+backend+'-'+order,
                                  bibliography, (engine, mode, backend, order)))
            for cls in ['IEEEtran', 'elsarticle', 'revtex4-2', 'acmart']:
                cases.append(('publisher', engine+'-'+mode+'-'+cls, publisher, (engine, mode, cls)))
            cases.append(('markup', engine+'-'+mode, complex_markup, (engine, mode)))
            cases.append(('rollback', engine+'-'+mode, rollback, (engine, mode)))
            if mode != 'editing':
                cases.append(('privacy', engine+'-'+mode, privacy, (engine, mode)))
    cases.append(('manual', 'paired-results', manual_contract, ()))
    if args.group != 'all':
        cases = [c for c in cases if c[0] == args.group]
    def one(case):
        group, name, check, params = case
        path = out/(group+'-'+name)
        path.mkdir()
        (path/'coop-writing.sty').write_bytes(f.CANDIDATE)
        row = {'group': group, 'name': name, 'status': 'pass'}
        try:
            check(path, *params)
        except Exception as exc:
            row.update(status='fail', detail=str(exc)[-4000:])
        print(group, name, row['status'], flush=True)
        return row
    start = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, cases))
    summary = {'source_sha256': hashlib.sha256((ROOT/'coop-writing.dtx').read_bytes()).hexdigest(),
               'package_sha256': hashlib.sha256(f.CANDIDATE).hexdigest(),
               'counts': {s: sum(r['status'] == s for r in results) for s in ['pass', 'fail']},
               'seconds': round(time.monotonic()-start, 2),
               'rollback_scope': 'latexrelease 2020-10-01 with installed contemporary expl3 and dependencies; not an original 2020 distribution',
               'privacy_scope': 'fresh clean PDF objects/streams, bookmarks, metadata, aux/list files; stale files are intentionally retained',
               'publisher_fonts': 'elsarticle explicitly selects lmodern; other publisher classes use their defaults',
               'bibliography_data': 'synthetic records for deterministic rendering tests, not scholarly references',
               'results': results}
    (out/'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(summary['counts']))
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
