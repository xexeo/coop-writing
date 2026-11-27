#!/usr/bin/env python3
"""Local characterization matrix; no network or GitHub Actions required."""
import argparse, concurrent.futures, itertools, json, os, pathlib, re, shutil, subprocess, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
MODES = ["", "editing", "submit", "publish", "acceptingpublish"]
FLAGS = ["comments", "suggestions", "subjects", "drafts", "todos", "changecolor", "anonymize", "noanonymize", "nopdfbookmarks", "cwavoidhyperref", "toclofttitles"]
ALIASES = dict(editing="edicao", submit="submeter", publish="publicar", acceptingpublish="publicaraceitando", comments="comentarios", suggestions="sugestoes", subjects="assuntos", drafts="rascunhos", anonymize="anonimizar", noanonymize="naoanonimizar")
CLASSES = ["article", "book", "report", "memoir", "abntex2", "scrartcl", "scrbook"]
ENGINES = ["pdflatex", "lualatex", "xelatex"]
PACKAGES = ["hyperref", "biblatex", "natbib", "todonotes", "tocloft", "footmisc", "babel", "csquotes", "lineno", "xcolor"]
def powerset(xs):
    return itertools.chain.from_iterable(itertools.combinations(xs, n) for n in range(len(xs)+1))
def options(xs):
    return ",".join(x for x in xs if x)
def cases(profile):
    out = set()
    def add(engine, cls, opts, integration="none", fixture="api"):
        out.add((engine, cls, options(opts), integration, fixture))
    for e, c, m in itertools.product(ENGINES, CLASSES, MODES):
        add(e,c,[m])
        add(e,c,[m],fixture="transparent")
    for m in MODES:
        for f in FLAGS:
            add("pdflatex","book",[m,f])
        for a,b in itertools.combinations(FLAGS,2):
            add("pdflatex","book",[m,a,b])
    for a in powerset(MODES[1:]):
        add("pdflatex","book",a)
        add("pdflatex","book",reversed(a))
    for a,b in ALIASES.items():
        add("pdflatex","book",[b])
        for m in MODES:
            add("pdflatex","book",[ALIASES.get(m,m),b])
    for e,c,m,p,order in itertools.product(ENGINES,["article","book"],MODES,PACKAGES,["before","after"]):
        if profile=="smoke" and (e!="pdflatex" or c!="book" or m not in ["editing","publish"]):
            continue
        add(e,c,[m],p+":"+order)
    if profile=="exhaustive":
        for m,f in itertools.product(powerset(MODES[1:]), list(powerset(FLAGS))):
            add("pdflatex","book",(*m,*f))
        # All canonical option sets on one engine/class, not all Cartesian products.
    if profile=="smoke":
        out={x for x in out if (x[0]=="pdflatex" and x[1] in ["article","book"] and (x[2] in MODES or x[3]!="none" or x[2] in ALIASES.values()))}
    return sorted(out)
def preamble(cls,opts,integration,control=False):
    pkg,_,order=integration.partition(":")
    ext = r"\usepackage{"+pkg+"}" if pkg!="none" else ""
    if pkg=="babel": ext=r"\usepackage[brazilian]{babel}"
    if pkg=="biblatex": ext=r"\usepackage[natbib=true]{biblatex}"
    lines=[r"\documentclass{"+cls+"}"]
    if order=="before": lines.append(ext)
    if not control: lines.append(r"\usepackage["+opts+r"]{coop-writing}")
    if order=="after": lines.append(ext)
    return "\n".join(lines)+"\n"
def state_probe():
    flags=["showednotes","margins","ednotebookmarks","@showcomentario","@beanonymous","@showdraft","@showsubjects","@showsugestao","@showtodo","@modoedicao","@modosubmeter","@modopublicar","@modopublicaraceitando","@changecolor"]
    return "\\makeatletter\n"+"\n".join("\\if"+f+"\\typeout{CWSTATE:"+f+"=1}\\else\\typeout{CWSTATE:"+f+"=0}\\fi" for f in flags)+"\n\\makeatother\n"
