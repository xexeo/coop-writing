#!/usr/bin/env python3
"""Reproductions for alpha.1 defects, run against the current candidate."""
from pathlib import Path
import argparse, importlib.util, json, hashlib, fitz
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('focused',ROOT/'tests/v2/focused.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=False);results=[]
 def case(name,engine,source,check=lambda p,l,t:None,error=None):
  p=args.output/name
  try:
   log,text=f.run(engine,source,p,expected_error=error);check(p,log,text);row={'name':name,'status':'pass'}
  except Exception as e:row={'name':name,'status':'fail','detail':str(e)[-2000:]}
  results.append(row);print(name,row['status'],flush=True)
 for engine in ['pdflatex','lualatex','xelatex']:
  for order in ['before','after']:
   body=r'''\makeatletter\let\CWOriginalPDFHook\pdfstringdefPreHook\makeatother
\cwnamedef{alice}{red}{Alice}\begin{document}
\alicex{Struck note}\alicerx{Resolved note}{r}
\alicedefer{d}\alicer{Deferred note}{d}
\aliceswapr{Old}{New}{s}\cwaccept{s}
\cwsetlanguage{portuguese}\alicetaskr{Task note}{t}\cwdefer{t}
\cwreply{d}{A \textbf{bold} reply.}\makeatletter\ifx\CWOriginalPDFHook\pdfstringdefPreHook\else\errmessage{Global PDF hook changed}\fi\makeatother Final text.\end{document}'''
   def verify(p,l,t):
    toc=fitz.open(p/'case.pdf').get_toc();titles=' '.join(x[1] for x in toc)
    assert 'Struck note' in titles and 'Resolved note' in titles and 'Deferred note' in titles,toc
    assert 'bold' in titles and 'Task note' in titles,toc
    assert not any(w in titles for w in ['sout','cwcontributor','__cw']),toc
    assert 'Token not allowed in a PDF string' not in l,l[-1500:]
   case(engine+'-bookmarks-'+order,engine,f.pre(**{order:r'\usepackage{hyperref}'})+body,verify)
  for mode in ['editing','submit','publish','acceptingpublish']:
   def check(p,l,t,mode=mode):assert ('DRAFTBODY' in t)==(mode=='editing'),t
   case(engine+'-rascunho-'+mode,engine,f.pre(mode)+r'\begin{document}Before.\begin{rascunho}[Draft]DRAFTBODY\end{rascunho}After.\end{document}',check)

 for engine in ['pdflatex','lualatex','xelatex']:
  inline=r"""\cwnamedef{alice}{red}{Alice}
\newcommand\CheckInline{\ifhmode\else\errmessage{Editorial note ended the paragraph}\fi}
\begin{document}Before\alice{Note}\CheckInline
\alicer{Tracked note}{c}\CheckInline\alicex{Struck note}\CheckInline
\cwreply{c}{Reply}\CheckInline\alicetaskr{Task}{t}\CheckInline
\cwtodo{Compact todo}\CheckInline\Cwnote{Direct note}\CheckInline
\cwnote{Colored note}{blue}\CheckInline After.\end{document}"""
  case(engine+'-inline-paragraph','' + engine,f.pre(before=r'\usepackage{hyperref}')+inline)
 scoped=r'''\cwnamedef{alice}{red}{Alice}
{\cwdefineoperation{review}{m}{#1}\cwdefinelanguage{testlang}{suffix/review=rev}
 \cwloadaliases{testlang}\aliceresolve{future}
 \ExplSyntaxOn\cs_if_exist:NF \alicerev {\errmessage{Missing scoped alias}}\ExplSyntaxOff}
\begin{document}\ExplSyntaxOn
\cs_if_exist:NT \alicerev {\errmessage{Dangling alias survived its operation}}
\seq_if_in:NnT \g__cw_alias_languages_seq {testlang}{\errmessage{Alias activation leaked}}
\ExplSyntaxOff\alicer{Target}{future}Final text.\end{document}'''
 case('scoped-alias','pdflatex',f.pre('submit')+scoped)
 for mode in ['submit','editing']:
  duplicate=r'''\cwnamedef{alice}{red}{Alice}\cwnamedef{bob}{blue}{Bob}
\ExplSyntaxOn\msg_redirect_name:nnn {coop-writing}{duplicate-entity}{warning}\ExplSyntaxOff
\cwdefinecommenttype{evidence}{Evidence}
\begin{document}\alicer{ORIGINAL}{c}\bobtaskr{REPLACEMENT}{c}
\bobevidencer{CATEGORYREPLACEMENT}{c}\bobswapr{Old}{New}{c}
\CWassert{\cwentitykind{c}}{comment}\CWassert{\cwentityowner{c}}{alice}
\ExplSyntaxOn
\CWassert{\prop_item:Nn \g__cw_entity_text_prop {c}}{ORIGINAL}
\CWassert{\prop_item:Nn \g__cw_entity_category_prop {c}}{}
\int_compare:nNnF {\seq_count:N \g__cw_entity_ids_seq}={1}{\errmessage{Duplicate sequence entry}}
\ExplSyntaxOff Final text.\end{document}'''
  case('duplicate-atomic-'+mode,'pdflatex',f.pre(mode)+duplicate)
 for date in ['0000-01-01','1900-02-29','2026-04-31','2026-00-01','2026-01-00','2026-13-01']:
  case('invalid-date-'+date,'pdflatex',f.pre('submit')+r'\begin{document}\cwset{t}{due='+date+r'}Text.\end{document}',error='Invalid editorial metadata')
 for date in ['0001-01-01','2000-02-29','2028-02-29','9999-12-31']:
  case('valid-date-'+date,'pdflatex',f.pre('submit')+r'\begin{document}\cwset{t}{due='+date+r'}\cwtask{Task}{t}\cwresolve{t}\cwstrictsubmission Text.\end{document}')
 (args.output/'summary.json').write_text(json.dumps({'package_sha256':hashlib.sha256(f.CANDIDATE).hexdigest(),'results':results},ensure_ascii=False,indent=2)+'\n')
 print({s:sum(r['status']==s for r in results) for s in ['pass','fail']})
 for r in results:
  if r['status']=='fail':print(r['name'],r['detail'])
 raise SystemExit(any(r['status']=='fail' for r in results))
if __name__=='__main__':main()
