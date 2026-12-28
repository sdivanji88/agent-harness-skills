# Complete-Project Harness — Implementation Brief

## Purpose

Evolve `generate-agent-harness` from a harness scaffolder into a skill that can guide a coding agent from an idea or existing repository to a complete, verified project.

“Complete” means the project satisfies explicit, user-approved acceptance criteria and has reproducible evidence for build, behavior, quality, security, and release readiness. It does not mean silently deploying to external systems or claiming production readiness without evidence.

This document is an implementation specification for the agent modifying the skill. It is not a replacement for `SKILL.md`.

## Current gaps to close

The implementation must address all of these gaps:

1. The workflow ends after harness files are rendered; it does not build the project.
2. Greenfield projects begin without a feature backlog or acceptance criteria.
3. Failed tests and reviews do not trigger a developer-fix-retest loop.
4. Commands are guessed from broad stack names instead of discovered and verified.
5. Generated executable files may contain unresolved placeholders.
6. Brownfield features are marked as passing based on inspection alone.
7. Refresh behavior can overwrite files without a precise merge policy.
8. Architecture gates can fail on unrelated legacy code or pass when checks were skipped.
9. Security, dependency integrity, accessibility, data migration, and release readiness are not first-class gates.
10. The workflow creates extensive tracking documents without ensuring they reflect runtime evidence.

## Product requirements

### Supported modes

The skill must support:

- **Greenfield:** create a runnable project from a user’s idea.
- **Brownfield:** understand an existing project, establish a verified baseline, and implement requested work.
- **Resume:** continue an incomplete project using persisted state and evidence.
- **Refresh:** upgrade an existing harness without destroying user-authored content.
- **Harness-only:** retain the current scaffolding-only behavior when the user explicitly requests it.

### Required outcomes

For complete-project mode, the skill must leave:

- A runnable application, library, service, CLI, or other agreed deliverable.
- A user-approved project specification and explicit non-goals.
- A dependency-ordered feature backlog.
- Every required feature in a terminal state: `verified`, `blocked`, or `deferred`.
- Automated tests plus at least one end-to-end acceptance path where applicable.
- Reproducible build, test, run, and smoke-test commands.
- Security and dependency checks appropriate to the project.
- Current architecture, product, reliability, and security documentation.
- Release or deployment configuration requested by the user.
- A final evidence report that distinguishes passed, failed, skipped, and blocked checks.

The skill must never translate “the command did not run” into a pass.

## Revised lifecycle

Replace the current four-phase workflow with the following lifecycle.

### Phase 0 — Inspect and protect

1. Confirm the repository root and current Git state.
2. Inventory existing source, manifests, lockfiles, tests, CI, documentation, harness files, and local modifications.
3. Detect greenfield, brownfield, resume, refresh, or harness-only mode using evidence rather than source-file counts alone.
4. Propose the detected mode and **confirm it with the user before doing any work**. The cost delta between harness-only scaffolding (a minutes-long task) and complete-project delivery (a multi-session, multi-subagent effort) is large enough that complete-project mode must never be entered by inference alone. Inference proposes the default; the user confirms the operating mode and, for complete-project mode, acknowledges the scope.
5. If user-authored or modified harness files exist, calculate and present a change plan before writing.
6. Do not overwrite unrelated local changes.

Mode detection should consider:

- Git history and tracked files.
- Package/build manifests and lockfiles.
- Existing entry points and test suites.
- Existing project specification or feature state.
- A harness manifest described under “Safe generation and refresh.”

### Phase 0.5 — Resume an in-progress project

When Phase 0 detects resume mode, reconstruct state before continuing:

1. Load `feature_list.json`, the harness manifest, `docs/PROJECT_SPEC.md`, `docs/IMPLEMENTATION_PLAN.md`, and the progress/handoff logs.
2. Treat every prior `verified` claim as **stale until its recorded evidence is rerun**. Evidence with no reproducible command, or whose command now fails, downgrades the feature from `verified` back to `implemented` (or `blocked` if it cannot be rerun).
3. Reconcile the recorded state against the working tree: a feature marked `implemented` whose code is absent is `todo`; source with no corresponding feature is recorded as an assumption or new feature.
4. Recompute the dependency-ready frontier from the reconciled statuses, then re-enter Phase 6 at the first ready feature.

Resume never assumes prior runs were correct; it re-establishes evidence before adding new work.

### Phase 1 — Define the product

Gather or infer the following, then ask the user only about material unknowns:

