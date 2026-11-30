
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
python tests/v2/options.py --output cw-test-runs/options
python tests/v2/manual.py --output cw-test-runs/manual-examples
python tests/v2/extended.py --output cw-test-runs/extended
python tests/v2/paired.py --output cw-test-runs/paired
python tests/v2/lists.py --output cw-test-runs/lists
python tests/v2/operations.py --output cw-test-runs/operations
python tests/v2/nested_blocks.py --output cw-test-runs/nested-blocks
```

The candidate-only standard profile checks the 1,212 existing characterization configurations, with output contracts and no-package transparency controls. Missing classes/packages are reported as skips or compilation failures, not passes. Baseline characterization remains separate because intentional v2 changes make exact v1.9.1 equivalence inappropriate. The defect suite reproduces formatted bookmarks, draft aliases, scoped aliases, duplicate recovery and calendar boundaries. It requires PyMuPDF (`fitz`) to inspect actual bookmark titles. Use `--integration hyperref` or `--class-name abntex2` with the candidate runner to repeat an affected subset or retry a class after installing its dependency.

## Exhaustive policy and tutorial checks

`options.py` extracts the actual option-processing section from the generated style. It executes all 32,768 canonical sets plus 40 explicit loading-option cases in forward and reverse order, comparing the resulting Boolean state with the documented precedence contract. It isolates each execution and resets the kernel option list and package-end hook as the real package loader does. These 65,616 policy executions do not load the full package or render separate manuscript PDFs; they complement the 1,212 standard rendering configurations.

`manual.py` reads the marked complete verbatim examples directly from the DTX, then compiles them with all three engines and checks their resulting entity states. It also compiles the extension example and checks all 34 source/destination state pairs per engine, including replies that preserve state. The transition-contract fixture uses clean rendering to avoid creating dozens of irrelevant margin floats; the tutorial examples retain their documented modes.

The PDF-text analyzer removes only synthetic contributor margin labels and line-end hyphenation when recognizing API sentinel words. This prevents genuine manuscript text from being misclassified when PDF extraction interleaves margin marks with a broken word; transparency comparisons retain the original extraction.

`nested_blocks.py` checks comments inside blocks, the block-family cross-product, same-name nesting and three-level replacements in the three engines and four modes. It verifies selected PDF text, contributor ownership, operation states, list records and export suppression. Inner operations are processed only when the enclosing passage is selected.

## Baseline characterization

```sh
python tests/v2/run.py --profile quick
python tests/v2/run.py --profile smoke --list
```

The pinned baseline is v1.9.1 at `f492a99dd7e8e0f651e45ec58cfabf444f1611b5`; the candidate is the root style. `quick` samples engines, modes, transparency and package orders. `standard` broadens single/pair feature combinations, classes, aliases and package orders. `exhaustive` enumerates subsets of the four canonical modes and eleven feature flags on pdfLaTeX/book; it does not represent every possible package/engine/class permutation. Reserve that expensive matrix for the regression phase.

Use `--list`, `--limit`, `--offset`, `--jobs`, `--timeout`, `--time-budget` and `--log-dir` to inspect, batch and bound runs. Nonexhaustive profiles default to a 120-second scheduling budget checked between batches; active work can exceed it. Exit 2 denotes incomplete work without detected findings; exit 1 denotes findings, even in an incomplete run. Missing packages/classes/engines are not passes. Differences in extracted text, auxiliary files, warnings or page count require interpretation and are not pixel-level validation.

Each run writes metadata, snapshots, results and compressed logs below a unique `cw-test-runs/` directory. Preserve these records locally and do not commit sensitive editorial outputs. The separate [CoppeTeX suite](coppetex/README.md) reads an external checkout without changing its sources.

## Auxiliary-list regression

`lists.py` compares the candidate with alpha.2 at commit `0acb7d70a43d1c8f8ac7b9cb162d6664e61ca5c9`, using three engines, article/book/memoir/KOMA-Script, both hyperref orders, no hyperref, and lists before or after the body. It compares PDF text, page count, hyperlink rectangles/targets, entry page/destination traces and ordinary TOC/figure/table files. Delayed floats check shipout page resolution. Separate cases cover repeated lists, removed entries, nofiles, stale dedicated files, clean modes, removing the package, standalone chapter-auxiliary reads, includeonly updates/omissions and latexmk convergence without custom rules.

`operations.py` checks the contributor/descriptor cross-product, late registration, translated aliases, nested contributor-context restoration, collision cancellation and scoped declarations in all three engines and four modes. The manual includes a complete XYZ extension example and TikZ diagrams beside the documented implementation. Proposed future simplifications are explicitly separated from implemented invariants.

The package no longer creates or reads `.aaa`, `.ccc` or `.ccr`. Main/chapter `.aux` files carry the previous-run list snapshot, including editorial text. Old dedicated files are left untouched; their ignore patterns and cleanup rules remain useful for existing workspaces. After upgrading, do a full build before using includeonly. No MakeIndex/Biber rule changes or new latexmk dependencies are needed.

## Extended release checks and explicit boundaries

`extended.py` runs actual Biber/biblatex and BibTeX/natbib bibliography processing in both package orders, three engines and four modes, and exercises IEEEtran, elsarticle, REVTeX and acmart. Elsarticle selects Latin Modern explicitly. REVTeX processes its bibliography so the class can print its collected editorial footnotes. The synthetic bibliography records are deterministic test data, not scholarly references. Missing processors, fonts or class dependencies fail their cases rather than silently passing.

The same runner tests supported complex selections, ordinary cross-references, and heading/caption structures with editorial commands kept in body text. It checks that the document's soul command registry is unchanged. Minimum-format tests assert the actual latexrelease date 2020/10/01, with contemporary installed expl3 and dependencies; this is not an original 2020-distribution test. Privacy cases inspect clean PDF objects/streams, metadata, bookmarks and auxiliary files in fresh directories. They also verify that clean compilation intentionally retains preexisting CSV/list files, so a fresh output directory remains necessary for anonymous handoff.

`paired.py` extracts every LaTeX teaching block from the canonical manual and supplies only its stated document prerequisites. It compiles the fragments and complete examples in all three engines, verifies selected visible text and CSV contracts, and expects the documented strict-submission example to fail. Every verbatim lesson has a following Result paragraph. Shell-command blocks are audited separately and exercised by extraction/documentation builds. The test corpus must be updated deliberately when teaching blocks change.

The unchanged CoppeTeX controls remain blocked by the upstream logo error. Keep that separate from candidate regression. No universal moving-argument, arbitrary-package or original historical-distribution claim is made, and no GitHub Actions workflow or frozen-scope feature expansion is needed.
