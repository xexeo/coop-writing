
# Version 2.0 local validation

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

## Focused implementation checks

```sh
python tests/v2/focused.py --output cw-test-runs/focused
python tests/v2/focused.py --compatibility --output cw-test-runs/compatibility
```

Use a new output directory for each run. The runner freezes the candidate bytes, uses isolated per-case directories and three compiler passes, preserves console logs and emits a JSON summary. It requires Python 3, pdfLaTeX/LuaLaTeX/XeLaTeX and `pdftotext`, plus the fixture packages. Missing engines are skips; failed compilations are failures, including missing runtime dependencies. The compatibility profile uses existing fixtures and package-order probes; its deliberately missing citation tests loading rather than bibliography correctness.

`validation/dev.25.json` records the 43 lifecycle/service checks and 17 compatibility checks actually passed during implementation. Read its limits: LuaLaTeX used OT1 fallback without luaotfload, Portuguese language tests did not cover hyphenation, and the exact minimum kernel and external CoppeTeX were not validated.

## Documentation checks

```sh
python tools/build-docs.py --check-generated
python tools/build-docs.py
```

The DTX is the unique source for current documentation and generated examples. The default builder requires LuaLaTeX, Biber and MakeIndex. `--bibtex` explicitly selects biblatex's alternate backend and records it; never describe that execution as a Biber run. The build record stores package/source hashes, commands and failures. Generated PDFs alone are not proof of a clean source-generation check.

## Regression and defect reproductions

```sh
python tests/v2/regression.py --profile standard --jobs 8 --output cw-test-runs/regression
python tests/v2/defects.py --output cw-test-runs/defects
```

The candidate-only standard profile checks the 1,212 existing characterization configurations, with output contracts and no-package transparency controls. Missing classes/packages are reported as skips or compilation failures, not passes. Baseline characterization remains separate because intentional v2 changes make exact v1.9.1 equivalence inappropriate. The defect suite reproduces formatted bookmarks, draft aliases, scoped aliases, duplicate recovery and calendar boundaries. It requires PyMuPDF (`fitz`) to inspect actual bookmark titles. Use `--integration hyperref` or `--class-name abntex2` with the candidate runner to repeat an affected subset or retry a class after installing its dependency.

## Baseline characterization

```sh
python tests/v2/run.py --profile quick
python tests/v2/run.py --profile smoke --list
```

The pinned baseline is v1.9.1 at `f492a99dd7e8e0f651e45ec58cfabf444f1611b5`; the candidate is the root style. `quick` samples engines, modes, transparency and package orders. `standard` broadens single/pair feature combinations, classes, aliases and package orders. `exhaustive` enumerates subsets of the four canonical modes and eleven feature flags on pdfLaTeX/book; it does not represent every possible package/engine/class permutation. Reserve that expensive matrix for the regression phase.

Use `--list`, `--limit`, `--offset`, `--jobs`, `--timeout`, `--time-budget` and `--log-dir` to inspect, batch and bound runs. Nonexhaustive profiles default to a 120-second scheduling budget checked between batches; active work can exceed it. Exit 2 denotes incomplete work without detected findings; exit 1 denotes findings, even in an incomplete run. Missing packages/classes/engines are not passes. Differences in extracted text, auxiliary files, warnings or page count require interpretation and are not pixel-level validation.

Each run writes metadata, snapshots, results and compressed logs below a unique `cw-test-runs/` directory. Preserve these records locally and do not commit sensitive editorial outputs. The separate [CoppeTeX suite](coppetex/README.md) reads an external checkout without changing its sources.

## Remaining validation

Test real BibLaTeX/Biber databases, current OpenType LuaLaTeX, minimum-kernel behavior, complex selections/moving arguments, full class interoperability, decision-cache changes/removal, clean-mode PDF/auxiliary privacy and alias collisions. Fix discovered defects locally; do not add workflows or expand the frozen feature scope.