1. Problem statement and desired outcome.
2. Primary users and user journeys.
3. In-scope capabilities and explicit non-goals.
4. Functional requirements.
5. Acceptance criteria, including observable success and failure behavior.
6. Interfaces: UI, API, CLI, events, files, or library surface.
7. Data model, persistence, migrations, and retention.
8. Performance, scale, availability, and resource constraints.
9. Security, privacy, compliance, and trust boundaries.
10. Accessibility and supported environments.
11. Technology constraints and permitted dependencies.
12. Packaging, deployment, rollout, and rollback expectations.

Write the result to `docs/PROJECT_SPEC.md`. Every uncertainty must be recorded as an assumption, open question, or blocker. Do not bury unresolved product decisions in generic `{{TODO}}` markers.

For a brownfield project, inferred behavior is `unverified` until exercised by a test or a documented manual check.

In greenfield and brownfield, product shaping is a **team brainstorm**, not a one-shot questionnaire: role personas raise concerns, big decisions get 2-3 divergent options, questions are asked adaptively (batched when independent, one at a time when contested or dependent), and the phase advances only after the developer explicitly agrees to a played-back summary. Brownfield starts from a baseline playback of inferred behavior. Full protocol: `reference/design-consensus.md`.

### Phase 1.5 — Architecture consensus

Greenfield and brownfield agree on stack, module boundaries, data model, interfaces, and trust boundaries through the same protocol before slices are planned. The agreed design is written early to `docs/ARCHITECTURE.md` and `docs/architecture-rules.md` (Phase 4 preserves them). Brownfield keeps the stack fixed unless the developer opts to change it, and proposes boundary changes as rule amendments needing agreement.

### Phase 2 — Plan an executable project

Create a dependency-ordered implementation plan:

1. Divide the project into thin, end-to-end vertical slices.
2. Give every feature a stable ID.
3. Add explicit acceptance criteria to every feature.
4. Record dependencies and order features topologically.
5. Identify the smallest walking skeleton that proves the architecture.
6. Define the build, test, integration, smoke, UI, security, and release checks required for each slice.
7. Identify external credentials or services before implementation starts.
8. Ask the user only when a missing choice materially changes the product or causes destructive/external effects.

Write the narrative plan to `docs/IMPLEMENTATION_PLAN.md` and the machine-readable state to `feature_list.json`.

### Phase 3 — Discover or establish the toolchain

#### Brownfield command discovery

Prefer commands already encoded by the repository:

- `package.json` scripts and the lockfile-selected package manager.
- `pyproject.toml`, `tox.ini`, `noxfile.py`, or existing Make targets.
- `go.mod` plus existing Make/Task targets.
- Cargo aliases and workspace configuration.
- Gradle/Maven wrappers.
- CI workflow commands when local project commands are ambiguous.

Do not assume a tool is installed because a language is present. Do not replace project-native commands with generic global commands.

#### Greenfield toolchain selection

1. Select a maintained project generator or minimal native layout appropriate to the confirmed requirements.
2. Use the lockfile/package manager selected for the project.
3. Add only dependencies needed by an accepted feature.
4. Pin or lock dependency resolution using the ecosystem’s normal mechanism.
5. Record why each direct dependency exists.
6. Validate every generated command before writing it into `CLAUDE.md` or a gate script, following the tiers under “Command validation tiers.”

Installation is setup, not a build. Keep install, build, lint, unit, integration, smoke, UI, and security commands distinct.

#### Command safety

- Treat manifest-derived commands and user input as untrusted text until reviewed.
- Never interpolate arbitrary values directly into executable shell templates.
- Quote paths and values safely.
- Do not execute repository scripts that request secrets or external mutation without surfacing that effect.
- Record missing tools as blockers with remediation, not as passing checks.

#### Command validation tiers

"Run every command successfully before writing it" is the goal, but installation is not a build and some commands cannot be safely run at scaffold time. Validate in tiers and record the tier reached for each command:

- **Tier 1 — verify now (cheap, read-only):** confirm the tool exists and the invocation parses — `--version`/`--help`, `bash -n` for generated scripts, dry-run or `--check` flags, config parsing. Required before any command is written into an executable file.
- **Tier 2 — run now when safe and bounded:** unit tests, linters, type checks, and the smoke test against a local entry point. Run these during generation when the toolchain is present.
- **Tier 3 — validated at first use:** commands that mutate external state, require credentials/services, or are expensive (deploy, publish, service-dependent integration). Record them with status `validated-at-first-use`; never mark them `pass` until they actually execute. A tool that fails Tier 1, or a Tier 2 command that fails, is a blocker — not a silent pass.

