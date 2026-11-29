
# coop-writing v2.0.0-rc.1

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

LaTeX support for collaborative writing and editorial tracking. Identified comments, suggestions and tasks remain in the source, while `editing`, `submit`, `publish` and `acceptingpublish` select their presentation.

## Start here

```latex
\usepackage[editing]{coop-writing}
\cwnamedef{alice}{red}{Alice Smith}
\cwnamedef{bob}{blue}{Bob Jones}
% In the document:
\alicer[Selected text]{Check the evidence.}{claim01}
\aliceswapr{old wording}{new wording}{change01}
\bobaccept{change01}
\alicetaskr{Update the analysis.}{task01}
\cwset{task01}{priority=high,assignee=bob,due=2026-12-15}
\cwreport[kind=task]
```

## Documentation and unique source

[coop-writing.dtx](coop-writing.dtx) is the unique editable source for the implementation and current documentation. The [complete manual](coop-writing.pdf) includes the command reference and literate implementation. The following files are generated from the DTX and must not be edited directly:

- [English quick reference](quickref-en-us.pdf) and [source](quickref-en-us.tex).
- [Referência rápida em português](quickref-pt-br.pdf) e [fonte](quickref-pt-br.tex).
- [English maximal example](max-example-en-us.pdf) and [source](max-example-en-us.tex).
- [Exemplo máximo em português](max-exemplo-pt-br.pdf) e [fonte](max-exemplo-pt-br.tex).
- [Release notes](new.md), [history](changes.md), [roadmap](docs/v2-roadmap.md), and [testing guide](tests/v2/README.md).

## Installation and generation

Place `coop-writing.sty` beside the document to test this release candidate. A TeX distribution may supply an earlier stable release. To re-extract every current generated file:

```sh
lualatex -interaction=nonstopmode -halt-on-error coop-writing.ins
python tools/build-docs.py
python tools/build-docs.py --check-generated
```

The default build uses LuaLaTeX, `biblatex`/Biber and MakeIndex. Explicit `--bibtex` selects biblatex's BibTeX backend when Biber is unavailable; the build record identifies that substitution.

## Important contracts

States and metadata use canonical English identifiers. `deferred` remains pending and retains the original suggestion text in all three clean modes. `owner` is the creator prefix; `assignee` identifies assignment. `\cwstrictsubmission` checks identified entities in `submit`, without inferring resolution of historical unnumbered comments. Traditional numbered lists persist in normal main/chapter `.aux` files; no `.aaa`, `.ccc` or `.ccr` files are created or read. Old dedicated files remain untouched. Rebuild all chapters once after upgrading before using `\includeonly`. Export requires `\cwenableexport` and `\cwexport`, is suppressed in clean modes and does not delete files from previous compilations.

Editorial presentation follows Babel/Polyglossia dynamically. `\cwsetlanguage` selects an explicit presentation language, `\cwautolanguage` restores automatic selection and `\cwloadaliases{portuguese}` enables extra aliases without translating user data.

## Status and compatibility

This release candidate includes multi-paragraph editorial environments and a migration guide for older suggestions that use `\endgraf`. The standard regression suite passed all 1,212 rendering configurations with the block implementation. The preceding alpha.3 also exercised 65,616 option-policy executions. The expanded manual includes workflow/state diagrams and tested tutorial examples. Additional checks cover publisher classes, processed Biber/BibTeX bibliographies, clean PDF/auxiliary privacy and the minimum-format rollback with contemporary dependencies. External CoppeTeX integration is blocked by its unchanged maximal example. Evidence and limitations are recorded in `tests/v2/validation/`. The document owns `hyperref`, Babel, Polyglossia and citation packages; `tocloft` is not loaded.

Historical releases in `dist/`, `CTAN/` and `ctan-submission/` are preserved.

## Support and license

Maintainer: Geraldo Xexéo, `xexeo at cos.ufrj.br`.

[Repository](https://github.com/xexeo/coop-writing) | [Issues](https://github.com/xexeo/coop-writing/issues) | [Discussions](https://github.com/xexeo/coop-writing/discussions)

MIT License. Copyright (c) 2024-2026 Geraldo Xexéo.
