
# Version 2.0: implementation complete, alpha validation pending

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

## Frozen scope delivered

The identified lifecycle, operation registry, localized presentation and aliases, dynamic Babel/Polyglossia integration, deferred state, replies/tasks/metadata, filtered reports, submission verification, explicit CSV export and contributor lists are implemented. The complete current documentation and examples are maintained in the canonical DTX and extracted locally.

## Current release gates

- Implementation: delivered on `development/2.0`.
- Focused validation: 60 implementation checks recorded; later documentation checks have their own build records.
- Documentation: full user and implementation manual, bilingual references/examples and supporting documents generated from the DTX.
- Alpha: intended for user testing; no stable-release equivalence claim.
- Historical stable/CTAN directories: preserved.

## Next regression work

Run and investigate the broader baseline matrix; do not treat candidate differences as automatically acceptable. Validate standard, KOMA-Script, memoir and publisher classes; external read-only CoppeTeX; package orders and real bibliography rendering; moving arguments and complex markup; minimum-kernel compatibility; mixed-mode precedence; nofiles and removed decisions; optional aliases and scoped declarations; PDF and auxiliary-file privacy. Extend tests around any defect found without expanding the frozen feature scope.

## Known alpha limits

Formatted annotation bodies, including struck-through comments, may fail when converted to editorial PDF bookmarks; select `nopdfbookmarks` for these documents until the regression phase addresses PDF-string handling. The historical `rascunho` name aliases only the opening command; use the complete `cwdraft` environment. Strict submission checking does not track historical annotations without identifiers. These limits are documented explicitly rather than presented as validated behavior.

## Reproducibility

Regenerate with `lualatex coop-writing.ins`, verify with `python tools/build-docs.py --check-generated`, build with `python tools/build-docs.py`, and run the focused/compatibility checks documented in `tests/v2/README.md`. No GitHub Actions workflow is required. Do not merge main, modify CoppeTeX or publish to CTAN as part of alpha validation.