### Phase 4 — Generate the harness

Render harness files only after the project specification and command model exist.

No executable file may contain an unresolved placeholder. Documentation placeholders must be represented as structured open questions with owners or blocking status.

Add or revise the artifacts listed under “Required file changes.”

### Phase 5 — Build the walking skeleton

Before broad feature work:

1. Create the smallest runnable end-to-end path.
2. Establish configuration loading and safe secret handling.
3. Establish error reporting and project-appropriate observability.
4. Add the test framework and one meaningful automated test.
5. Add a smoke test that exercises the actual entry point.
6. Run the full initial gate set.

The walking skeleton is complete only when a real input reaches a real output through the intended architecture.

### Phase 6 — Implement and verify feature slices

For each dependency-ready feature, run this state machine:

```text
todo
  -> in_progress
  -> implemented
  -> verifying
  -> verified
```

Alternative terminal or recovery transitions:

```text
in_progress|implemented|verifying
  -> blocked
  -> in_progress

todo|blocked
  -> deferred
```

For each feature:

1. Design check-in: the architect produces a change-specific design note with risk flags; risky features (data model, trust boundary, public interface, new dependency, ambiguous criteria) get the full design-consensus protocol, others a light confirm. Record the result in `features[].design`; the feature leaves `todo` only once `design.status` is `agreed`.
2. Mark it `in_progress`.
3. For user-facing work, have the designer define flows, states, accessibility, and exact copy before implementation.
4. Have the developer implement the smallest complete slice.
5. Mark it `implemented`; never mark it verified at implementation time.
6. Have the tester add and run acceptance-relevant unit, integration, UI, and smoke tests.
7. Run lint, type checking, architecture, security, and code review checks.
8. If any required check finds a product defect, redispatch the developer with the exact failure evidence.
9. Retest the changed area and all relevant regression gates.
10. Repeat until all acceptance criteria pass or a definitive blocker is documented.
11. Mark the feature `verified` only after each acceptance criterion has concrete evidence.
12. Update documentation and handoff state from observed results.

There must be no arbitrary retry limit. Stop only for a definitive blocker, a materially ambiguous user choice, an unsafe external action requiring confirmation, or successful verification.

The absence of a retry limit is not a licence to loop unattended. Bound the loop with checkpoints and effort rather than a fixed count:

- **Checkpoints:** pause to report evidence and let the user redirect after the walking skeleton is verified, and after every N verified features (default N configurable at Phase 0). A checkpoint reports what is verified, what is blocked, and what is next.
- **Effort ceiling:** honor an optional budget (agreed at Phase 0). When it is exhausted, stop at a clean state, record remaining work in `feature_list.json`, and hand off rather than silently continuing.
- **No-progress escalation:** if the same acceptance criterion fails repeatedly without new information (identical failure evidence across attempts), stop and escalate as a blocker instead of retrying. Repeating an attempt that produced the same failure is not progress.

### Phase 7 — Harden the complete system

After all required features are verified:

- Run the full test suite from a clean state.
- Exercise the primary user journeys end to end.
- Test failure behavior, invalid input, empty states, and recovery.
- Verify migrations, backup/restore, and data integrity when applicable.
- Run dependency, secret, and static security checks.
- Review authentication, authorization, input validation, output encoding, and trust boundaries.
- Verify accessibility for user interfaces.
- Measure performance against explicit targets.
- Build the release artifact in the same mode used by CI or deployment.
- Validate startup, health checks, shutdown, configuration errors, and rollback instructions.

Skipped checks require a reason and may not be reported as passes.

### Phase 8 — Final acceptance and handoff

Produce `docs/COMPLETION_REPORT.md` containing:

- Delivered scope and deferred scope.
- Feature status table.
- Acceptance criterion evidence.
- Exact build, test, run, and smoke commands.
- Gate results with timestamps and exit status.
- Known limitations and residual risks.
- Deployment or release instructions.
- Rollback instructions.
- External actions still requiring user execution.

If required work is blocked, the report must say the project is incomplete and identify the minimum action needed to continue.

Actual deployment, publishing, account creation, billing changes, or production data mutation occurs only when the user explicitly requests it.

## Required file changes

### `SKILL.md`

