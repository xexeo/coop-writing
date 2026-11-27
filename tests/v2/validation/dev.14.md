# Integrated validation: v2.0-dev.14

Date: 2026-11-27. Local TeX Live 2025/dev/Debian, three engines. No GitHub Actions.
Git blob: ff27cdc4d02028f5967c60372024f6db71a2510b
SHA-256: e60db0b0f9e8a7e9270a83c4e7d7314f94946f334bb689591979ed79f63710d1

## Results

| Suite | Configurations compiled | Passes per case |
|---|---:|---:|
| Integrated API, modes and loading orders | 21/21 | 2 |
| Focused color, notes, drafts, TODOs, citation order and hyperref | 27/27 | 2 |
| Additional classes, translations, compatibility and note labels | 33/33 | 2 |
| Conditional markup policies | 15/15 | 2 |
| Total | 96/96 | 2 |

The supplemental suite was interrupted by the combined command's time limit after logging 12 successful configurations. Only the remaining 21 supplemental cases were rerun, together with the 15 new markup cases. All completed successfully.

The 15 new cases cover passive publication, legacy markup loading, subjects alone, suggestions alone, and drafts alone, on all three engines. Package-loaded assertions and relevant public operations were executed. Additional classes cover memoir, abntex2 and scrbook in editing mode on each engine. Tests use the complete STY, not an isolated component.

The validation is a finite development check, not an exhaustive regression against 1.9.1. CoppeTeX maximum example, complete manual build, and release gate remain pending. Full local logs were retained.
