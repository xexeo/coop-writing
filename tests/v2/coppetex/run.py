#!/usr/bin/env python3
"""Read-only CoppeTeX maximal-example integration tests."""
import argparse
import hashlib
import itertools
import json
import pathlib
import re
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PIN = "e29ade8be115faa17b4b5398568c804a18f79783"
MODES = ["", "editing", "submit", "publish", "acceptingpublish"]
ENGINES = {"pdflatex": "-pdf", "lualatex": "-lualatex"}
AUX = ["toc", "lof", "lot", "loq", "lop", "loa", "lom", "lab", "los", "lsg", "lgs", "ind", "bbl"]
EDITORIAL = ["aaa", "ccc", "ccr"]

def invoke(args, cwd, timeout):
    return subprocess.run(args, cwd=cwd, capture_output=True, timeout=timeout)

def once(text, anchor, replacement):
    if text.count(anchor) != 1:
        raise ValueError("Expected exactly one anchor: "+repr(anchor))
    return text.replace(anchor, replacement, 1)

def variant(source, mode, position, annotated, baseline=False):
    load = "\\usepackage"+("["+mode+"]" if mode else "")+"{coop-writing}\n"
    if position == "early":
        # The next line is unique to the real preamble, unlike examples in verbatim.
        anchor = "\\usepackage{ufrj-coppe}\n%% coppe-max-exemplo.tex"
        source = once(source, anchor, "\\usepackage{ufrj-coppe}\n"+load+"%% coppe-max-exemplo.tex")
    else:
        source = once(source, "\n\\begin{document}\n", "\n"+load+"\\begin{document}\n")
    if annotated:
        source = once(source, "\n\\begin{document}\n", "\n\\cwnamedef{cwtester}{red}{Reviewer}\n\\begin{document}\n")
        source = once(source, "  \\mainmatter\n  \\chapter{Introdução}\n", "  \\mainmatter\n  \\chapter{Introdução}\n\n"+(HERE/"annotations.tex").read_text(encoding="utf8")+"\n")
        source = once(source, "  \\chapter{Conclusões}\n", "  \\chapter{Conclusões}\n\n"+(HERE/"second.tex").read_text(encoding="utf8")+"\n")
        source = once(source, "  \\backmatter\n\n  % Tipos exóticos", "  \\backmatter\n\n\\listofsubjects\n\\listofcomments\n\\listofcitationneeds\n\n  % Tipos exóticos")
    return source

def digest(data):
    return hashlib.sha256(data).hexdigest()

def compile_case(dist, source, directory, engine, sty, timeout, raster, verapdf):
    directory.mkdir(parents=True, exist_ok=False)
    # Copy the entire distribution (including binary logos and bibliography).
    shutil.copytree(dist, directory, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("manuais", "exemplos", ".git", "coop-writing.sty"))
    name = "coppe-max-exemplo"
    (directory/(name+".tex")).write_text(source, encoding="utf8")
    if sty:
        shutil.copyfile(sty, directory/"coop-writing.sty")
    result = {"status": "ok", "engine": engine, "directory": str(directory)}
    try:
        proc = invoke(["latexmk", ENGINES[engine], "-g", "-interaction=nonstopmode",
                       "-halt-on-error", "-file-line-error", "-shell-escape", name+".tex"], directory, timeout)
    except subprocess.TimeoutExpired:
        return dict(result, status="timeout")
    (directory/"runner.log").write_bytes(proc.stdout+proc.stderr)
    pdf = directory/(name+".pdf")
    if proc.returncode or not pdf.is_file():
        return dict(result, status="compile-error", returncode=proc.returncode)
    p = invoke(["pdftotext", "-layout", pdf.name, "-"], directory, timeout)
    if p.returncode:
        return dict(result, status="extract-error")
    result["text_sha256"] = digest(p.stdout)
    result["pages"] = p.stdout.count(b"\f")
    result["markers"] = {m: m.encode() in p.stdout for m in [
        "CWANNOTATION", "CWCOMMENT", "CWDRAFT", "CWTODO", "CWSUBJECT",
        "CWOLD", "CWNEW", "CWIDENTITY", "CWANONYMOUS", "CWSECOND"]}
    (directory/"extracted.txt").write_bytes(p.stdout)
    # Compare actual institutional files, not just the public command definitions.
    result["institutional"] = {}
    for f in directory.glob(name+".*"):
        ext = f.suffix[1:]
        if ext in AUX or ext in ("lmp","loa","lol","loalg","lomapa"):
            result["institutional"][ext] = digest(f.read_bytes())
    result["editorial"] = {}
    for ext in EDITORIAL:
        f = directory/(name+"."+ext)
        if f.exists():
            result["editorial"][ext] = f.read_text(encoding="utf8", errors="replace")
    log = directory/(name+".log")
    if log.exists():
        result["warnings"] = re.findall(r"^(?:LaTeX|Package .+?) Warning:.*",
                                        log.read_text(encoding="utf8",errors="replace"), re.M)
    if raster:
        p = invoke(["pdftoppm", "-r", "96", "-png", pdf.name, "raster"], directory, timeout)
        if p.returncode:
            return dict(result, status="raster-error")
        result["raster"] = [digest(f.read_bytes()) for f in sorted(directory.glob("raster-*.png"))]
    if verapdf:
        p = invoke(["verapdf", "--format", "xml", pdf.name], directory, timeout)
        (directory/"verapdf.xml").write_bytes(p.stdout)
        # The CLI may succeed even when the file is non-compliant.
        result["pdfa"] = ("isCompliant=\"true\"" in p.stdout.decode("utf8","replace")
                           and "isCompliant=\"false\"" not in p.stdout.decode("utf8","replace")
                           and p.returncode == 0)
    return result

