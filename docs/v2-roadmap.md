# Version 2.0 development plan

Issues [#72](https://github.com/xexeo/coop-writing/issues/72) and [#73](https://github.com/xexeo/coop-writing/issues/73).
Baseline: f492a99dd7e8e0f651e45ec58cfabf444f1611b5 (v1.9.1).

## Gates
1. Characterize existing option precedence, API, output, and failures; pin baseline.
2. Consolidate duplicate language, list, comment, citation, file inclusion and note paths in isolated commits. Preserve public signatures and hidden-mode behavior.
3. Remove unused runtime dependencies and use native kernel facilities where equivalent. Scope highlight and temporary state; avoid implicit hyperref; preserve legacy behavior via explicit compatibility options. Record each intentional behavior change.
4. Add opt-in canonical structured editorial operations, IDs, status, decisions, metadata and reporting. Do not silently change legacy syntax or semantics.
5. Run full matrix, investigate every baseline failure and candidate difference, validate CoppeTeX externally, regenerate STY and documentation, package and release only after review.

Do not change main or CoppeTeX class sources. No new GitHub Actions workflows. Maintain the DTX as authoritative. Version 2.0-dev.14 is an intermediate development snapshot; the full redesign is not implemented yet.

### Dependency policy (dev.5)

`csquotes` is no longer a runtime dependency by default. Documents that use its commands should load it explicitly; `cwloadcsquotes` preserves the former indirect loading behavior. The manual driver still loads it. This is an intentional dependency-policy change, not a claim of full regression equivalence.

### Development test policy

Use targeted checks during refactoring, a short smoke sequence, and time-bounded intermediate regression. Reserve exhaustive enumeration and full interoperability gates for the release candidate. Unexecuted cases are not passes. Preserve versioned logs and distinguish isolated-component evidence from full-package validation.

### Development 2.0-dev.7

Color restoration now uses a locally scoped LIFO stack of xcolor specifications. Unmatched restores warn without changing the current color. Editorial highlighting is locally scoped, including subject and main-idea rendering. This intentionally fixes leakage and nested restoration; repeated restores without a save no longer reuse the previous saved color.

### Development 2.0-dev.8

Resolve the `todonotes` namespace conflict with canonical `\cwtodo` and a conditional legacy alias. The external package owns `\todo` whenever loaded. This is an intentional interoperability correction. Use canonical commands in new documents.

### Development 2.0-dev.10

Hyperref is document-owned by default, with explicit legacy opt-in. Bookmark emission remains guarded at the point of use. Intentional change to default dependency behavior; full-package validation pending.

### Development 2.0-dev.11

The package uses private aliases for kernel token-list, string, and control-sequence predicates instead of directly requiring `etoolbox`. The predicates preserve unexpanded argument checks. `mdframed` is loaded only when drafts or TODO notes are enabled. Other packages can still load either dependency transitively. Documents that need their interfaces should declare them explicitly. Integrated compilation is pending.

### Development 2.0-dev.12

Centralize the six visibility switches in one private policy command. Preserve historical visibility precedence (publish > submit > editing), explicit anonymization overrides, and the independent historical file-selection precedence. No mixed-mode semantics are intentionally changed. Mixed modes remain supported for regression characterization but are discouraged in new documents.

### Development 2.0-dev.13

Resolve citation commands at use time, so `natbib` loaded after the package has the same parenthetical/textual semantics as when loaded before it. Generate author-specific commands through one private helper and preserve all eight public signatures. Keep automatically selected editorial labels and margin labels local; correct the English citation prompt. Integrated validation of the exact candidate blob is recorded in `tests/v2/validation/dev.13.md`.

### Development 2.0-dev.14

Use a native language-name predicate instead of requiring `iflang`. Preserve language selection at package load time when Babel is already loaded. Load `soul` only for enabled comments, subjects, or drafts; load `ulem` only for enabled comments or suggestions. The compatibility option `cwloadmarkup` loads both even in passive modes. Documents using the external markup commands should declare their own dependencies or select the compatibility option. The candidate passed the integrated and focused suites; see `tests/v2/validation/dev.14.md`.


## Architectural requirements: personalized commands and internationalization

Accepted design direction (2026-11-27). The following interfaces are proposals, not implemented APIs.

- English is canonical for public commands, operation IDs, keys, values, and default messages. Portuguese is an officially maintained translation. Preserve all historical command signatures and option aliases.
- Every collaborator-dependent operation must provide a simple personalized command generated by the author factory. Generic and personalized interfaces share the same implementation. Do not extend existing signatures with ambiguous optional arguments.
- Maintain independent registries for collaborators, operations, and translations. Declaration order within the preamble must not matter. Alias generation must preflight collisions, be idempotent, and never silently overwrite conflicting definitions.
- Separate presentation strings, command aliases, and option aliases. Internal IDs remain canonical English identifiers. Missing translations fall back to English. Support UTF-8 presentation strings; document engine-dependent restrictions on control-sequence names.
- Proposed extension interface: \cwdefinelanguage{language}{key=value,...}, \cwsetlanguage{language}, \cwloadaliases{language}. Translation namespaces include text/, status/, suffix/, and command/. Partial translations are valid. Alias activation is explicit and cumulative, independent of presentation language. English and historical Portuguese aliases remain available.
- Support automatic presentation-language selection with Babel and Polyglossia, subject to an explicit override. Test both package-loading orders and language changes. Translated package options cannot be registered retroactively after option processing; provide a post-load configuration interface.
- Retain single-STY distribution, kernel/expl3 implementation, and no new mandatory dependencies. Do not automatically translate user-authored content.
- Regression acceptance: existing command signatures, new personalized commands, English and Portuguese coverage, partial third-language definition, aliases registered before and after collaborators, collision handling, UTF-8 messages, fallback, submission anonymity.

### Requisitos em português

O inglês é a interface canônica. O português é oficialmente mantido, preservando os comandos históricos. Toda operação nova associada a um colaborador deve gerar um comando personalizado simples. O usuário poderá acrescentar idiomas mediante poucos comandos declarativos, com tradução parcial, fallback para inglês e aliases cumulativos. A linguagem de apresentação é independente da linguagem dos comandos e do idioma do documento. Os identificadores internos não são traduzidos. Nenhuma nova dependência obrigatória será introduzida. As interfaces descritas ainda precisam ser implementadas e testadas.


## Literate programming and documentation requirements

The DTX is the canonical source for both implementation and documentation. All new subsystems must be introduced through connected explanatory prose interleaved with macrocode environments. Document the rationale, responsibilities, public signatures, examples, internal data structures, invariants, interactions, error handling, and compatibility constraints. Use macro and environment documentation blocks where appropriate. Explain nonobvious implementation decisions rather than merely restating individual instructions. Maintain cross-references between the user guide and implementation sections. Use English as the canonical documentation language, following the Chicago Manual of Style and The Elements of Style; document Portuguese aliases and user-defined translations. Maintain UTF-8. Generate the STY from the DTX using DocStrip, verify synchronized distribution copies, and build the manual as part of release validation. Isolated source comments do not replace literate documentation.

Em português: todo código novo deve integrar a narrativa técnica do DTX, com explicação da arquitetura, interfaces, estruturas de dados, invariantes, decisões e relações entre componentes. O manual e a implementação devem permanecer vinculados, sem duplicação desnecessária de fontes.


### Development 2.0-dev.15

The first localization increment implements \cwdefinelanguage, \cwsetlanguage, and \cwloadaliases, with separate registries for translations, active alias languages, and eligible author prefixes. The original author constructor remains canonical; new aliases preserve its signatures and mode semantics. English fallback, optional expanded Portuguese aliases, transactional validation, collision preflight, and declaration-order independence for authors are implemented. Alias mappings cannot be revised after activation; presentation strings can. ASCII command names are required for portable aliases. Existing Babel behavior is preserved; dynamic Babel/Polyglossia integration and a general operation registry remain future work. The DTX contains the user-facing reference and a connected explanation of the implementation.

Em português: este incremento introduz o registro extensível de traduções e aliases, seleção independente dos textos editoriais, fallback para inglês e verificação de conflitos. Os comandos personalizados históricos permanecem disponíveis. Ainda não estão implementados os novos estados, sugestões identificadas, nem o registro geral de operações.

### Development 2.0-dev.16

Introduce `\cwdefinecommenttype{suffix}{display-prefix}` for personalized comment categories. Register categories before declaring their translated suffixes; both existing and subsequent public authors receive the canonical operation. Category display prefixes are fixed for now. The implementation extends the existing author registry and renderer; it does not yet provide a general operation registry, labeled category commands, or persistent entities. The new fixture is `tests/v2/comment-types.tex`. Integrated compilation remains pending; this commit is an unvalidated development increment.

### Development 2.0-dev.17

Categories now generate ordinary and labeled personalized commands (`evidence` and `evidencer`). Their suffixes are independently translatable, and `category/evidence` translates the displayed prefix with the declaration as fallback. Explicit presentation-language selection controls category lookup; automatic Babel category selection is not yet implemented. Category names must be registered before translations. Added `tests/v2/comment-types-localized.tex`. Compilation and regression are pending; implementation-first increment.

### Development 2.0-dev.18

In-memory entity identifiers and initial states, generic and personalized resolution/reopening, forward decision registration, duplicate detection, and end-document unknown-target warnings. Rendering is unchanged; state is queried explicitly. No auxiliary metadata or comment content is written by the new registry. Fixture: tests/v2/entities.tex. Compilation pending.
