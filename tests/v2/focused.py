#!/usr/bin/env python3
"""Implementation checks in isolated directories. No network or CI required."""
import argparse, csv, hashlib, json, os, pathlib, shutil, subprocess, tempfile
ROOT=pathlib.Path(__file__).resolve().parents[2]
CANDIDATE=(ROOT/'coop-writing.sty').read_bytes()
ASSERT=r'''
\ExplSyntaxOn
\cs_new_protected:Npn \CWassert #1#2
 {\str_if_eq:eeF {#1}{#2}{\errmessage{CW-ASSERT:~expected~#2;~got~#1}}}
\ExplSyntaxOff
'''
CORE=r'''
\cwdefineoperation{ping}{m}{\typeout{CW-PING:\cwcontributor:#1}}
\cwnamedef{alice}{red}{Alice Smith}
\cwdefineoperation{pong}{m}{\typeout{CW-PONG:\cwcontributor:#1}}
\cwdefinecommenttype{evidence}{Evidence needed}
\cwdefinelanguage{partial}{suffix/pong=echo,status/deferred=Later}
\cwloadaliases{partial}
\cwloadaliases{portuguese}
\cwnamedef{bob}{blue}{Bob Jones}
\begin{document}
\aliceping{before}\alicepong{after}\bobecho{alias}
\alicedefer{c1}\alicer[Visible]{COMMENTSECRET}{c1}
\aliceswapr{ORIGINAL}{PROPOSED}{s1}\cwdefer{s1}
\alicetaskr{TASKSECRET}{t1}\aliceassign{t1}{bob}
\cwset{t1}{priority=high,due=2028-02-29,category=review}
\alicereply{c1}{REPLYSECRET}\cwreply{c1}{GENERICREPLY}
\bobevidencer{EVIDENCESECRET}{e1}\bobresolve{e1}
\bobaccept{s2}\alicesugr{ACCEPTEDTEXT}{s2}
\aliceremr{REJECTEDTEXT}{s3}\aliceaccept{s3}
\CWassert{\cwentitystate{c1}}{deferred}
\CWassert{\cwentityowner{c1}}{alice}
\CWassert{\cwentityactor{c1}}{alice}
\CWassert{\cwentityassignee{t1}}{bob}
\CWassert{\cwentitystate{e1}}{resolved}
\CWassert{\cwentitystate{s2}}{accepted}
\CWassert{\cwentityactor{s2}}{bob}
\CWassert{\cwentitycategory{e1}}{evidence}
\cwlist[state=deferred]\alicelist[kind=comment]\bobassigned[state=open]
\cwreport[kind=task,assignee=bob]
\cwenableexport\cwexport
\Cwnote{DIRECTNOTESECRET}\cwnote{DIRECTCOLORSECRET}{red}
\cwchecksubmission
\end{document}
'''
def pre(mode='editing',before='',after=''):
 return r'\documentclass{article}'+'\n'+before+'\n'+r'\usepackage['+mode+r']{coop-writing}'+'\n'+after+'\n'+ASSERT

def language_body():
 return r'''
\cwdefinelanguage{partial}{status/deferred=Later}
\begin{document}
\ExplSyntaxOn
\CWassert{\__cw_status_text:n {deferred}}{Deferred}
\selectlanguage{brazilian}
\CWassert{\__cw_status_text:n {deferred}}{Adiado}
{\selectlanguage{english}\CWassert{\__cw_status_text:n {deferred}}{Deferred}}
\CWassert{\__cw_status_text:n {deferred}}{Adiado}
{\cwsetlanguage{partial}\selectlanguage{english}
 \CWassert{\__cw_status_text:n {deferred}}{Later}
 \CWassert{\__cw_status_text:n {accepted}}{Accepted}
 \cwautolanguage\CWassert{\__cw_status_text:n {deferred}}{Deferred}}
\CWassert{\__cw_status_text:n {deferred}}{Adiado}
\begin{otherlanguage}{english}
\CWassert{\__cw_status_text:n {deferred}}{Deferred}
\end{otherlanguage}
\CWassert{\__cw_status_text:n {deferred}}{Adiado}
\ExplSyntaxOff
Language checks.
\end{document}
'''

