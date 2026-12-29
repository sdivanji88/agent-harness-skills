---
name: generate-agent-harness
description: Drive a project from idea or existing repo to a complete, evidence-verified deliverable — or just scaffold the Claude Code harness. Complete-project mode brainstorms product and architecture with the developer like a teammate (role personas, divergent options, adaptive questions) until an explicitly agreed design exists, plans dependency-ordered feature slices, discovers and validates real toolchain commands, builds a walking skeleton, then implements and verifies each feature through a repair/retest loop with structured evidence. Harness-only mode renders CLAUDE.md, role-based subagents, validation scripts, docs/, and trackers without building. Use when starting a new project, onboarding Claude to an existing codebase, resuming incomplete work, refreshing a stale harness, or when asked to build a project end to end.
metadata:
  version: "2.0.0"
allowed-tools:
  - Read
  - Write
  - Edit
  - Bash
  - Glob
  - Grep
  - AskUserQuestion
  - Agent
---

# Agent Harness Generator & Complete-Project Driver

This skill has two modes. **Harness-only** scaffolds the files Claude Code needs to operate on a project (a minutes-long task). **Complete-project** additionally drives the project to a verified deliverable across sessions and subagents (a large effort). The cost delta is large, so **the operating mode is always confirmed with the user before any work** — it is never entered by inference alone.

"Complete" means the project satisfies explicit, user-approved acceptance criteria and has reproducible evidence for build, behavior, quality, security, and release readiness. It does **not** mean silently deploying or claiming production readiness without evidence.

## Modes

- **Greenfield** — create a runnable project from an idea.
- **Brownfield** — understand an existing project, establish a verified baseline, implement requested work.
- **Resume** — continue an incomplete project from persisted state and evidence.
- **Refresh** — upgrade an existing harness without destroying user-authored content.
- **Harness-only** — retain scaffolding-only behavior when the user explicitly asks for it.

Greenfield/brownfield/resume run the full lifecycle (complete-project); greenfield and brownfield also run the design-consensus interview at Phases 1, 1.5, and 6. Refresh follows [reference/refresh.md](reference/refresh.md). Harness-only runs Phase 0 then a scaffold-only Phase 4.

## When to use

Invoke when the user asks to: "set up / scaffold / refresh an agent harness", "initialize this project for Claude", "generate CLAUDE.md / the subagents", or to **build / implement / complete a project** end to end.

## Invariants (never violate)

- No executable file (`scripts/*.sh`, `feature_list.json`, `.claude/harness-manifest.json`) may contain an unresolved `{{...}}` placeholder. Placeholders are allowed only in non-executable docs, and unresolved product decisions there become structured open questions — not bare `{{TODO}}`.
- "The command did not run" is never a pass. A skipped hard check is `blocked`/`not_run`. A zero exit counts only if the intended check actually executed. See [reference/evidence-rules.md](reference/evidence-rules.md).
- Inspection proves existence, not correctness. A generated file is not proof its command works.
- Commands written into executable files must be **discovered or explicitly selected and validated** — never guessed from a stack name. See [reference/command-discovery.md](reference/command-discovery.md).
- Greenfield and brownfield: design is a **team decision**. No phase advances, and no feature starts, without the developer's explicit agreement to a played-back design. Unresolved disagreement becomes an open question or blocker, never an agent decision. See [reference/design-consensus.md](reference/design-consensus.md).
- Keep this `SKILL.md` a concise dispatcher. Detailed procedure lives in `reference/`.

## Lifecycle

Full procedure: [reference/lifecycle.md](reference/lifecycle.md). Phases:

