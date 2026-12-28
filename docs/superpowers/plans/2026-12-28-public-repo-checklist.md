# Public Repository Checklist Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give maintainers an evidence-based publication verdict and verify approved local fixes.

**Architecture:** Ship one Markdown skill through the existing plugin. Use the current version tooling and keep the skill independent of generated harnesses.

**Tech Stack:** Markdown, YAML frontmatter, Git, Skill Creator and existing plugin checks.

**Spec:** [Approved design](../specs/2026-12-28-public-repo-checklist-design.md)

## Global Constraints

Preserve work and data. Redact findings. No paid calls, new runtime dependencies,
license choices, credential rotation, history changes, pushes or publication by the skill.

## Review Focus

- A deleted log can remain in history.
- A personal edit can exist only in the working tree.
- A local demo can work without optional providers.
- A missing scanner can leave an essential check unresolved.
- A local fix can leave the committed revision unchanged.

---

### Task 1 — Checklist and verdict

**Create** `skills/public-repo-checklist/SKILL.md`. Map the requested scope and
repository evidence to a prioritized report and verified local fixes.

- [x] Run `python3 ~/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/public-repo-checklist` and confirm the skill is absent.
- [x] Write the eight checks from the design, approval boundaries and report criteria. Known blockers yield **Needs fixes**, essential gaps alone yield **Unable to verify**, otherwise **Ready** for the stated scope.
- [x] Repeat validation and require success.
- [x] Exercise a temporary Git fixture with a removed synthetic private log, dirty example and keyless local demo. Confirm the historical blocker is redacted, the edit survives and optional keys are unnecessary.
- [x] Withhold history coverage on a clean case and expect **Unable to verify**. Approve a local documentation fix and confirm the report still distinguishes HEAD from the repaired copy.

### Task 2 — Plugin integration

**Modify** `README.md`, `.claude-plugin/{marketplace,plugin}.json`, `.cursor-plugin/plugin.json` and `CHANGELOG.md`. Keep the existing plugin ID.

- [x] Document invocation and both skills in discovery text. Add an Unreleased entry.
- [x] Run `python3 scripts/version.py bump minor` to synchronize 1.2.0 including `skills/generate-agent-harness/SKILL.md` metadata.
- [x] Require success from `python3 scripts/version.py check --base origin/main`, `bash skills/generate-agent-harness/tests/run.sh`, `python3 -m unittest discover -s tests` and `claude plugin validate --strict .`.
- [x] Inspect the diff and commit only planned paths locally. Leave tags and remote state untouched.
