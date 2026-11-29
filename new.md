
# v2.0.0-rc.1

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

Multi-paragraph blocks support editorial comments, insertions, removals and replacements. Tracked variants share the same identifiers and decisions as the inline commands. Section 16 of the manual explains how to migrate an inline suggestion that uses `\endgraf` to blocks with blank lines between paragraphs.

This release candidate keeps the existing limitations for citations in inline editorial markup. Citations in inline comments may trigger a Hyperref PDF-string warning when the package creates editorial bookmarks. Citations in highlighted or struck text can also encounter restrictions in the markup packages. See the manual for the block interfaces.

Editorial lists now persist in the document's normal `.aux` files. No `.aaa`, `.ccc` or `.ccr` files are created or read. Existing list commands, counters, numbering, page references and hyperlinks are retained, with per-include auxiliary records supporting `\includeonly`. Repeated list commands consistently read the previous-run snapshot.

Old dedicated list files are left untouched and may be removed manually. Run one full build after upgrading before using `\includeonly`, so every included chapter receives the new auxiliary records. Texts of rendered editorial notes now live in `.aux`, which remains an internal build artifact and is not an anonymous deliverable. Clean modes suppress new editorial list records. CSV export remains optional and unchanged.

The documented source includes TikZ architecture diagrams, an executable XYZ operation-registration example, implemented maintenance invariants and explicitly proposed future simplifications.

Validation and current limitations are recorded under `tests/v2/validation/`.
