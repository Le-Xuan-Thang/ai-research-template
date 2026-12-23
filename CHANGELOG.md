# Changelog

All notable changes to this research project are documented here. This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) for repository releases.

## [Unreleased]

### Added

- `AGENTS.md`: privacy rule for commits, pull requests, issues and releases.
- Improve-layout skill: rules for what belongs in the body and what in an appendix, and for keeping appendix tables inside the appendix.

### Fixed

- `improve_layout.py` keeps the placement of appendix floats and also resets forced options such as `!h` in the body; `check_layout.py` finds citations of appendix floats and does not ask for them at the page top.

## [0.2.0] - 2026-12-23

### Added

- Improve-layout skill `paper/Skills/improve-layout/`: rules for figures and tables at page tops, a page audit (`check_layout.py`) and a position search (`improve_layout.py`).
- Re-review mode: `review_triage.py followup` and `followup_instructions.md` track every issue of the previous round, next to a fresh blind review; severity definition in the reviewer instructions.
- Review-response skill `paper/Skills/review-response/`: triage of reviewer concerns (effect on the core claim, validity, stated assumptions), decision rules, response-letter template and `review_triage.py` (extract, check, summarize).
- Ramdisk-first workspace skill `Skills/ramdisk-workspace/` and helper `src/project/ramdisk.py` (tmpfs scratch with memory guard, persistent fallback, SHA-256 verified promotion per run, never-overwrite).
- Figure QA skill `paper/Skills/nature-figure/` (Python-only, collision, glyph-floor and panel-alignment audits) and mock peer-review skill `paper/Skills/nature-reviewer/` with run guide and templates, adapted from nature-skills (Apache-2.0).

### Fixed

- Ramdisk helper keeps the scratch directories of runs outside the working directory distinct.

### Removed

- Static project dashboard `website/`, which was not used.

## [0.1.0] - 2026-09-14

First public version, before the first skills were added. It has no GitHub release.

### Added

- Proactive session-end handoff guidance for preserving unfinished agent work.
- Project dashboard under `website/`.
- Single-file Elsevier CAS manuscript, publication figure directory, and paper-writing guidance.
- `uv`-first Python environment and dependency workflow.
- Research-first, multi-dataset repository structure.
- Reusable src-layout Python package and configuration examples.
- Dataset and multi-dataset experiment conventions.
- English and Vietnamese documentation.
- Agent state, handoff, and durable decision records.
- MIT licensing, citation metadata, and lightweight contribution guidance.
- Public GitHub repository documentation and metadata.

[Unreleased]: https://github.com/Le-Xuan-Thang/ai-research-template/compare/v0.2.0...main
[0.2.0]: https://github.com/Le-Xuan-Thang/ai-research-template/releases/tag/v0.2.0
[0.1.0]: https://github.com/Le-Xuan-Thang/ai-research-template/tree/558fc0d
