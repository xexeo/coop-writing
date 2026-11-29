
# Version 2.0: implementation complete, alpha regression delivered

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

## Frozen scope delivered

The identified lifecycle, operation registry, localized presentation and aliases, dynamic Babel/Polyglossia integration, deferred state, replies/tasks/metadata, filtered reports, submission verification, explicit CSV export and contributor lists are implemented. The complete current documentation and examples are maintained in the canonical DTX and extracted locally. Traditional numbered lists persist in normal main/chapter auxiliary files, without dedicated aaa/ccc/ccr streams.

## Current release gates

- Implementation: delivered on `development/2.0`; alpha.3 consolidates traditional lists in normal auxiliary files with no dedicated list streams.
- Validation: 1,212 standard configurations, 94 focused checks and 65,616 option-policy executions passed on alpha.3; documentation has separate Biber build records.
- Documentation: full user and implementation manual, bilingual references/examples and supporting documents generated from the DTX.
- Alpha: intended for user testing; no stable-release equivalence claim.
- Historical stable/CTAN directories: preserved.

## Completed release validation

Alpha.3 adds 84 list-persistence regression cases, including 72 direct comparisons with alpha.2 for text, pages and hyperlinks. The additional cases cover partial builds, lifecycle changes and automatic latexmk convergence without custom rules.

The extended suite exercises IEEEtran, elsarticle (with explicit Latin Modern fonts), REVTeX (including its bibliography-backed footnotes) and acmart with the three engines and four modes. Real Biber/biblatex and BibTeX/natbib pipelines run in both package orders and all modes. Separate checks inspect clean PDF streams/objects, bookmarks, metadata and auxiliary files, including deliberately retained stale list/export files. The minimum-format checks apply latexrelease at 2020/10/01 with contemporary dependencies. All LaTeX command lessons are extracted from the DTX and compiled with their documented prerequisites; command-line lessons are validated by the generation/build workflow.

## External blocker and scope boundaries

The unchanged pinned CoppeTeX maximal example still fails in both no-package controls with `Unknown logo LATEX`; candidate integration cannot be inferred from those failures. Upstream sources remain untouched. Format rollback is not a test of an original 2020 dependency stack. Editorial commands belong in body text beside headings/captions, rather than in repeatedly evaluated moving arguments. Arbitrary TeX input and a separate rendered PDF for every possible option/package combination are not promised. These are explicit boundaries, not undisclosed release tasks.

## Known alpha limits

Common strike-through and highlight wrappers are stripped safely from editorial bookmarks. Custom formatting can still need PDF-string definitions or `nopdfbookmarks`. The complete `rascunho` draft environment is now tested in all principal modes. Strict submission checking does not track historical annotations without identifiers. These limits are documented explicitly rather than presented as validated behavior.

## Reproducibility

Regenerate with `lualatex coop-writing.ins`, verify with `python tools/build-docs.py --check-generated`, build with `python tools/build-docs.py`, and run the focused/compatibility checks documented in `tests/v2/README.md`. No GitHub Actions workflow is required. Do not merge main, modify CoppeTeX or publish to CTAN as part of alpha validation.
