
# v2.0-alpha.3

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

Editorial lists now persist in the document's normal `.aux` files. No `.aaa`, `.ccc` or `.ccr` files are created or read. Existing list commands, counters, numbering, page references and hyperlinks are retained, with per-include auxiliary records supporting `\includeonly`. Repeated list commands consistently read the previous-run snapshot.

Old dedicated list files are left untouched and may be removed manually. Run one full build after upgrading before using `\includeonly`, so every included chapter receives the new auxiliary records. Texts of rendered editorial notes now live in `.aux`, which remains an internal build artifact and is not an anonymous deliverable. Clean modes suppress new editorial list records. CSV export remains optional and unchanged.

The documented source includes TikZ architecture diagrams, an executable XYZ operation-registration example, implemented maintenance invariants and explicitly proposed future simplifications.

This alpha retains the frozen feature scope. Validation and current limitations are recorded under `tests/v2/validation/`.
