# v2 characterization suite

Run from repository root: `python tests/v2/run.py --profile smoke`. Use `--profile standard` for all single and pairwise feature options, mode subsets (forward/reverse), language aliases, class/engine combinations and package-order cases. Use `--profile exhaustive` for every subset of the four canonical mode flags crossed with every subset of the eleven canonical feature/options flags on pdfLaTeX/book (32,768 raw combinations, some already present in standard). This does not claim every possible package permutation or cross-product with every engine/class; those are sampled separately.

Use `--list` to inspect cases without compiling, `--limit 10 --offset 0` for batches, `--jobs 4` for local parallelism, `--output results.jsonl` for an additional JSONL copy (the file must not already exist). Python 3, TeX engines, kpsewhich and pdftotext recommended. Missing engines/classes/packages are skips, not passes. Each variant gets a fresh isolated directory and three passes. The pinned baseline is the exact v1.9.1 STY from commit f492a99dd7e8e0f651e45ec58cfabf444f1611b5. The candidate is the root STY, so no stale installed package can override it. Compare extracted PDF layout text, auxiliary lists/bookmarks, mode state, warnings and page counts; transparent fixtures also compare a no-package control. A match is not a pixel-level proof. Baseline failures, improvements and differences require review; the runner returns nonzero for unresolved findings. The suite is not a full visual or PDF/A verifier.

