
# v2.0-alpha.1

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

The frozen 2.0 editorial workflow is implemented and documented for alpha testing. This is not a stable or CTAN release.

- Track comments, insertions/removals/replacements and tasks by unique ID; resolve, reopen, accept, reject or defer valid entity types.
- Attach replies and metadata, including validated priorities and calendar dates; distinguish canonical creators from assignees.
- Use generic and contributor-specific filtered lists and reports with matching totals/detail rows.
- Check submission readiness, including recovered structured-data errors, and opt into strict errors in submission mode.
- Generate every contributor operation from a declarative suffix/signature/body descriptor; preserve historical signatures and check collisions before family installation.
- Follow Babel/Polyglossia language changes dynamically, with scoped overrides, English fallback and optional Portuguese command aliases.
- Export explicit metadata-only CSV snapshots, with separately enabled source text, quoted fields, token-safe serialization and clean-mode suppression.
- Use a local color stack and explicit dependency opt-ins; `tocloft` is absent and the document owns `hyperref` by default.
- Localize the generic tracked task heading through the existing label registry.
- Maintain the complete manual, literate implementation, bilingual quick references, maximal examples, READMEs, history, roadmap, testing guide, bibliography and build script in the unique DTX source.

Deferred suggestions retain their original passage even in `acceptingpublish`. Individual acceptance/rejection overrides the global undecided-suggestion policy. Auxiliary rendering can need reruns when a decision changes or is removed.

The implementation phase recorded 60 focused checks. Exhaustive regression, exact minimum-kernel validation, complex moving arguments and external CoppeTeX integration remain future validation work. Read `tests/v2/validation/` for environmental limits and actual evidence.
