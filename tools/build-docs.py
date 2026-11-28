
#!/usr/bin/env python3
"""Generated from coop-writing.dtx. Edit the DTX source.
Build the documented source and its extracted examples locally.
"""
from pathlib import Path
import argparse, hashlib, json, os, shutil, subprocess, tempfile
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
GENERATED = ['coop-writing.sty', 'tests/coop-writing.sty', 'README.md', 'README-pt-br.md', 'new.md', 'changes.md', 'docs/v2-roadmap.md', 'tests/v2/README.md', 'tests/v2/coppetex/README.md', 'coop-writing.bib', 'quickref-en-us.tex', 'quickref-pt-br.tex', 'max-example-en-us.tex', 'max-exemplo-pt-br.tex', 'example-fragments/editing-input.tex', 'example-fragments/editing-include.tex', 'example-fragments/submit-input.tex', 'example-fragments/submit-include.tex', 'example-fragments/publish-input.tex', 'example-fragments/publish-include.tex', 'tools/build-docs.py', 'coop-writing.ins']
PDF_SOURCES = ['coop-writing.dtx', 'quickref-en-us.tex', 'quickref-pt-br.tex',
               'max-example-en-us.tex', 'max-exemplo-pt-br.tex']

def run(args, cwd, record):
    p = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=180, check=False)
    name = f"{len(record['commands']):02d}-{Path(args[0]).name}.log"
    (cwd / name).write_bytes(p.stdout)
    record['commands'].append({'argv': args, 'returncode': p.returncode, 'log': name})
    if p.returncode:
        raise RuntimeError(p.stdout.decode('utf8', 'replace')[-4500:])

def extract(path, record):
    for name in GENERATED:
        (path / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / 'coop-writing.dtx', path / 'coop-writing.dtx')
    shutil.copyfile(ROOT / 'coop-writing.ins', path / 'coop-writing.ins')
    run(['lualatex', '-interaction=nonstopmode', '-halt-on-error', 'coop-writing.ins'], path, record)
    mismatches = [name for name in GENERATED
                  if not (ROOT / name).exists() or (ROOT / name).read_bytes() != (path / name).read_bytes()]
    if mismatches:
        raise RuntimeError('Generated files differ from the DTX: ' + ', '.join(mismatches))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check-generated', action='store_true')
    ap.add_argument('--bibtex', action='store_true', help='Explicit biblatex/BibTeX fallback; default is Biber')
    ap.add_argument('--output', type=Path, default=None)
    args = ap.parse_args()
    if not shutil.which('lualatex'):
        raise SystemExit('LuaLaTeX is required.')
    out = (args.output or ROOT / 'cw-test-runs' / ('documentation-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))).resolve()
    out.mkdir(parents=True, exist_ok=False)
    record = {'source_sha256': hashlib.sha256((ROOT / 'coop-writing.dtx').read_bytes()).hexdigest(),
              'package_sha256': hashlib.sha256((ROOT / 'coop-writing.sty').read_bytes()).hexdigest(),
              'bibliography_backend': 'bibtex' if args.bibtex else 'biber', 'commands': [],
              'generated_files': GENERATED, 'pdfs': [], 'status': 'running'}
    try:
        extract(out, record)
        record['generation'] = 'byte-identical'
        if not args.check_generated:
            backend = 'bibtex' if args.bibtex else 'biber'
            for executable in [backend, 'makeindex']:
                if not shutil.which(executable):
                    raise RuntimeError(executable + ' is required; use --bibtex only for an explicit fallback.')
            # Optional images are historical assets, never alternate documentation sources.
            if (ROOT / 'images').exists():
                shutil.copytree(ROOT / 'images', out / 'images', dirs_exist_ok=True)
            for source in PDF_SOURCES:
                stem = Path(source).stem
                tex = ['lualatex', '-interaction=nonstopmode', '-halt-on-error', '-file-line-error']
                if source.endswith('.dtx') and args.bibtex:
                    tex += ['-jobname=' + stem, chr(92) + 'def' + chr(92) + 'CWDocBibTeX{1}' + chr(92) + 'input{' + source + '}']
                else:
                    tex += [source]
                run(tex, out, record)
                if source.endswith('.dtx'):
                    run([backend, stem], out, record)
                    run(['makeindex', '-s', 'gind.ist', '-o', stem + '.ind', stem + '.idx'], out, record)
                    run(['makeindex', '-s', 'gglo.ist', '-o', stem + '.gls', stem + '.glo'], out, record)
                for _ in range(3):
                    run(tex, out, record)
                log = (out / (stem + '.log')).read_text(errors='replace')
                forbidden = ['There were undefined references', 'There were undefined citations',
                             'Please (re)run Biber', 'Please (re)run BibTeX', 'Rerun to get cross-references right']
                if any('Overfull '+chr(92)+kind in log for kind in ['hbox', 'vbox']):
                    raise RuntimeError(stem + ': overfull box; inspect layout before publishing.')
                if any(item in log for item in forbidden):
                    raise RuntimeError(stem + ': unresolved final references; inspect its log.')
                if source.endswith('.dtx') and 'Checksum passed' not in log:
                    raise RuntimeError('Documented source checksum was not verified.')
                record['pdfs'].append({'file': stem + '.pdf',
                                      'sha256': hashlib.sha256((out / (stem + '.pdf')).read_bytes()).hexdigest()})
            for pdf in record['pdfs']:
                shutil.copyfile(out / pdf['file'], ROOT / pdf['file'])
        record['status'] = 'passed'
    except Exception as exc:
        record['status'] = 'failed'
        record['error'] = str(exc)
        raise
    finally:
        (out / 'build.json').write_text(json.dumps(record, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps({'status': record['status'], 'generation': record.get('generation'),
                      'pdfs': len(record['pdfs']), 'record': str(out / 'build.json')}))

if __name__ == '__main__':
    main()