Known risks to characterize, not automatically accept: direct notes in publish/submit, automatic hyperref, todo collision, citation load order, color leakage, mixed-mode precedence, legacy memoir list formats. The API fixture uses missing citations deliberately to compare fallback behavior; it does not test bibliography rendering with a real database. CoppeTeX requires its external class and separate interoperability tests (see issue #71). No CI workflow is added. Do not publish or merge until the test results are reviewed.

## Full CoppeTeX integration

See [the maximal-example suite](coppetex/README.md), issue #74. CoppeTeX is strictly read-only; all generated fixtures and outputs live outside its checkout.

## Reproducible run records

Every test execution creates a unique UTC-timestamped directory under `cw-test-runs/` (override with `--log-dir`). The runner prints the baseline and candidate versions, SHA-256 hashes, Git commit, profile, and log directory before compiling. It freezes both packages and all test fixtures in `snapshot/`; compilation uses these copies rather than the live working tree. `metadata.json` records the environment, arguments, Git status, and snapshot hashes. `run.log` records progress, `results.jsonl` records completed comparisons, and `summary.json` records counts and completion status. Compressed compiler console output and TeX logs are stored by case, variant, and pass in `logs/`. A graceful interruption preserves the completed results; abrupt termination may prevent the final summary from being written. Large matrices may require substantial disk space. Do not commit generated run records.

### Registros de execução (PT-BR)

Cada execução cria um diretório exclusivo em `cw-test-runs/`, com identificação temporal em UTC. O programa informa as versões, os hashes SHA-256, o commit e o perfil utilizado. As cópias dos pacotes e dos documentos de teste ficam em `snapshot/`, isoladas de alterações posteriores. Os arquivos `metadata.json`, `run.log`, `results.jsonl` e `summary.json` registram o ambiente, o progresso, os resultados individuais e o resumo. Os logs dos compiladores são armazenados em formato GZIP. Use `--log-dir` para escolher outro diretório. Uma interrupção abrupta pode impedir a gravação do resumo final. Não inclua os resultados gerados no Git.

## Development 2.0-dev.4

The conditional file commands now share an internal dispatcher. Historical selection precedence is unchanged: editing, then publishing (including acceptingpublish), then submission, then no inclusion. Run the API matrix to compare the selected file markers with v1.9.1. This refactoring does not change the historical visibility or color policies.

Os comandos de inclusão condicional compartilham um despachante interno. A precedência histórica permanece: edição, publicação (inclusive com aceite), submissão e, por fim, nenhuma inclusão. A matriz de testes deve confirmar a equivalência dos marcadores de arquivos com a versão 1.9.1.

### Development 2.0-dev.5

`csquotes` is no longer loaded by default. Existing documents should declare it explicitly or use the new compatibility option `cwloadcsquotes`. The new option is candidate-only and must not be passed to the 1.9.1 baseline. Test both loading orders explicitly and check that the option restores package availability.

O pacote `csquotes` não é mais carregado por padrão. Declare-o explicitamente ou use a opção de compatibilidade `cwloadcsquotes`. A opção é exclusiva da versão candidata e não deve ser enviada à baseline 1.9.1.

### Development 2.0-dev.6

The draft environment uses the native LaTeX document-environment interface and requires a kernel dated 2020/10/01 or later. The hidden form preserves the legacy trailing-space suppression. A local isolated-component experiment on pdfLaTeX, LuaLaTeX and XeLaTeX compared visible and hidden drafts (six comparisons, twelve compilations); all matched extracted PDF text after restoring `\ignorespacesafterend`. Full-package regression remains pending. `mdframed` may still load `environ` transitively.

O ambiente de rascunho usa a interface nativa do kernel LaTeX (2020/10/01 ou posterior). Os seis testes comparativos isolados foram equivalentes após a correção dos espaços. A regressão do pacote completo permanece pendente.

## Time-bounded development tests

The default `quick` profile contains 54 configurations. It interleaves three engines, five editorial modes, API and passive transparency fixtures, and selected package-loading orders. The default scheduling budget is 120 seconds for non-exhaustive profiles; use `--time-budget 60` to set a shorter budget. The budget is checked between batches of at most `--jobs` cases; an active batch may overrun it. The default `--timeout 30` bounds each compiler pass, not the whole case. Exhaustive runs have no scheduling budget by default. `--time-budget 0` explicitly disables the budget. The summary records the number and indices of cases not executed. Exit status 2 indicates an incomplete run without detected review findings; exit status 1 takes precedence when review findings exist. Neither is a release pass.

## Testes de desenvolvimento com orçamento de tempo

O perfil padrão `quick` contém 54 configurações. O orçamento padrão é de 120 segundos para perfis não exaustivos; use `--time-budget 60` para reduzi-lo. O limite é verificado entre lotes de até `--jobs` casos, de modo que um lote em andamento pode ultrapassá-lo. O parâmetro `--timeout 30` limita cada passagem do compilador. A execução exaustiva não tem orçamento global por padrão; `--time-budget 0` também o desativa explicitamente. O resumo identifica os casos não executados. O código de saída 2 indica execução incompleta sem achados; o código 1 indica achados que exigem revisão, mesmo se a execução estiver incompleta. Nenhum deles constitui aprovação para lançamento.

### Focused color regression (dev.7)

Compile `tests/v2/colors.tex` with the root candidate on the TeX search path using pdfLaTeX, LuaLaTeX and XeLaTeX. Check for `CW-COLOR-PASS`. The fixture asserts nested restoration, explicit save, grouping, preservation of the user's highlight color and empty-stack behavior. An isolated prototype passed on all three engines; full-package execution of this fixture remains pending.

Compile `tests/v2/colors.tex` com o candidato da raiz e os três compiladores. Verifique `CW-COLOR-PASS`. O teste verifica restauração aninhada, agrupamento, destaque e pilha vazia. O protótipo isolado passou nos três compiladores; a execução integrada permanece pendente.

### Focused TODO interoperability (dev.8)

The canonical editorial command is `\cwtodo`; `\todo` remains an alias when unclaimed. When `todonotes` is loaded, it owns `\todo` in either loading order. The isolated hook prototype passed nine compilations (three engines, three loading configurations). The integrated fixture `tests/v2/todo-interop.tex` accepts `\CWBEFORE` or `\CWAFTER` on the TeX command line and prints `CW-TODO-PASS` if its assertions pass. Full-package execution remains pending.

O comando editorial canônico é `\cwtodo`. O alias histórico `\todo` é mantido quando disponível; com `todonotes`, pertence a esse pacote em ambas as ordens. O protótipo isolado passou nove compilações; o teste integrado ainda precisa ser executado.

### Hyperref policy (dev.10)

`hyperref` is no longer automatically loaded. Load it explicitly or use `cwloadhyperref` to recover legacy loading. `cwavoidhyperref` takes precedence over the compatibility option; `nopdfbookmarks` disables editorial bookmarks. The fixture `tests/v2/hyperref-policy.tex` checks default, before, after and legacy loading (`CWBEFORE`, `CWAFTER`, `CWLEGACY`). Integrated execution pending. This is an intentional default change; compare legacy-compatible configurations separately from default transparency.

O carregamento automático de `hyperref` foi desativado. Use `cwloadhyperref` para recuperar o comportamento anterior. O teste integrado ainda não foi executado.

### Development 2.0-dev.11

The package uses private aliases for kernel token-list, string, and control-sequence predicates instead of directly requiring `etoolbox`. The predicates preserve unexpanded argument checks. `mdframed` is loaded only when drafts or TODO notes are enabled. Other packages can still load either dependency transitively. Documents that need their interfaces should declare them explicitly. Integrated compilation is pending.

O pacote usa predicados nativos e carrega `mdframed` somente quando rascunhos ou tarefas estão habilitados. A validação integrada permanece pendente.

### Development 2.0-dev.12

Centralize the six visibility switches in one private policy command. Preserve historical visibility precedence (publish > submit > editing), explicit anonymization overrides, and the independent historical file-selection precedence. No mixed-mode semantics are intentionally changed. Mixed modes remain supported for regression characterization but are discouraged in new documents.

As seis opções de visibilidade passam a compartilhar uma política interna. A precedência histórica permanece inalterada. A compilação integrada ainda é necessária.

### Development 2.0-dev.13

Resolve citation commands at use time, so `natbib` loaded after the package has the same parenthetical/textual semantics as when loaded before it. Generate author-specific commands through one private helper and preserve all eight public signatures. Keep automatically selected editorial labels and margin labels local; correct the English citation prompt. Integrated validation of the exact candidate blob is recorded in `tests/v2/validation/dev.13.md`.

A seleção de comandos de citação ocorre no momento do uso, e a fábrica de autores compartilha um mecanismo interno. A validação integrada está registrada em `tests/v2/validation/dev.13.md`.

### Development 2.0-dev.14

Use a native language-name predicate instead of requiring `iflang`. Preserve language selection at package load time when Babel is already loaded. Load `soul` only for enabled comments, subjects, or drafts; load `ulem` only for enabled comments or suggestions. The compatibility option `cwloadmarkup` loads both even in passive modes. Documents using the external markup commands should declare their own dependencies or select the compatibility option. The candidate passed the integrated and focused suites; see `tests/v2/validation/dev.14.md`.

O pacote usa a comparação nativa do nome do idioma e carrega `soul` e `ulem` somente quando necessários. A opção `cwloadmarkup` recupera o carregamento anterior. A validação integrada está registrada em `tests/v2/validation/dev.14.md`.


### Development 2.0-dev.15

The first localization increment implements \cwdefinelanguage, \cwsetlanguage, and \cwloadaliases, with separate registries for translations, active alias languages, and eligible author prefixes. The original author constructor remains canonical; new aliases preserve its signatures and mode semantics. English fallback, optional expanded Portuguese aliases, transactional validation, collision preflight, and declaration-order independence for authors are implemented. Alias mappings cannot be revised after activation; presentation strings can. ASCII command names are required for portable aliases. Existing Babel behavior is preserved; dynamic Babel/Polyglossia integration and a general operation registry remain future work. The DTX contains the user-facing reference and a connected explanation of the implementation.

Em português: este incremento introduz o registro extensível de traduções e aliases, seleção independente dos textos editoriais, fallback para inglês e verificação de conflitos. Os comandos personalizados históricos permanecem disponíveis. Ainda não estão implementados os novos estados, sugestões identificadas, nem o registro geral de operações.

See `validation/dev.15.md` for the local validation record.

### Development 2.0-dev.16

Introduce `\cwdefinecommenttype{suffix}{display-prefix}` for personalized comment categories. Register categories before declaring their translated suffixes; both existing and subsequent public authors receive the canonical operation. Category display prefixes are fixed for now. The implementation extends the existing author registry and renderer; it does not yet provide a general operation registry, labeled category commands, or persistent entities. The new fixture is `tests/v2/comment-types.tex`. Integrated compilation remains pending; this commit is an unvalidated development increment.

### Development 2.0-dev.17

Categories now generate ordinary and labeled personalized commands (`evidence` and `evidencer`). Their suffixes are independently translatable, and `category/evidence` translates the displayed prefix with the declaration as fallback. Explicit presentation-language selection controls category lookup; automatic Babel category selection is not yet implemented. Category names must be registered before translations. Added `tests/v2/comment-types-localized.tex`. Compilation and regression are pending; implementation-first increment.
