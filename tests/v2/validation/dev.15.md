# Local validation: v2.0-dev.15

Date: 2026-11-27/28 (UTC). Candidate Git blob: 4f552a2ef047e341c562e7532f090651925866a7.
SHA-256: 0163ebab4fe230abcc0fb7e9fbae6d6bf3f5b4caf03d6fbfd935773aa891491c.

Environment: TeX Live 2025/dev/Debian; pdfTeX 1.40.26, LuaHBTeX 1.18.0, XeTeX 0.999996.
No GitHub Actions were used.

- Integrated suite: 21/21 configurations compiled twice, using article/book and editing, submit, publish, acceptingpublish, late hyperref, and both todonotes loading orders. These are compilation checks, not a full baseline comparison.
- Localization suite: 15/15 configurations compiled twice and passed TeX-level and extracted-PDF assertions. Five fixtures on each engine cover French aliases before and after author declarations, repeated activation, English fallback, locally scoped text selection, all six expanded Portuguese author aliases, submission suppression, atomic command-family collision rejection, and rejection of invalid translation declarations or alias changes after activation.
- Total: 36 successful configurations, 72 successful compiler passes, excluding exploratory runs.

An initial implementation attempted to translate the internal TODO author name and failed portable-name validation. This was corrected before the tested candidate. The published STY is checked against the exact candidate Git blob.

Remaining validation: DocStrip regeneration and byte comparison, manual PDF build, minimum LaTeX kernel, complete 1.9.1 regression, and CoppeTeX maximum example. This is a development snapshot, not a release candidate.