def run(engine,source,path,passes=3,expected_error=None):
 path.mkdir(parents=True,exist_ok=True)
 (path/'coop-writing.sty').write_bytes(CANDIDATE)
 (path/'case.tex').write_text(source,encoding='utf8')
 for n in range(passes):
  p=subprocess.run([engine,'-interaction=nonstopmode','-halt-on-error','-file-line-error','case.tex'],cwd=path,capture_output=True,timeout=45)
  log=p.stdout.decode('utf8','replace')+p.stderr.decode('utf8','replace')
  (path/f'pass{n+1}.console.log').write_text(log)
  if expected_error:
   assert p.returncode and expected_error in log,log[-2500:]
   return log,''
  assert p.returncode==0,log[-2500:]
 if shutil.which('pdftotext'):
  text=subprocess.check_output(['pdftotext',str(path/'case.pdf'),'-']).decode('utf8','replace')
 else: raise AssertionError('pdftotext is required to verify passive output')
 return log,text

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=pathlib.Path,default=pathlib.Path('cw-test-runs/focused'));ap.add_argument('--compatibility',action='store_true');args=ap.parse_args()
 args.output.mkdir(parents=True,exist_ok=False)
 results=[]
 def case(name,engine,source,check=lambda p,l,t:None,**kwargs):
  path=args.output/name
  if not shutil.which(engine):results.append(dict(name=name,status='skip',detail='missing engine'));return
  try:
   log,text=run(engine,source,path,**kwargs);check(path,log,text)
   results.append(dict(name=name,status='pass'))
  except Exception as e:results.append(dict(name=name,status='fail',detail=str(e)))
  print(name,results[-1]['status'],flush=True)

 block_body = (ROOT/'tests/v2/blocks.tex').read_text()
 for block_mode in ('editing', 'submit', 'publish', 'acceptingpublish'):
  def verify_blocks(path, log, text, mode=block_mode):
   for retained in ('RETAINED-SELECTION', 'ACCEPTED-ONE', 'ACCEPTED-TWO',
                    'ACCEPTED-ITEM', 'DEFERRED-ORIGINAL', 'MAIN-IDEA'):
    assert retained in text, retained
   for marked in ('TRANSIENT-COMMENT', 'RESOLVED-COMMENT', 'FIRST-COMMENT-PARAGRAPH',
                  'SECOND-COMMENT-PARAGRAPH', 'DEFERRED-PROPOSAL',
                  'NESTED-ORIGINAL', 'NESTED-PROPOSAL'):
    assert (marked in text) == (mode == 'editing'), marked
   assert 'ACCEPTED-REMOVAL' not in text
   assert ('OPEN-INSERTION' in text) == (mode in ('editing', 'acceptingpublish'))
   assert ('OPEN-REMOVAL' in text) == (mode != 'acceptingpublish')
   assert ('PRIVATE-BLOCK' in text) == (mode != 'submit')
   assert 'Token not allowed in a PDF string' not in log
   aux = (path/'case.aux').read_text()
   assert aux.count(r'\newlabel{shared}') == 1
   assert 'FIRST-COMMENT-PARAGRAPH' not in aux
  case('blocks-'+block_mode, 'lualatex',
       pre(block_mode, before=r'\usepackage{natbib}\usepackage{hyperref}')+block_body,
       verify_blocks)

 if args.compatibility:
  for name in ['entities','comment-types','comment-types-localized','localization','colors','todo-interop','hyperref-policy','citation-order','markup-policy']:
   case(name,'pdflatex',(ROOT/f'tests/v2/{name}.tex').read_text())
  for fixture,flag in [('citation-order','CWBEFORE'),('todo-interop','CWBEFORE'),('todo-interop','CWAFTER'),('hyperref-policy','CWBEFORE'),('hyperref-policy','CWAFTER'),('hyperref-policy','CWLEGACY')]:
   case(fixture+'-'+flag,'pdflatex','\\def\\'+flag+'{1}\n'+(ROOT/f'tests/v2/{fixture}.tex').read_text())
  for order in ['before','after']:
   source=pre('editing',**{order:r'\usepackage[natbib=true]{biblatex}'})+r'\begin{document}\cwauthorr{Pending}{c}\cwresolve{c}\cwanoncitep{missing}Text.\end{document}'
   case('biblatex-'+order,'pdflatex',source)
  finish(results,args.output)
  return
 for engine in ('pdflatex','lualatex','xelatex'):
  for mode in ('editing','submit','publish','acceptingpublish'):
   def verify(path,log,text,mode=mode):
    assert 'CW-PING:alice:before' in log and 'CW-PONG:bob:alias' in log
    if mode=='editing':
     rows=list(csv.DictReader((path/'case.cw.csv').open(encoding='utf8',newline='')))
     assert len(rows)==6 and 'text' not in rows[0]
     assert rows[0]['owner']=='alice' and rows[0]['replies']=='2'
     assert rows[2]['due']=='2028-02-29' and rows[2]['assignee']=='bob'
     assert 'Editorial report: 1' in ' '.join(text.split())
    else:
     assert not (path/'case.cw.csv').exists()
     for secret in ('COMMENTSECRET','TASKSECRET','REPLYSECRET','EVIDENCESECRET','DIRECTNOTESECRET','DIRECTCOLORSECRET','Editorial report','PROPOSED','REJECTEDTEXT'):
      assert secret not in text,(secret,text)
     assert 'ORIGINAL' in text and 'ACCEPTEDTEXT' in text
   case(engine+'-'+mode,engine,pre(mode)+CORE,verify)
  for order in ('before','after'):
   lang=r'\usepackage[brazilian,english]{babel}'
   case(engine+'-babel-'+order,engine,pre(**{order:lang})+language_body())
 # Polyglossia uses XeLaTeX here; LuaLaTeX needs a functioning luaotfload installation.
 poly=r'\usepackage{polyglossia}\setdefaultlanguage{english}\setotherlanguage[variant=brazilian]{portuguese}'
 polybody=language_body().replace('brazilian','portuguese')
 for order in ('before','after'):
  case('xelatex-polyglossia-'+order,'xelatex',pre(**{order:poly})+polybody)
 for name,body,error in [
  ('strict-pending',r'\cwstrictsubmission\begin{document}\cwauthorr{Pending}{c}\end{document}','Pending editorial issues'),
  ('strict-deferred',r'\cwstrictsubmission\begin{document}\cwauthorsugr{New}{s}\cwdefer{s}\end{document}','Pending editorial issues'),
  ('strict-unknown',r'\cwstrictsubmission\begin{document}\cwresolve{missing}\end{document}','Pending editorial issues'),
  ('strict-reply',r'\cwstrictsubmission\begin{document}\cwreply{missing}{Hidden}\end{document}','Pending editorial issues'),
  ('strict-assignee',r'\cwstrictsubmission\begin{document}\cwtask{Task}{t}\cwset{t}{assignee=missing}\cwresolve{t}\end{document}','Pending editorial issues'),
  ('invalid-decision',r'\begin{document}\cwauthorr{Comment}{c}\cwaccept{c}\end{document}','Invalid decision'),
  ('invalid-forward-decision',r'\cwaccept{c}\begin{document}\cwauthorr{Comment}{c}Text.\end{document}','Invalid decision'),
  ('invalid-date',r'\begin{document}\cwset{t}{due=2026-02-29}\end{document}','Invalid editorial metadata'),
  ('invalid-priority',r'\begin{document}\cwset{t}{priority=critical}\end{document}','Invalid editorial metadata'),
  ('duplicate-id',r'\begin{document}\cwauthorr{One}{c}\cwauthorr{Two}{c}\end{document}','Editorial identifier is already'),
  ('strict-clean',r'\cwstrictsubmission\cwresolve{c}\begin{document}\cwauthorr{Comment}{c}Text.\end{document}',None),
 ]:case(name,'pdflatex',pre('submit')+body,expected_error=error)
 # A suppressed error still counts toward the strict submission check.
 recovery=r'''\cwstrictsubmission\ExplSyntaxOn
\msg_redirect_name:nnn {coop-writing}{invalid-decision}{warning}
\msg_redirect_name:nnn {coop-writing}{bad-metadata}{warning}
\ExplSyntaxOff
\begin{document}\cwauthorr{Hidden}{c}\cwaccept{c}\cwresolve{c}
\cwset{c}{priority=invalid}\end{document}'''
 case('strict-recovered-invalid','pdflatex',pre('submit')+recovery,expected_error='Pending editorial issues')
 # Collision rejection must not install a partial family or overwrite the existing command.
 collision=r'''\newcommand\alicepong{Sentinel}
\ExplSyntaxOn\msg_redirect_name:nnn {coop-writing}{collision}{warning}\ExplSyntaxOff
\cwdefineoperation{pong}{m}{#1}\cwnamedef{alice}{red}{Alice}
\begin{document}\CWassert{\alicepong}{Sentinel}
\ExplSyntaxOn\cs_if_exist:NT \alicer {\errmessage{Partial family installed}}\ExplSyntaxOff
Safe.\end{document}'''
 case('collision-atomic','pdflatex',pre('submit')+collision)
 # The source token for the dangerous macro must reach CSV without execution.
 export=r'''\def\boom{\errmessage{UNSAFE EXPANSION}}
\cwnamedef{alice}{red}{Alice}
\begin{document}\alicer{Text, "quoted", ação}{c}
\aliceswapr{old}{new}{s}\cwreject[\boom]{s}
\cwset{c}{category={a,"b"}}\cwreply{c}{Reply, "q"}
\cwenableexport\cwexport[text=true]\end{document}'''
 def verify_export(path,log,text):
  rows=list(csv.DictReader((path/'case.cw.csv').open(encoding='utf8',newline='')))
  assert rows[0]['text']=='Text, "quoted", ação',rows
  assert rows[0]['category']=='a,"b"' and rows[0]['reply_text']=='Reply, "q"'
  assert rows[1]['reason']==r'\boom ' and rows[1]['old']=='old' and rows[1]['new']=='new',rows
 for engine in ('pdflatex','lualatex','xelatex'):
  case(engine+'-csv-escaping',engine,pre()+export,verify_export)
 # Disabled export never creates a file, and nofiles does not silently enable it.
 case('export-default-off','pdflatex',pre()+r'\begin{document}\cwexport Test.\end{document}',
      lambda p,l,t: (not (p/'case.cw.csv').exists()) or (_ for _ in ()).throw(AssertionError('unexpected CSV')))

 transitions=r"""\cwnamedef{alice}{red}{Alice}
\cwdefinecommenttype{evidence}{Evidence}
\cwdefinelanguage{partial}{suffix/evidence=proof,suffix/evidencer=proofr}
\cwloadaliases{partial}\cwnamedef{bob}{blue}{Bob}
\begin{document}
\alicer{Comment}{c}\alicedefer{c}\CWassert{\cwentitystate{c}}{deferred}
\cwreopen{c}\CWassert{\cwentitystate{c}}{open}\cwresolve{c}
\alicetaskr{Task}{t}\cwdefer{t}\CWassert{\cwentitystate{t}}{deferred}
\alicereopen{t}\CWassert{\cwentitystate{t}}{open}\cwresolve{t}
\aliceswapr{Old}{New}{s}\cwdefer{s}\CWassert{\cwentitystate{s}}{deferred}
\cwreopen{s}\cwreject[Reason]{s}\CWassert{\cwentitystate{s}}{rejected}
\CWassert{\cwentityreason{s}}{Reason}
\bobproofr{Evidence}{e}\CWassert{\cwentityowner{e}}{bob}\cwresolve{e}
\cwchecksubmission Text.\end{document}"""
 case('state-transitions','pdflatex',pre('submit')+transitions)
 fallback=r"""\cwdefinelanguage{partial}{status/deferred=Later}
\begin{document}\ExplSyntaxOn
{\def\languagename{partial}\CWassert{\__cw_status_text:n {deferred}}{Later}}
{\def\languagename{unsupported}\CWassert{\__cw_status_text:n {deferred}}{Deferred}}
{\def\languagename{american}\CWassert{\__cw_status_text:n {deferred}}{Deferred}}
{\def\languagename{british}\CWassert{\__cw_status_text:n {deferred}}{Deferred}}
{\def\languagename{brazil}\CWassert{\__cw_status_text:n {deferred}}{Adiado}}
\ExplSyntaxOff Text.\end{document}"""
 case('language-fallbacks','pdflatex',pre('submit')+fallback)
 # An operation collision is rejected before installation for any collaborator.
 opcollision=r"""\cwnamedef{alice}{red}{Alice}\cwnamedef{bob}{blue}{Bob}
\newcommand\bobsignal{Sentinel}
\ExplSyntaxOn\msg_redirect_name:nnn {coop-writing}{collision}{warning}\ExplSyntaxOff
\cwdefineoperation{signal}{m}{#1}
\begin{document}\CWassert{\bobsignal}{Sentinel}
\ExplSyntaxOn
\cs_if_exist:NT \alicesignal {\errmessage{Partial operation installed}}
\prop_if_in:NnT \g__cw_operation_signature_prop {signal}{\errmessage{Invalid operation committed}}
\ExplSyntaxOff Text.\end{document}"""
 case('operation-collision-atomic','pdflatex',pre('submit')+opcollision)
 # A report's totals and details must use the same canonical filters.
 report=r"""\cwnamedef{alice}{red}{Alice Smith}\begin{document}
\alicer{Hidden}{excluded}\alicetaskr{Task}{selected}\aliceassign{selected}{alice}
\cwreport[kind=task,owner=alice,assignee=alice]
\cwenableexport\cwdisableexport\cwexport Text.\end{document}"""
 def verify_report(path,log,text):
  # The ID of the excluded entity occurs in its footnote, but never as a report row.
  assert 'Editorial report: 1' in ' '.join(text.split())
  assert 'excluded Comment' not in ' '.join(text.split())
  assert not (path/'case.cw.csv').exists()
 case('filtered-report-and-disabled-export','pdflatex',pre()+report,verify_report)

 scope=r"""\cwnamedef{alice}{red}{Alice}
{\cwdefineoperation{signal}{m}{\typeout{CW-SCOPED:#1}}
\cwdefinecommenttype{evidence}{Evidence}
\alicesignal{inside}}
\cwnamedef{bob}{blue}{Bob}
\begin{document}\ExplSyntaxOn
\cs_if_exist:NT \alicesignal {\errmessage{Scoped operation leaked}}
\cs_if_exist:NT \bobsignal {\errmessage{Scoped operation registry leaked}}
\cs_if_exist:NT \bobevidence {\errmessage{Scoped category leaked}}
\prop_if_in:NnT \g__cw_operation_signature_prop {signal}{\errmessage{Descriptor leaked}}
\ExplSyntaxOff Text.\end{document}"""
 case('scoped-operation-registration','pdflatex',pre('submit')+scope)
 # Decisions removed from the source must also disappear from the auxiliary cache.
 path=args.output/'decision-removal'
 try:
  body=r'\begin{document}\cwauthorswapr{OLD}{NEW}{s}DECISION\end{document}'
  run('pdflatex',pre('publish')+body.replace('DECISION',r'\cwaccept{s}'),path)
  _,text=run('pdflatex',pre('publish')+body.replace('DECISION',''),path)
  assert 'OLD' in text and 'NEW' not in text
  assert r'\cwauxdecision{' not in (path/'case.aux').read_text()
  results.append(dict(name='decision-removal',status='pass'))
 except Exception as e:results.append(dict(name='decision-removal',status='fail',detail=str(e)))
 finish(results,args.output)

def finish(results,output):
 summary=dict(package_sha256=hashlib.sha256(CANDIDATE).hexdigest(),results=results)
 (output/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))
 print(json.dumps({s:sum(x['status']==s for x in results) for s in ('pass','fail','skip')}))
 for r in results:
  if r['status']=='fail':print(r['name'],r['detail'][-2000:])
 raise SystemExit(any(r['status']=='fail' for r in results))
if __name__=='__main__':main()