- Change the description to distinguish complete-project and harness-only modes.
- Replace the current workflow with the lifecycle in this document.
- Remove the `>5 files` mode heuristic as the primary decision rule.
- Replace generic command lookup tables with evidence-based command discovery.
- Require command validation before rendering executable scripts.
- Add the iterative feature state machine.
- Add final hardening and completion-report requirements.
- Define what may be inferred and what requires confirmation, and require explicit up-front confirmation of the operating mode (Phase 0, step 4).
- Keep `SKILL.md` a concise dispatcher — target the same ≤200-line bar the skill enforces on generated `CLAUDE.md`. It states the modes, the lifecycle phase list, the invariants, and links out; the detailed procedures live in `reference/` files loaded on demand rather than inlined.

### `reference/`

Move the long-form procedure out of `SKILL.md` into focused reference files it links to (progressive disclosure). At minimum:

- `reference/lifecycle.md` — Phases 0–8 and the feature state machine.
- `reference/command-discovery.md` — brownfield discovery, greenfield selection, command safety, and the validation tiers.
- `reference/refresh.md` — the harness manifest and the safe-refresh algorithm.
- `reference/evidence-rules.md` — the evidence and status rules.

`SKILL.md` references these by path; it must not duplicate their content.

### `templates/feature_list.json.template`

Introduce a versioned schema:

```json
{
  "schema_version": 2,
  "project": {
    "name": "example",
    "description": "example"
  },
  "features": [
    {
      "id": "F-001",
      "title": "Example feature",
      "description": "Observable user capability",
      "priority": "required",
      "dependencies": [],
      "status": "todo",
      "design": {
        "status": "pending",
        "risk": "light",
        "summary": "",
        "open_questions": [],
        "decision_refs": []
      },
      "acceptance_criteria": [
        {
          "id": "AC-001",
          "statement": "Observable outcome",
          "status": "pending",
          "evidence": []
        }
      ],
      "verification": {
        "commands": [],
        "manual_checks": [],
        "last_verified_at": null
      },
      "blocker": null
    }
  ]
}
```

Allowed feature statuses: `todo`, `in_progress`, `implemented`, `verifying`, `verified`, `blocked`, and `deferred`.

Allowed acceptance statuses: `pending`, `pass`, `fail`, and `blocked`.

Each `evidence[]` entry is a structured object, not free prose, so validation can assert it carries a real result:

```json
{
  "type": "command",
  "command": "npm test -- users.spec.ts",
  "exit_code": 0,
  "timestamp": "2026-07-25T00:00:00Z",
  "output_ref": "logs/f-001-test.txt"
}
```

`type` is `command` or `manual`. Command evidence requires `command`, `exit_code`, and `timestamp`; manual evidence requires `steps`, `observed`, and `timestamp`. An acceptance criterion may be `pass` only if it has at least one evidence entry whose result matches (a passing `exit_code`, or a manual `observed` outcome that meets the criterion).

`verification` and `evidence[]` are **distinct sets**, not a rollup of each other:

- `verification.commands` and `verification.manual_checks` are the **planned** checks — the recipe describing how the feature is meant to be verified. They are defined at planning time (Phase 2) and may exist before any check has run.
- acceptance-criterion `evidence[]` holds the **recorded results** of checks that actually ran, mapped to the specific criterion they prove.

A planned check in `verification` with no corresponding evidence entry is unrun, never a pass. `verification.last_verified_at` records the last time the planned set was executed; it does not imply any criterion passed.

Provide migration logic for the existing `pass`, `partial`, `todo`, and `fail` values. Migration from v1 is inherently lossy: v1 features carry a free-text evidence string and no acceptance criteria to map onto. Existing `pass` entries become `implemented` with a single open item ("acceptance criteria unknown — re-derive and re-verify") — never silently `verified`. The v1 evidence string is preserved as a note, not promoted to structured evidence, until a real check reruns.

### New documentation templates

Add:

- `templates/docs/PROJECT_SPEC.md.template`
- `templates/docs/IMPLEMENTATION_PLAN.md.template`
- `templates/docs/SECURITY.md.template`
- `templates/docs/COMPLETION_REPORT.md.template`

`PROJECT_SPEC.md` must contain requirements and acceptance criteria, not aspirations. `SECURITY.md` must contain assets, trust boundaries, threat scenarios, controls, dependency policy, secret handling, and residual risks.

### Agent templates

Revise `orchestrator.md.template` to:

- Own the lifecycle state machine.
- Redispatch failed work using evidence.
- Continue until verified or definitively blocked.
- Keep `feature_list.json` synchronized.
- Distinguish skipped, failed, and passed gates.