def compile_one(case, variant, work, timeout):
    engine,cls,opts,integration,fixture=case
    path=work/variant;path.mkdir(parents=True)
    if not shutil.which(engine): return {"status":"missing-engine"}
    kp=shutil.which("kpsewhich")
    pkg=integration.partition(":")[0]
    if kp:
        for dep in [cls+".cls"]+([pkg+".sty"] if pkg!="none" else []):
            if subprocess.run([kp,dep],capture_output=True).returncode: return {"status":"missing-package","detail":dep}
    if variant!="control":
        shutil.copyfile((HERE/"baseline" if variant=="baseline" else ROOT)/"coop-writing.sty",path/"coop-writing.sty")
    shutil.copyfile(HERE/"fragment.tex",path/"fragment.tex")
    for name in ["editing","submit","publish"]:
        (path/(name+".tex")).write_text("FILE-"+name.upper()+".\n",encoding="utf8")
    if fixture=="api":
        body=(HERE/"api.tex").read_text(encoding="utf8")
        source=preamble(cls,opts,integration)+state_probe()+body
    else:
        source=preamble(cls,opts,integration,variant=="control")+(HERE/"transparent.tex").read_text(encoding="utf8")
    (path/"case.tex").write_text(source,encoding="utf8")
    logs=[]
    for n in range(3):
        try:
            p=subprocess.run([engine,"-interaction=nonstopmode","-halt-on-error","-file-line-error","case.tex"],cwd=path,capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired: return {"status":"timeout"}
        logs.append(p.stdout.decode("utf8","replace")+p.stderr.decode("utf8","replace"))
        if p.returncode: return {"status":"compile-error","detail":logs[-1][-5000:]}
    log=logs[-1]
    text=None
    if shutil.which("pdftotext"):
        p=subprocess.run(["pdftotext","-layout","case.pdf","-"],cwd=path,capture_output=True)
        if p.returncode==0: text=p.stdout.decode("utf8","replace")
    aux={}
    for ext in ["aaa","ccc","ccr","toc","lof","lot","out"]:
        f=path/("case."+ext)
        if f.exists(): aux[ext]=f.read_text(encoding="utf8",errors="replace")
    return {"status":"ok","text":text,"aux":aux,"state":re.findall(r"CWSTATE:[^\r\n]+",log),"warnings":re.findall(r"^(?:LaTeX|Package .+?) Warning:.*",log,re.M),"pages":re.findall(r"Output written on .*?\((\d+) pages?",log)}
def run(case,index,base,timeout):
    with tempfile.TemporaryDirectory(prefix="cw-",dir=base) as d:
        path=pathlib.Path(d)
        a=compile_one(case,"baseline",path,timeout)
        b=compile_one(case,"candidate",path,timeout)
        control=compile_one(case,"control",path,timeout) if case[-1]=="transparent" else None
        if a["status"].startswith("missing-") or b["status"].startswith("missing-"): status="skip"
        elif a["status"]!="ok":
            if b["status"]=="ok": status="baseline-improved"
            elif a["status"]==b["status"] and a.get("detail")==b.get("detail"): status="baseline-failure"
            else: status="unclassified-failure"
        elif b["status"]!="ok": status="regression"
        elif any(a[k]!=b[k] for k in ["text","aux","state","warnings","pages"]): status="difference"
        elif a["text"] is None or b["text"] is None: status="not-verified"
        else: status="match"
        transparency=None
        if control and control["status"]==b["status"]=="ok":
            if control["text"] is None or b["text"] is None:
                transparency="not-verified"
            else:
                institutional = ["toc","lof","lot","out"]
                same_aux = all(control["aux"].get(k)==b["aux"].get(k) for k in institutional)
                transparency="match" if same_aux and all(control[k]==b[k] for k in ["text","pages"]) else "difference"
        elif control:
            transparency="not-verified"
        return {"index":index,"case":case,"status":status,"transparency":transparency,"baseline":a,"candidate":b,"control":control}
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--profile",choices=["smoke","standard","exhaustive"],default="smoke")
    ap.add_argument("--jobs",type=int,default=2)
    ap.add_argument("--timeout",type=int,default=120)
    ap.add_argument("--output",type=pathlib.Path,default=pathlib.Path("cw-test-results.jsonl"))
    ap.add_argument("--list",action="store_true")
    ap.add_argument("--limit",type=int)
    ap.add_argument("--offset",type=int,default=0)
    args=ap.parse_args()
    matrix=cases(args.profile)
    selected=list(enumerate(matrix))[args.offset:]
    if args.limit is not None: selected=selected[:args.limit]
    print("matrix:",len(matrix),"selected:",len(selected))
    if args.list:
        for i,c in selected: print(i,*c,sep="\t")
        return
    counts={}
    with args.output.open("w",encoding="utf8") as out, concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        # Bounded batches avoid queuing tens of thousands of futures at once.
        for start in range(0,len(selected),max(1,args.jobs*4)):
            batch=selected[start:start+max(1,args.jobs*4)]
            for result in pool.map(lambda t:run(t[1],t[0],None,args.timeout),batch):
                out.write(json.dumps(result,ensure_ascii=False)+"\n");out.flush()
                k=result["status"];counts[k]=counts.get(k,0)+1
                if result["transparency"] in ("difference","not-verified"):
                    key="transparency-"+result["transparency"]
                    counts[key]=counts.get(key,0)+1
                print(result["index"],k,result["case"],flush=True)
    print(json.dumps(counts,sort_keys=True))
    raise SystemExit(1 if any(k in counts for k in ["regression","difference","baseline-failure","baseline-improved","unclassified-failure","not-verified","transparency-difference","transparency-not-verified"]) else 0)
if __name__=="__main__": main()
