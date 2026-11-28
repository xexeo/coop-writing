
<!-- Generated from coop-writing.dtx; edit the DTX source. -->

# CoppeTeX maximal-example integration suite

All test code belongs to coop-writing. CoppeTeX is a read-only external dependency.
Source: [dist-coppe/coppe-max-exemplo.tex at the pinned commit](https://github.com/COPPE-UFRJ/CoppeTeX/blob/e29ade8be115faa17b4b5398568c804a18f79783/dist-coppe/coppe-max-exemplo.tex).
The original example, class, style, binary logos, bibliography and latexmk configuration are taken from a clean local checkout. No upstream files are patched. No third-party source is vendored.

## Run locally

```bash
git clone https://github.com/COPPE-UFRJ/CoppeTeX.git ../CoppeTeX
git -C ../CoppeTeX checkout e29ade8be115faa17b4b5398568c804a18f79783
python tests/v2/coppetex/run.py --coppetex ../CoppeTeX --output ../cw-coppe-smoke
python tests/v2/coppetex/run.py --coppetex ../CoppeTeX --output ../cw-coppe-full --profile full --raster --verapdf
```

Requires Python 3, Git, latexmk, biber, makeindex, Poppler pdftotext, pdfLaTeX/LuaLaTeX and a complete TeX installation. Optional raster comparisons require pdftoppm; optional PDF/A validation requires veraPDF. Shell escape is enabled for the **trusted pinned example** and its own indexing pipeline. Do not use an untrusted checkout. Use a new output directory for each run. No GitHub Actions workflow is required.

## Matrix

Smoke: 2 engines, 2 modes (editing/publish), late loading, passive and annotated cases, each with baseline and candidate, plus controls = 18 builds.
Full: 2 engines, 5 modes (default, editing, submit, publish, acceptingpublish), 2 preamble load positions, passive and annotated cases, each with baseline and candidate, plus controls = 82 builds.
Each latexmk invocation performs the necessary repeated engine, biber and index runs. It uses the upstream latexmkrc rather than a simplified substitute.

Passive cases preserve the entire upstream document, adding only the package load. Compare against a no-package control and pinned coop-writing v1.9.1.
Annotated cases inject a dedicated set of annotations in the introduction and conclusion and print the three editorial lists before the bibliography. Compare against the same annotated baseline, not the unannotated control. Page shifts in annotated editing are legitimate.
The complete example exercises the institutional cover, abstract, TOC, lists, custom floats, math, bibliography, index, glossary, appendices, annexes and final page. Comparisons cover PDF layout text, page count, selected institutional auxiliary files, editorial files and marker presence. Optional raster checks compare every rendered page at 96 dpi; optional veraPDF checks conformance independently. Results and PDFs remain in the output directory.

The runner first compiles the unchanged upstream example with each selected engine. If any control fails, it records `status=blocked`, retains the original logs, exits with code 2 and does not run candidate comparisons. This separates an upstream or environment problem from package regression. At the pinned revision, both controls encounter `Package hologo Error: Unknown logo LATEX` in an uppercased section title, even without coop-writing. Upstream sources remain unchanged.

Differences, failures and intentional improvements require review. Exact auxiliary-file hashes can differ for benign reasons (for example hyperlink destinations); do not treat every difference as a confirmed defect. A match is evidence, not proof of general compatibility. The suite does not test every CoppeTeX class option or bibliography combination. Use --list to inspect cases; --engine pdflatex or --engine lualatex to restrict them. The opt-in --allow-other-revision permits testing a newer upstream version, but it still requires a clean checkout and the same insertion anchors. See issue #74.
