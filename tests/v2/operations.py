#!/usr/bin/env python3
"""Verify descriptor-driven contributor families and grouped nested context."""
from pathlib import Path
import argparse
import concurrent.futures
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('focused', ROOT/'tests/v2/focused.py')
f = importlib.util.module_from_spec(spec)
spec.loader.exec_module(f)
BODY = r'''
\cwnamedef{alice}{red}{Alice}
\cwdefineoperation{XYZ}{m m}{%
  \csname\cwcontributor r\endcsname{#1}{#2}}
\cwdefinelanguage{testops}{suffix/XYZ=observation}
\cwloadaliases{testops}
\cwnamedef{bob}{blue}{Bob}
\cwdefineoperation{Nested}{m}{%
  \CWassert{\cwcontributor}{alice}%
  \bobXYZ{#1}{nested-bob}%
  \CWassert{\cwcontributor}{alice}%
  \CWassert{\cwcontributorcolor}{red}}
\cwnamedef{clara}{green}{Clara}
\ExplSyntaxOn
\clist_map_inline:nn {cwauthor,cweditor,alice,bob,clara}
  {\cs_if_exist:cF {#1XYZ}{\errmessage{Missing~XYZ~family}}
   \cs_if_exist:cF {#1Nested}{\errmessage{Missing~late~operation}}
   \cs_if_exist:cF {#1observation}{\errmessage{Missing~translated~alias}}}
\clist_if_in:NnF \g__cw_suffixes_clist {XYZ}{\errmessage{Suffix~not~registered}}
\prop_if_in:NnF \g__cw_operation_signature_prop {XYZ}{\errmessage{Descriptor~missing}}
\msg_redirect_name:nnn {coop-writing}{collision}{warning}
\ExplSyntaxOff
\newcommand\doraXYZ{Sentinel}
\cwnamedef{dora}{violet}{Dora}
\newcommand\aliceTaken{Sentinel}
\cwdefineoperation{Taken}{m}{#1}
\ExplSyntaxOn
\cs_if_exist:NT \dora {\errmessage{Partial~contributor~family}}
\prop_if_in:NnT \g__cw_operation_signature_prop {Taken}{\errmessage{Partial~descriptor}}
\cs_if_exist:NT \bobTaken {\errmessage{Partial~operation~family}}
\ExplSyntaxOff
{\cwdefineoperation{Scoped}{m}{#1}
 \ExplSyntaxOn\cs_if_exist:NF \aliceScoped {\errmessage{Missing~scoped~operation}}\ExplSyntaxOff}
\ExplSyntaxOn
\cs_if_exist:NT \aliceScoped {\errmessage{Scoped~command~leaked}}
\prop_if_in:NnT \g__cw_operation_signature_prop {Scoped}{\errmessage{Scoped~descriptor~leaked}}
\clist_if_in:NnT \g__cw_suffixes_clist {Scoped}{\errmessage{Scoped~suffix~leaked}}
\ExplSyntaxOff
\begin{document}
\aliceXYZ{FIRSTNOTE}{first}
\bobobservation{SECONDNOTE}{second}
\aliceNested{NESTEDNOTE}
\CWassert{\cwentityowner{first}}{alice}
\CWassert{\cwentityowner{second}}{bob}
\CWassert{\cwentityowner{nested-bob}}{bob}
\CWassert{\cwentitystate{first}}{open}
\CWassert{\aliceTaken}{Sentinel}\CWassert{\doraXYZ}{Sentinel}
\cwreport[kind=comment]
Public text.
\end{document}
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--jobs', type=int, default=4)
    args = ap.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    def one(case):
        engine, mode = case
        row = {'engine': engine, 'mode': mode, 'status': 'pass'}
        try:
            log, text = f.run(engine, f.pre(mode)+BODY, out/(engine+'-'+mode))
            for note in ['FIRSTNOTE', 'SECONDNOTE', 'NESTEDNOTE']:
                assert (note in text) == (mode == 'editing'), (note, text)
        except Exception as exc:
            row.update(status='fail', detail=str(exc)[-3000:])
        print(engine, mode, row['status'], flush=True)
        return row
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(one, [(e, m) for e in ['pdflatex', 'lualatex', 'xelatex']
                                     for m in ['editing', 'submit', 'publish', 'acceptingpublish']]))
    summary = {'package_sha256': hashlib.sha256(f.CANDIDATE).hexdigest(),
               'counts': {s: sum(r['status'] == s for r in results) for s in ['pass', 'fail']},
               'results': results}
    (out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(summary['counts'])
    raise SystemExit(summary['counts']['fail'] > 0)


if __name__ == '__main__':
    main()