0. **Inspect and protect** — confirm Git state, inventory files, detect mode by evidence, **confirm mode + scope + loop bounds (checkpoint N, effort ceiling) with the user**, compute a change plan before writing.
0.5. **Resume** — reconstruct state; treat every prior `verified` as stale until its evidence reruns.
1. **Define the product** — greenfield/brownfield: brainstorm with the developer (personas, divergent options, adaptive questions) until they agree to the playback; brownfield starts from a baseline of inferred behavior. Write `docs/PROJECT_SPEC.md`; uncertainties become structured assumptions/open-questions/blockers.
1.5. **Architecture consensus** — greenfield/brownfield: same protocol for stack, boundaries, data model, interfaces, trust boundaries; write `docs/ARCHITECTURE.md` + `docs/architecture-rules.md` early and gate on agreement.
2. **Plan** — vertical slices with stable IDs, acceptance criteria, dependency order; write `docs/IMPLEMENTATION_PLAN.md` + `feature_list.json`.
3. **Toolchain** — discover (brownfield) or select (greenfield) commands; validate in tiers before writing them. See [reference/command-discovery.md](reference/command-discovery.md).
4. **Generate the harness** — render files + `.claude/harness-manifest.json` after spec and command model exist.
5. **Walking skeleton** — smallest real input→output path through the intended architecture; run the initial gate set; checkpoint.
6. **Implement & verify slices** — per-feature design check-in (light, or escalated when risky), then the state machine with a repair/retest loop (below).
7. **Harden** — full suite from clean state, journeys, failure modes, migrations, security, accessibility, performance, release artifact, rollback.
8. **Final acceptance** — generate `docs/COMPLETION_REPORT.md` distinguishing passed/failed/skipped/blocked.

### Feature state machine (Phase 6)

```text
todo -> in_progress -> implemented -> verifying -> verified
in_progress|implemented|verifying -> blocked -> in_progress
todo|blocked -> deferred
```

Loop rules: a feature leaves `todo` only once `design.status` is `agreed`; never mark `verified` at implementation time; redispatch the developer with **exact failure evidence** on any product defect; no arbitrary retry limit, but bound by checkpoints (every N verified features), the effort ceiling, and no-progress escalation (identical failure evidence twice ⇒ blocker). Details in [reference/lifecycle.md](reference/lifecycle.md).

## Phase 4 — file map (template → destination)

Render each template from `${CLAUDE_SKILL_DIR}/templates/`, substitute placeholders, create dirs, `chmod +x` scripts.

| Template | Destination | Mode |
|----------|-------------|------|
| `CLAUDE.md.template` | `./CLAUDE.md` | all |
| `feature_list.json.template` | `./feature_list.json` | all |
| `session-handoff.md.template` | `./session-handoff.md` | all |
| `claude-progress.md.template` | `./claude-progress.md` | all |
| `clean-state-checklist.md.template` | `./clean-state-checklist.md` | all |
| `docs/PROJECT_SPEC.md.template` | `./docs/PROJECT_SPEC.md` | complete-project |
| `docs/IMPLEMENTATION_PLAN.md.template` | `./docs/IMPLEMENTATION_PLAN.md` | complete-project |
| `docs/SECURITY.md.template` | `./docs/SECURITY.md` | complete-project |
| `docs/COMPLETION_REPORT.md.template` | `./docs/COMPLETION_REPORT.md` | complete-project (Phase 8) |
| `docs/ARCHITECTURE.md.template` | `./docs/ARCHITECTURE.md` | all |
| `docs/PRODUCT.md.template` | `./docs/PRODUCT.md` | all |
| `docs/RELIABILITY.md.template` | `./docs/RELIABILITY.md` | all |
| `docs/architecture-rules.md.template` | `./docs/architecture-rules.md` | all |
| `scripts/lint.sh.template` | `./scripts/lint.sh` | all |
| `scripts/test.sh.template` | `./scripts/test.sh` | all |
| `scripts/integration.sh.template` | `./scripts/integration.sh` | all |
| `scripts/smoke.sh.template` | `./scripts/smoke.sh` | all |
| `scripts/security.sh.template` | `./scripts/security.sh` | all |
| `scripts/code-review.sh.template` | `./scripts/code-review.sh` | all |
| `scripts/architecture-review.sh.template` | `./scripts/architecture-review.sh` | all |
| `scripts/validate-harness.sh.template` | `./scripts/validate-harness.sh` | all |
| `scripts/ui-test.sh.template` | `./scripts/ui-test.sh` | frontend only |
| `agents/orchestrator.md.template` | `./.claude/agents/orchestrator.md` | all |
| `agents/architect.md.template` | `./.claude/agents/architect.md` | all |
| `agents/developer.md.template` | `./.claude/agents/developer.md` | all |
| `agents/tester.md.template` | `./.claude/agents/tester.md` | all |
| `agents/code-reviewer.md.template` | `./.claude/agents/code-reviewer.md` | all |
| `agents/security-reviewer.md.template` | `./.claude/agents/security-reviewer.md` | all |
| `agents/designer.md.template` | `./.claude/agents/designer.md` | frontend only |
| `.claude/skills/design-consensus/SKILL.md.template` | `./.claude/skills/design-consensus/SKILL.md` | all |
| `.claude/skills/wait-what/SKILL.md.template` | `./.claude/skills/wait-what/SKILL.md` | all |
| `docs/DECISION_LOG.md.template` | `./docs/DECISION_LOG.md` | all |
| `.claude/harness-manifest.json.template` | `./.claude/harness-manifest.json` | all |

