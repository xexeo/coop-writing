#!/usr/bin/env python3
"""Candidate compilation and output-contract regression, without workflows."""
from pathlib import Path
import argparse, concurrent.futures, hashlib, importlib.util, json, re, shutil
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('characterization',ROOT/'tests/v2/run.py')
characterization=importlib.util.module_from_spec(spec);spec.loader.exec_module(characterization)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
 ap.add_argument('--profile',choices=['quick','standard'],default='standard');ap.add_argument('--integration');ap.add_argument('--class-name');ap.add_argument('--core-only',action='store_true');ap.add_argument('--jobs',type=int,default=6)
 args=ap.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
 snapshot=out/'snapshot';(snapshot/'candidate').mkdir(parents=True)
 shutil.copyfile(ROOT/'coop-writing.sty',snapshot/'candidate/coop-writing.sty')
 for name in ['api.tex','transparent.tex','fragment.tex']:shutil.copyfile(ROOT/'tests/v2'/name,snapshot/name)
 cases=characterization.cases(args.profile)
 if args.integration:cases=[c for c in cases if c[3].split(':')[0]==args.integration]
 if args.class_name:cases=[c for c in cases if c[1]==args.class_name]
 if args.core_only:cases=[c for c in cases if c[2] in characterization.MODES and c[3]=='none']
 def one(pair):
  index,case=pair;p=out/'cases'/str(index);p.mkdir(parents=True)
  result=characterization.compile_one(case,'candidate',p,30,snapshot,p/'logs')
  row={'index':index,'case':case,'status':result['status']}
  if result['status'].startswith('missing-'):row.update(status='skip',detail=result.get('detail'));return row
  if result['status']!='ok':row.update(status='fail',detail=result.get('detail'));return row
  if case[-1]=='transparent':
   control=characterization.compile_one(case,'control',p,30,snapshot,p/'control-logs')
   if control['status']!='ok':return dict(row,status='fail',detail='Control: '+str(control))
   assert result['text'] is not None,'pdftotext required'
   expected={k:control[k] for k in ['text','pages']};actual={k:result[k] for k in expected}
   if expected!=actual or any(result['aux'].get(k)!=control['aux'].get(k) for k in ['toc','lof','lot','out']):
    return dict(row,status='fail',detail='Transparency differs from no-package control')
   row['transparency']='match'
  else:
   # Layout extraction can interleave margin markers with a hyphenated word.
   # API sentinel words are uppercase; remove only a line-end hyphen plus
   # whitespace/numeric note markers before an uppercase continuation.
   # Tester is the contributor in api.tex; its margin labels are not body text.
   extracted=re.sub(r'\bTester:\d+\b', '', result['text'])
   extracted=re.sub(r'(?<=[A-Z])-\s+(?:\d+\s*)?(?=[A-Z])', '', extracted)
   text=re.sub(r'\s+','',extracted)
   state=dict(re.findall(r'CWSTATE:([^=]+)=(\d)', '\n'.join(result['state'])))
   checks={'MAINTEXT':True,'REALIDENTITY':state['@beanonymous']=='0','BLINDIDENTITY':state['@beanonymous']=='1',
           'COMMENTTEXT':state['@showcomentario']=='1','INSERTTEXT':state['@showsugestao']=='1' or state['@modopublicaraceitando']=='1',
           'REMOVETEXT':state['@showsugestao']=='1' or state['@modopublicaraceitando']=='0'}
   # Raw notes have a stricter clean-mode gate than independent feature flags.
   passive=state['@modopublicar']=='1' or state['@modosubmeter']=='1'
   checks['DIRECTNOTE']=not passive
   bad={k:{'expected':v,'found':k in text} for k,v in checks.items() if (k in text)!=v}
   if bad:return dict(row,status='fail',detail=bad)
  return dict(row,status='pass')
 results=[]
 with (out/'results.jsonl').open('w',buffering=1) as journal,concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
  for r in pool.map(one,enumerate(cases)):
   results.append(r);journal.write(json.dumps(r,ensure_ascii=False)+'\n')
   if len(results)%50==0 or r['status']=='fail':print(len(results),'/',len(cases),r['status'],r['case'],flush=True)
 summary={'package_sha256':hashlib.sha256((snapshot/'candidate/coop-writing.sty').read_bytes()).hexdigest(),
          'profile':args.profile,'integration':args.integration,'class_name':args.class_name,'core_only':args.core_only,'total':len(results),'counts':{s:sum(r['status']==s for r in results) for s in ['pass','fail','skip']},'results':results}
 (out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
 print(summary['counts']);raise SystemExit(summary['counts']['fail']>0)
if __name__=='__main__':main()
