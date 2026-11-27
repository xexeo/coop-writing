#!/usr/bin/env python3
"""Local characterization matrix; no network or GitHub Actions required."""
import argparse, concurrent.futures, datetime, gzip, hashlib, itertools, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, traceback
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
    if profile=="quick":
        # Interleave engines, modes and classes before package-order probes.
        core=[(e,c,m,"none",fixture) for m in MODES for e in ENGINES
              for c,fixture in [("article","api"),("book","transparent")]]
        integration=[(e,"article","editing",p+":"+order,"api")
                     for p in ["todonotes","hyperref","biblatex","babel"]
                     for order in ["before","after"] for e in ENGINES]
        return core+integration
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
def compile_one(case, variant, work, timeout, snapshot, logdir):
    engine,cls,opts,integration,fixture=case
    path=work/variant;path.mkdir(parents=True)
    if not shutil.which(engine): return {"status":"missing-engine"}
    kp=shutil.which("kpsewhich")
    pkg=integration.partition(":")[0]
    if kp:
        for dep in [cls+".cls"]+([pkg+".sty"] if pkg!="none" else []):
            if subprocess.run([kp,dep],capture_output=True).returncode: return {"status":"missing-package","detail":dep}
    if variant!="control":
        shutil.copyfile(snapshot/variant/"coop-writing.sty",path/"coop-writing.sty")
    shutil.copyfile(snapshot/"fragment.tex",path/"fragment.tex")
    for name in ["editing","submit","publish"]:
        (path/(name+".tex")).write_text("FILE-"+name.upper()+".\n",encoding="utf8")
    if fixture=="api":
        body=(snapshot/"api.tex").read_text(encoding="utf8")
        source=preamble(cls,opts,integration)+state_probe()+body
    else:
        source=preamble(cls,opts,integration,variant=="control")+(snapshot/"transparent.tex").read_text(encoding="utf8")
    (path/"case.tex").write_text(source,encoding="utf8")
    logs=[]
    logdir.mkdir(parents=True, exist_ok=True)
    (logdir/"case.tex").write_text(source, encoding="utf8")
    for n in range(3):
        try:
            p=subprocess.run([engine,"-interaction=nonstopmode","-halt-on-error","-file-line-error","case.tex"],cwd=path,capture_output=True,timeout=timeout)
        except subprocess.TimeoutExpired as exc:
            with gzip.open(logdir/f"pass-{n+1}.console.log.gz", "wb") as log_file:
                log_file.write((exc.stdout or b"") + (exc.stderr or b""))
            if (path/"case.log").exists():
                with gzip.open(logdir/f"pass-{n+1}.tex.log.gz", "wb") as log_file:
                    log_file.write((path/"case.log").read_bytes())
            return {"status":"timeout","pass":n+1}
        with gzip.open(logdir/f"pass-{n+1}.console.log.gz", "wb") as log_file:
            log_file.write(p.stdout + p.stderr)
        if (path/"case.log").exists():
            with gzip.open(logdir/f"pass-{n+1}.tex.log.gz", "wb") as log_file:
                log_file.write((path/"case.log").read_bytes())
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
def run(case,index,base,timeout,snapshot,logs):
    with tempfile.TemporaryDirectory(prefix="cw-",dir=base) as d:
        path=pathlib.Path(d)
        a=compile_one(case,"baseline",path,timeout,snapshot,logs/str(index)/"baseline")
        b=compile_one(case,"candidate",path,timeout,snapshot,logs/str(index)/"candidate")
        control=compile_one(case,"control",path,timeout,snapshot,logs/str(index)/"control") if case[-1]=="transparent" else None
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
def capture_command(args):
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, timeout=30)
        return {"returncode":p.returncode, "stdout":p.stdout.decode("utf8","replace").strip(),
                "stderr":p.stderr.decode("utf8","replace").strip()}
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"error":str(exc)}