def compare(a, b, passive=False):
    if a["status"]!="ok" or b["status"]!="ok":
        return {"status":"compile-failure"}
    keys = ["text_sha256", "pages", "institutional"]
    if not passive:
        keys += ["editorial", "markers"]
    if "raster" in a and "raster" in b: keys.append("raster")
    differences = [k for k in keys if a.get(k)!=b.get(k)]
    return {"status":"difference" if differences else "match", "differences":differences}

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--coppetex", type=pathlib.Path, required=True, help="Local CoppeTeX checkout at pinned revision")
    ap.add_argument("--output", type=pathlib.Path, required=True, help="New output directory outside the upstream checkout")
    ap.add_argument("--engine", choices=[*ENGINES,"both"], default="both")
    ap.add_argument("--profile", choices=["smoke","full"], default="smoke")
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--raster", action="store_true")
    ap.add_argument("--verapdf", action="store_true")
    ap.add_argument("--allow-other-revision", action="store_true")
    ap.add_argument("--list", action="store_true")
    args=ap.parse_args()
    engines=list(ENGINES) if args.engine=="both" else [args.engine]
    modes=MODES if args.profile=="full" else ["editing","publish"]
    positions=["early","late"] if args.profile=="full" else ["late"]
    configurations=list(itertools.product(engines,modes,positions,[False,True]))
    if args.list:
        for e in engines: print(e,"control")
        for e,m,p,a in configurations: print(e,m or "default",p,"annotated" if a else "passive","baseline+candidate")
        return
    upstream=args.coppetex.resolve()
    output=args.output.resolve()
    if output==upstream or upstream in output.parents:
        ap.error("Output must be outside CoppeTeX checkout")
    for tool in ["git","latexmk","biber","makeindex","pdftotext",*engines]+(["pdftoppm"] if args.raster else [])+(["verapdf"] if args.verapdf else []):
        if not shutil.which(tool): ap.error("Missing required tool: "+tool)
    revision=invoke(["git","rev-parse","HEAD"],upstream,30).stdout.decode().strip()
    if revision!=PIN and not args.allow_other_revision: ap.error("CoppeTeX checkout is not at "+PIN)
    # No modifications to upstream, including no checkout or cleanup.
    dirty=invoke(["git","status","--porcelain","--untracked-files=no"],upstream,30)
    if dirty.returncode or dirty.stdout.strip(): ap.error("Use a clean CoppeTeX checkout")
    dist=upstream/"dist-coppe"
    source=(dist/"coppe-max-exemplo.tex").read_text(encoding="utf8")
    output.mkdir(parents=True, exist_ok=False)
    results={"revision":revision,"source_sha256":digest(source.encode()),"cases":[]}
    def record(row):
        results["cases"].append(row)
        (output/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
        print(row["id"],row.get("comparison",{}).get("status",row.get("status")),flush=True)
    controls={}
    for engine in engines:
        control=compile_case(dist,source,output/(engine+"-control"),engine,None,args.timeout,args.raster,args.verapdf)
        controls[engine]=control
        record({"id":engine+"-control",**control})
    # A failing unchanged upstream document cannot establish package regressions.
    # Keep the original logs and stop before producing misleading variant failures.
    if any(c["status"] != "ok" for c in controls.values()):
        results["status"] = "blocked"
        results["reason"] = "Unchanged CoppeTeX control failed; candidate integration was not evaluated."
        results["review_required"] = [e+"-control" for e,c in controls.items() if c["status"] != "ok"]
        (output/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
        print(results["reason"],flush=True)
        return 2
    for engine,mode,position,annotated in configurations:
        name="-".join([engine,mode or "default",position,"annotated" if annotated else "passive"])
        modified=variant(source,mode,position,annotated)
        variants={}
        for label,sty in [("baseline",HERE.parent/"baseline"/"coop-writing.sty"),("candidate",ROOT/"coop-writing.sty")]:
            variants[label]=compile_case(dist,modified,output/(name+"-"+label),engine,sty,args.timeout,args.raster,args.verapdf)
        comparison=compare(variants["baseline"],variants["candidate"])
        control_comparison=None if annotated else compare(controls[engine],variants["candidate"],passive=True)
        record({"id":name,**variants,"comparison":comparison,"control_comparison":control_comparison})
    failures=[]
    for row in results["cases"]:
        if "comparison" in row:
            if row["comparison"]["status"]!="match" or (row["control_comparison"] and row["control_comparison"]["status"]!="match"): failures.append(row["id"])
            if args.verapdf and not all(row[v].get("pdfa",False) for v in ["baseline","candidate"]): failures.append(row["id"]+"-pdfa")
        elif row["status"]!="ok" or (args.verapdf and not row.get("pdfa",False)): failures.append(row["id"])
    results["review_required"]=failures
    (output/"results.json").write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding="utf8")
    return 1 if failures else 0

if __name__=="__main__":
    sys.exit(main())