Revise `architect.md.template` to cover data migrations, security boundaries, operational impact, and rollback.

Revise `developer.md.template` to allow justified file-list changes after reporting them, and to return runtime evidence rather than confirmation alone.

Revise `tester.md.template` to derive tests from acceptance criteria and test the actual user-facing entry point.

Revise `designer.md.template` to require responsive behavior, accessibility checks, and manual browser evidence where applicable.

Revise `code-reviewer.md.template` to review security, dependency changes, migration safety, and acceptance alignment.

Add `security-reviewer.md.template` for threat modeling, secret handling, dependency integrity, authentication/authorization, input handling, and deployment configuration.

### Gate scripts

Add:

- `scripts/validate-harness.sh` — validate JSON, required files, frontmatter, executable permissions, and unresolved executable placeholders.
- `scripts/smoke.sh` — run a project-specific entry-point smoke test.
- `scripts/security.sh` — orchestrate available project-native secret, dependency, and static security checks.

Revise existing scripts:

- Preserve the real exit status of lint/type checks; classify warnings separately instead of always exiting zero.
- Make integration and UI commands explicit and validated.
- Make architecture checks diff-aware or baseline-aware for brownfield projects.
- Implement every metric the architecture documentation claims to enforce.
- Treat missing required tools, audit errors, and skipped hard stages as non-passing.
- Use safe temporary files and avoid predictable global paths.
- Handle filenames containing whitespace.
- Review the working-tree diff against the correct base instead of defaulting silently to the last commit.

### `CLAUDE.md.template`

Add:

- Link to `docs/PROJECT_SPEC.md` and `docs/IMPLEMENTATION_PLAN.md`.
- Feature-state transition rules.
- The repair/retest loop.
- Exact, verified install/build/test/integration/smoke/UI/security/run commands.
- Rules against claiming success from skipped checks.
- Completion and blocker definitions.

Reduce tracking duplication. The current harness already maintains five overlapping trackers (`feature_list.json`, `evaluator-rubric.md`, `quality-document.md`, `claude-progress.md`, `session-handoff.md`); the upgrade adds four more docs. Left unchecked, the agent spends more effort on bookkeeping than on building. Assign single ownership and deprecate or merge the overlaps:

| Concern | Owner | Notes |
|---------|-------|-------|
| Feature state, acceptance criteria, evidence | `feature_list.json` | Sole source of truth. |
| Narrative plan and dependency order | `docs/IMPLEMENTATION_PLAN.md` | |
| Product requirements and acceptance criteria | `docs/PROJECT_SPEC.md` | |
| Final human-readable evidence summary | `docs/COMPLETION_REPORT.md` | Generated from `feature_list.json`. |
| Per-session narrative + next steps | `session-handoff.md` | |
| Append-only running log | `claude-progress.md` | |

`evaluator-rubric.md` and `quality-document.md` are **deprecated**: their quality/scoring content folds into `docs/COMPLETION_REPORT.md` (evidence-backed), and per-feature status lives in `feature_list.json`. Do not regenerate them in complete-project mode.

## Safe generation and refresh

Add `.claude/harness-manifest.json` with:

- Harness schema and generator version.
- Managed file paths.
- Hash of the last generated content for each file.
- Whether a file is fully generated or contains managed sections.
- Generation timestamp.

Hash-based change detection only works if regeneration is **deterministic**: the same inputs must produce byte-identical output. Volatile fields (`{{CURRENT_DATE}}`, timestamps, environment-derived values, generator version) would otherwise make every file look modified. Exclude or normalize these before hashing — hash the template-resolved content with volatile fields masked to a stable placeholder, or hash only the explicitly delimited generated regions. The stored hash and the comparison hash must use the same normalization.

Refresh algorithm:

1. Compute desired output without writing.
2. Compare current files with recorded hashes.
3. Freely replace only unchanged, fully generated files.
4. Update only explicitly delimited generated sections in mixed-ownership files.
5. If a managed file changed outside a generated section, preserve it and report a conflict.
6. Never overwrite append-only logs or runtime evidence.
7. Validate the proposed output.
8. Show a concise create/update/skip/conflict summary.
9. Write atomically.
10. Display the resulting Git diff.

If an old harness lacks a manifest, treat all existing files as user-authored during the first refresh.

## Evidence and status rules

