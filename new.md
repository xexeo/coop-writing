
# v2.0-alpha.2

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

Regression update to alpha.1. The frozen feature scope is unchanged.

- Preserve the surrounding paragraph when inserting inline editorial footnotes.
- Strip common strike-through/highlight wrappers from editorial PDF bookmarks without changing visible annotation bodies or document-owned hyperref settings.
- Install a complete `rascunho` draft environment, including its closing command and clean-mode suppression.
- Keep alias activation scoped with its generated commands, preventing dangling aliases after local operation declarations end.
- Reject dates with year `0000`, in addition to existing month/day/leap-year checks.
- Reject duplicate identified declarations atomically even after error recovery: preserve the original creator, kind, source text and metadata.
- Add targeted reproductions and a broader candidate compilation/output-contract runner.
- Expand the manual into a guided narrative with paired verbatim/result lessons, four workflow/state diagrams and executable tutorial/state-contract checks.
- Preserve document-owned soul configuration while supporting ordinary references inside highlighted selections; explicitly select the presentation language in the French alias lesson.
- Add processed bibliography, publisher-class, minimum-format rollback and PDF/auxiliary privacy checks, plus compilation of every LaTeX teaching example.
- Validate native LuaLaTeX/Biber documentation, all 1,212 standard configurations and 65,616 option-policy cases; distinguish upstream CoppeTeX control failure from candidate regression.

The DTX remains the unique source for runtime implementation and current documentation. Exact run results, unavailable dependencies and remaining limits are recorded under `tests/v2/validation/`. No stable-release or exhaustive-regression claim is made.