def package_info(path):
    data = path.read_bytes()
    source = data.decode("utf8","replace")
    version = re.search(r"\\def\\cw@version\{([^}]+)\}",source)
    if not version:
        version = re.search(r"\\ProvidesPackage\{coop-writing\}\[([^\]]+)\]",source)
    return {"version":version.group(1) if version else "unknown",
            "sha256":hashlib.sha256(data).hexdigest()}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--profile",choices=["quick","smoke","standard","exhaustive"],default="quick")
    ap.add_argument("--jobs",type=int,default=2)
    ap.add_argument("--timeout",type=int,default=30,help="Maximum seconds per compiler pass")
    ap.add_argument("--time-budget",type=float,help="Stop scheduling new batches after this many seconds; 0 means unlimited. Default: 120 except exhaustive.")
    ap.add_argument("--output",type=pathlib.Path,help="Optional additional JSONL output (must not exist)")
    ap.add_argument("--log-dir",type=pathlib.Path,default=pathlib.Path("cw-test-runs"))
    ap.add_argument("--list",action="store_true")
    ap.add_argument("--limit",type=int)
    ap.add_argument("--offset",type=int,default=0)
    args=ap.parse_args()
    if args.jobs < 1 or args.timeout < 1 or args.offset < 0 or (args.limit is not None and args.limit < 0):
        ap.error("Invalid jobs, timeout, offset, or limit")
    budget=args.time_budget if args.time_budget is not None else (0 if args.profile=="exhaustive" else 120)
    if budget < 0 or not __import__("math").isfinite(budget):
        ap.error("Time budget must be finite and nonnegative")
    matrix=cases(args.profile)
    selected=list(enumerate(matrix))[args.offset:]
    if args.limit is not None: selected=selected[:args.limit]
    if args.list:
        print("matrix:",len(matrix),"selected:",len(selected))
        for i,c in selected: print(i,*c,sep="\t")
        return
    if args.output and args.output.exists():
        ap.error("Output already exists; choose a new path")
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    directory=args.log_dir.resolve()/stamp
    directory.mkdir(parents=True, exist_ok=False)
    snapshot=directory/"snapshot"
    for variant, source in [("baseline",HERE/"baseline"),("candidate",ROOT)]:
        (snapshot/variant).mkdir(parents=True)
        shutil.copyfile(source/"coop-writing.sty",snapshot/variant/"coop-writing.sty")
    for name in ["api.tex","transparent.tex","fragment.tex","run.py"]:
        shutil.copyfile(HERE/name,snapshot/name)
    metadata={"started_utc":stamp,"profile":args.profile,"jobs":args.jobs,"timeout":args.timeout,
              "matrix_size":len(matrix),"selected":len(selected),"offset":args.offset,"limit":args.limit,"time_budget_seconds":budget,
              "argv":sys.argv,"python":sys.version,"git_head":capture_command(["git","rev-parse","HEAD"]),
              "git_status":capture_command(["git","status","--porcelain","--untracked-files=no"]),
              "packages":{v:package_info(snapshot/v/"coop-writing.sty") for v in ["baseline","candidate"]},
              "engines":{e:capture_command([e,"--version"]) for e in ENGINES},
              "snapshot_sha256":{str(p.relative_to(snapshot)):hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in snapshot.rglob("*") if p.is_file()}}
    (directory/"metadata.json").write_text(json.dumps(metadata,indent=2,ensure_ascii=False),encoding="utf8")
    counts={}
    completed=0
    state="interrupted"
    with (directory/"run.log").open("w",encoding="utf8",buffering=1) as journal, \
         (directory/"results.jsonl").open("w",encoding="utf8",buffering=1) as out:
        def report(*parts):
            line=" ".join(map(str,parts))
            print(line,flush=True)
            print(line,file=journal,flush=True)
        report("coop-writing test run",stamp)
        for v,info in metadata["packages"].items():
            report(v,info["version"],"SHA-256:",info["sha256"])
        report("Git HEAD:",metadata["git_head"].get("stdout","unavailable"))
        report("matrix:",len(matrix),"selected:",len(selected),"profile:",args.profile)
        report("Log directory:",directory)
        report("Scheduling budget (seconds):",budget or "unlimited")
        started=time.monotonic()
        extra=None
        try:
            if args.output:
                extra=args.output.open("x",encoding="utf8",buffering=1)
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
                for start in range(0,len(selected),args.jobs):
                    if budget and time.monotonic()-started >= budget:
                        state="budget-exhausted"
                        break
                    batch=selected[start:start+args.jobs]
                    for result in pool.map(lambda t:run(t[1],t[0],None,args.timeout,snapshot,directory/"logs"),batch):
                        line=json.dumps(result,ensure_ascii=False)
                        out.write(line+"\n");out.flush()
                        if extra:
                            extra.write(line+"\n");extra.flush()
                        k=result["status"];counts[k]=counts.get(k,0)+1
                        if result["transparency"] in ("difference","not-verified"):
                            key="transparency-"+result["transparency"]
                            counts[key]=counts.get(key,0)+1
                        completed+=1
                        report(result["index"],k,result["case"],"transparency:",result["transparency"])
            if completed==len(selected):
                state="complete"
        except BaseException:
            report(traceback.format_exc())
            raise
        finally:
            if extra: extra.close()
            summary={"state":state,"completed":completed,"selected":len(selected),"not_executed":len(selected)-completed,
                     "remaining_indices":[i for i,_ in selected[completed:]],"elapsed_seconds":round(time.monotonic()-started,3),"counts":counts,
                     "finished_utc":datetime.datetime.now(datetime.timezone.utc).isoformat()}
            (directory/"summary.json").write_text(json.dumps(summary,indent=2),encoding="utf8")
            report(json.dumps(summary,sort_keys=True))
    findings=any(k in counts for k in ["regression","difference","baseline-failure","baseline-improved","unclassified-failure","not-verified","transparency-difference","transparency-not-verified"])
    raise SystemExit(1 if findings else (2 if state!="complete" else 0))
if __name__=="__main__": main()
