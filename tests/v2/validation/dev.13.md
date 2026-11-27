# Integrated validation: v2.0-dev.12 and v2.0-dev.13

Date: 2026-11-27. TeX Live 2025/dev/Debian, LaTeX2e 2024-11-01 patch level 2. Tests ran locally, not in GitHub Actions.

| Version | Git blob | SHA-256 |
|---|---|---|
| dev.12 | 791845a2ce501ca16a701cf561d32ec49495a22f | 696a725310dba1a6b1fa0f4c41bc5ffb0e303962239f39decf82e4b90af29025 |
| dev.13 | 5c8d64b45a1490c30b962b274684b570af47e9d8 | 625757c085e9ec0ef03e0cda1d05a155f7e233d174f8071d1c384a126836124c |

The full STY was materialized from connector content and the dev.12 Git blob was verified. The dev.13 candidate blob was tested locally before publishing.

## Results

Each version: 21 integrated API cases (7 per engine: editing/article, submit/article, publish/book, acceptingpublish/book, editing/book/hyperref after, editing/article/todonotes before and after), 2 successful compilation passes each; all 21 passed the PDF text and auxiliary-label marker assertions. The API body is based on tests/v2/api.tex, with version output and canonical cwtodo. The 27 focused cases (9 per engine) also compiled twice: color stack/highlight, ordinary footnotes, Portuguese draft alias visible/hidden, external and canonical TODOs in both loading orders, natbib in both orders, no default hyperref. Focused assertions are not equivalent to an exhaustive baseline comparison.

Initial dev.12 run: 14 compiled, 7 timed out while LuaLaTeX generated its font database before package load. Initializing luaotfload separately resolved the environmental timeout. The warm runs compiled all 21 cases.

Defect found in dev.12: natbib loaded after coop-writing rendered both citations as textual. Dev.13 rendered (Author, 2020); Author (2020). for both loading orders on all three engines. Checked both external and canonical TODO markers and the draft alias visibility in dev.13 PDFs.

Remaining: citation-missing warnings in the API fixture are expected; hyperref reports removing sout from PDF strings. No complete 1.9.1 comparison, CoppeTeX maximum example, or documentation PDF build was performed in this run. Full logs were retained locally. The release gate remains open.

## Supplemental validation

33 additional configurations compiled on all three engines: memoir, abntex2, scrbook, legacy hyperref, avoid-hyperref precedence, no bookmarks, legacy csquotes, passive dependencies, Brazilian Portuguese and English Babel translations, and local note labels. The first supplemental attempt had a test-fixture error (literal `\n` in the generated Babel documents), corrected without changing the candidate; all 33 final cases passed. Language PDF assertions passed.
