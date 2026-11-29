
# coop-writing v2.0.0-rc.1

<!-- Generated from coop-writing.dtx; edit the DTX source. -->

Pacote LaTeX para escrita colaborativa e acompanhamento editorial. Comentários, sugestões e tarefas identificados permanecem no fonte, enquanto os modos `editing`, `submit`, `publish` e `acceptingpublish` controlam sua apresentação.

## Começar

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

## Documentação e fonte única

O arquivo [coop-writing.dtx](coop-writing.dtx) é a única fonte editável da implementação e da documentação corrente. O [manual completo](coop-writing.pdf) inclui a referência de comandos e a documentação literária da implementação. Os arquivos abaixo são gerados pelo DTX e não devem ser editados diretamente:

- [English quick reference](quickref-en-us.pdf) and [source](quickref-en-us.tex).
- [Referência rápida em português](quickref-pt-br.pdf) e [fonte](quickref-pt-br.tex).
- [English maximal example](max-example-en-us.pdf) and [source](max-example-en-us.tex).
- [Exemplo máximo em português](max-exemplo-pt-br.pdf) e [fonte](max-exemplo-pt-br.tex).
- [Release notes](new.md), [history](changes.md), [roadmap](docs/v2-roadmap.md), and [testing guide](tests/v2/README.md).

## Instalação e geração

Coloque `coop-writing.sty` junto ao documento para testar esta versão candidata. A versão instalada pela distribuição TeX pode ser uma release estável anterior. Para extrair novamente todos os arquivos correntes:

```sh
lualatex -interaction=nonstopmode -halt-on-error coop-writing.ins
python tools/build-docs.py
python tools/build-docs.py --check-generated
```

O build padrão usa LuaLaTeX, `biblatex`/Biber e MakeIndex. O modo explícito `--bibtex` usa o backend BibTeX do `biblatex` quando Biber não está disponível; essa substituição fica registrada no resultado do build.

## Contratos importantes

Os estados e metadados usam identificadores canônicos em inglês. `deferred` permanece pendente e conserva o texto original de sugestões nos três modos limpos. `owner` identifica o criador pelo prefixo; `assignee` identifica a atribuição. `\cwstrictsubmission` verifica entidades identificadas no modo `submit`, sem inferir resolução de comentários históricos sem ID. As listas numeradas usam os arquivos `.aux` normais do documento e dos capítulos; não criam nem leem `.aaa`, `.ccc` ou `.ccr`. Arquivos antigos permanecem intactos. Após atualizar, recompile todos os capítulos antes de usar `\includeonly`. A exportação requer `\cwenableexport` e `\cwexport`, é suprimida nos modos limpos e não apaga arquivos de compilações anteriores.

A seleção editorial acompanha Babel/Polyglossia dinamicamente. `\cwsetlanguage` força um idioma de apresentação, `\cwautolanguage` restaura a seleção automática e `\cwloadaliases{portuguese}` ativa aliases adicionais sem traduzir os dados dos usuários.

## Estado e compatibilidade

Esta versão candidata inclui ambientes editoriais de vários parágrafos e um guia para migrar sugestões antigas que usam `\endgraf`. A matriz de regressão passou nas 1.212 configurações de compilação com a implementação dos blocos. A alpha.3 anterior também passou por 65.616 execuções da política de opções. O manual ampliado inclui diagramas de fluxo e estados e exemplos tutoriais testados. A validação adicional cobre classes de editoras, bibliografias processadas por Biber/BibTeX, privacidade dos PDFs e arquivos auxiliares e rollback do formato mínimo com dependências atuais. A integração externa com CoppeTeX está bloqueada pelo exemplo máximo original desse projeto. As evidências e limitações estão em `tests/v2/validation/`. `hyperref`, Babel, Polyglossia e os pacotes de citação pertencem ao documento; `tocloft` não é carregado.

Historical releases in `dist/`, `CTAN/` and `ctan-submission/` are preserved.

## Support and license

Maintainer: Geraldo Xexéo, `xexeo at cos.ufrj.br`.

[Repository](https://github.com/xexeo/coop-writing) | [Issues](https://github.com/xexeo/coop-writing/issues) | [Discussions](https://github.com/xexeo/coop-writing/discussions)

MIT License. Copyright (c) 2024-2026 Geraldo Xexéo.