- Inspection is evidence of existence, not evidence of correctness.
- A generated file is not proof that its command works.
- A zero exit code is evidence only if the intended check actually executed.
- A skipped hard check is `blocked` or `not_run`, never `pass`.
- Manual evidence must record the steps, observed outcome, and date.
- Feature evidence must map to individual acceptance criteria.
- Do not set a brownfield feature to `verified` until its evidence is rerun.
- Do not claim production readiness without deployment-equivalent build and runtime evidence.

## Implementation sequence

Implement in this order so each step remains reviewable:

1. Define the new lifecycle and status semantics in `SKILL.md`.
2. Add the versioned feature schema and migration behavior.
3. Add specification, plan, security, and completion templates.
4. Implement command discovery and validation rules.
5. Add harness manifest and safe refresh behavior.
6. Update the orchestrator with the repair/retest loop.
7. Update specialist agents and add the security reviewer.
8. Repair existing gate scripts and add validation, smoke, and security scripts.
9. Update `CLAUDE.md.template` and remove duplicated status ownership.
10. Add automated fixture-based tests for skill generation.
11. Run greenfield, brownfield, resume, and refresh acceptance scenarios.
12. Regenerate the examples. This is a correctness fix, not cosmetic: the current examples (`example-feature-list.json` all `pass`, `example-quality-document.md` straight-A, `example-evaluator-rubric.md` 5/5 across the board) directly contradict the evidence rules and teach an agent to declare victory without evidence. Replace them with examples that show structured evidence, non-terminal states, and at least one `blocked`/`deferred` feature. Drop the deprecated rubric/quality examples.

Commit each numbered area separately when practical.

## Validation strategy for the skill implementation

Create disposable fixtures and test at least these scenarios:

### Scenario A — Greenfield service or CLI

- Start from an empty Git repository.
- Provide a concrete project specification.
- Verify a runnable walking skeleton is built.
- Verify features move through the state machine.
- Inject an implementation defect and verify developer-fix-retest occurs.
- Verify the final report links evidence to acceptance criteria.

### Scenario B — Greenfield frontend

- Verify frontend and package-manager detection.
- Verify designer involvement, accessibility criteria, UI tests, and browser evidence.
- Verify `ui-test.sh` contains a real validated command and no placeholder.

### Scenario C — Brownfield project

- Start with existing source, tests, and one known baseline failure.
- Verify commands are discovered from repository configuration.
- Verify inferred features are not marked verified.
- Verify the baseline failure is reported separately from regressions introduced by the agent.

### Scenario D — Refresh conflict

- Generate a harness.
- Edit a generated file and an append-only file manually.
- Refresh with a newer template.
- Verify user edits are preserved or reported as conflicts.
- Verify no append-only evidence is lost.

### Scenario E — Missing tooling

- Remove a required linter, browser driver, or security scanner.
- Verify the hard check is reported as blocked/not-run.
- Verify no completion claim is produced.

### Automated validations

At minimum, tests must assert:

- Every template placeholder is either resolved or allowed only in non-executable documentation.
- Generated JSON parses and matches the feature schema.
- An acceptance criterion cannot be `pass` without at least one structured evidence entry whose recorded result matches (passing `exit_code`, or a manual `observed` outcome).
- Refresh regeneration is deterministic: regenerating unmodified output twice produces identical normalized hashes.
- Generated shell scripts pass `bash -n`.
- All scripts referenced by `CLAUDE.md` exist and are executable.
- All commands in generated harness files were discovered or explicitly selected and have validation results.
- Feature status transitions reject invalid moves.
- Refresh is idempotent on unmodified output.
- Refresh preserves modified and append-only files.
- Required hard gates cannot pass when skipped or when their tool crashes.
- Every feature's `design` object (when present) uses allowed `status`/`risk` values.
- The generated harness ships the `design-consensus` skill, `CLAUDE.md` routes non-trivial work through it, and the orchestrator refuses to start a feature whose design is not agreed.
- The generated harness ships an append-only `docs/DECISION_LOG.md` and a user-invoked `/wait-what` skill; every `design.decision_refs` ID resolves to an entry in the log.

## Definition of done for this implementation

The skill upgrade is complete only when:

- All required file changes in this document are implemented.
- The five fixture scenarios pass.
- The generated greenfield fixture is runnable end to end.
- The brownfield fixture preserves existing source and distinguishes baseline failures.
- An injected defect demonstrably triggers a repair and successful retest.
- Refresh does not lose user-authored content.
- No executable template contains unresolved placeholders.
- Security and smoke checks are represented in the final evidence.
- Examples and documentation match actual generated behavior.
- A fresh agent can follow only the revised skill and produce the fixture project without undocumented intervention.
