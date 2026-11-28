
# Version 2.0: implementation complete, alpha validation pending

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

## Frozen scope delivered

The identified lifecycle, operation registry, localized presentation and aliases, dynamic Babel/Polyglossia integration, deferred state, replies/tasks/metadata, filtered reports, submission verification, explicit CSV export and contributor lists are implemented. The complete current documentation and examples are maintained in the canonical DTX and extracted locally.

## Current release gates

- Implementation: delivered on `development/2.0`.
- Validation: 1,212 standard configurations, 94 focused checks and 65,616 option-policy executions passed on alpha.2; documentation has separate Biber build records.
- Documentation: full user and implementation manual, bilingual references/examples and supporting documents generated from the DTX.
- Alpha: intended for user testing; no stable-release equivalence claim.
- Historical stable/CTAN directories: preserved.

## Next regression work

Investigate the unchanged pinned CoppeTeX maximal-example failure before interpreting package integration. Validate exact minimum-kernel compatibility, additional complex markup and moving arguments, wider publisher classes, and PDF/auxiliary privacy scenarios. The standard matrix, exhaustive Boolean option policy and native LuaLaTeX/Biber documentation build have passed; a separate rendered PDF for every canonical option set remains unverified. Extend tests around defects without expanding the frozen feature scope.

## Known alpha limits

Common strike-through and highlight wrappers are stripped safely from editorial bookmarks. Custom formatting can still need PDF-string definitions or `nopdfbookmarks`. The complete `rascunho` draft environment is now tested in all principal modes. Strict submission checking does not track historical annotations without identifiers. These limits are documented explicitly rather than presented as validated behavior.

## Reproducibility

Regenerate with `lualatex coop-writing.ins`, verify with `python tools/build-docs.py --check-generated`, build with `python tools/build-docs.py`, and run the focused/compatibility checks documented in `tests/v2/README.md`. No GitHub Actions workflow is required. Do not merge main, modify CoppeTeX or publish to CTAN as part of alpha validation.