**Frontend detection** (governs `ui-test.sh` + `designer`): `package.json` contains `react`/`vue`/`svelte`/`next`/`electron`, or `.tsx`/`.jsx`/`.vue`/`.svelte` files exist.

## Placeholders

| Placeholder | Source |
|-------------|--------|
| `{{PROJECT_NAME}}` | basename of cwd, sanitized |
| `{{PROJECT_INTENT}}` | problem statement (Phase 1) |
| `{{USER_STORY}}` | primary users + jobs (Phase 1) |
| `{{PERFORMANCE_TARGETS}}` / `{{SCALE_TARGETS}}` | Phase 1 constraints |
| `{{TECH_STACK}}` / `{{DEPLOYMENT}}` | Phase 1 / Phase 3 |
| `{{INSTALL_COMMAND}}` | discovered/selected + validated (setup, not build) |
| `{{BUILD_COMMAND}}` | discovered/selected + validated |
| `{{TEST_COMMAND}}` / `{{INTEGRATION_COMMAND}}` | discovered/selected + validated |
| `{{SMOKE_COMMAND}}` / `{{UI_TEST_COMMAND}}` | discovered/selected + validated |
| `{{LINT_COMMAND}}` / `{{SECURITY_COMMAND}}` / `{{RUN_COMMAND}}` | discovered/selected + validated |
| `{{SERVICES_LIST}}` / `{{DEPENDENCIES}}` / `{{KEY_FILES}}` / `{{GOTCHAS}}` | brownfield: inferred; greenfield: from spec |
| `{{CURRENT_DATE}}` | `date -u +%Y-%m-%dT%H:%M:%SZ` |
| `{{GENERATOR_VERSION}}` | this skill's `metadata.version` (frontmatter above), written into the manifest |
| `{{MANAGED_FILES}}` | JSON array of managed-file entries (path, ownership, hash, sections) computed at generation — see [reference/refresh.md](reference/refresh.md) |

The `feature_list.json` `features[]` array is not a placeholder — it is populated from the Phase 2 plan as v2 feature objects (schema and status semantics in [reference/evidence-rules.md](reference/evidence-rules.md)); the template ships a single seed feature as the shape reference.

Every `{{*_COMMAND}}` written into a script must carry a validation tier result. If a command genuinely cannot be resolved, the script must **guard and exit non-zero as a blocker**, never ship a bare placeholder. Documentation-only placeholders left unresolved become structured open questions.

## Tracker ownership

Single source of truth per concern — do not duplicate. `evaluator-rubric.md` and `quality-document.md` are **deprecated and not generated**; their content folds into `COMPLETION_REPORT.md` (evidence-backed) and `feature_list.json`.

| Concern | Owner |
|---------|-------|
| Feature state, acceptance criteria, evidence | `feature_list.json` |
| Narrative plan + dependency order | `docs/IMPLEMENTATION_PLAN.md` |
| Product requirements + acceptance criteria | `docs/PROJECT_SPEC.md` |
| Final human-readable evidence summary | `docs/COMPLETION_REPORT.md` |
| Per-session narrative + next steps | `session-handoff.md` |
| Append-only running log | `claude-progress.md` |
| How design decisions were reached (append-only, written by the generated `design-consensus` skill) | `docs/DECISION_LOG.md` |

## Quality bar for the generated CLAUDE.md

- **≤ 200 lines** — strict. Architecture rules are a 5–10 line summary linking `docs/architecture-rules.md`; DoD/handoff/clean-state are 1–3 line summaries linking out.
- Directs the agent to invoke `orchestrator` first for any non-trivial change.
