# Lifecycle — Phases 0–8

This is the full procedure `SKILL.md` dispatches into for **complete-project mode** (Phases 0, 0.5, 1, 1.5, 2–8). Harness-only mode runs Phase 0, then a reduced Phase 4 render (scaffolding only) and stops — see `SKILL.md`.

The other reference files are loaded on demand:

- Command discovery, greenfield selection, safety, and validation tiers → [command-discovery.md](command-discovery.md).
- Evidence rules, status semantics, and the v1→v2 schema migration → [evidence-rules.md](evidence-rules.md).
- Harness manifest and the safe-refresh algorithm → [refresh.md](refresh.md).
- Team-style brainstorming, personas, divergence, and the "agreed" gate → [design-consensus.md](design-consensus.md).

Never translate "the command did not run" into a pass. A generated file is not proof its command works.

---

## Phase 0 — Inspect and protect

1. Confirm the repository root and current Git state (`git rev-parse --show-toplevel`, `git status --porcelain`, current branch).
2. Inventory existing source, manifests, lockfiles, tests, CI config, documentation, harness files, and local (uncommitted) modifications.
3. Detect the operating mode using **evidence**, not source-file counts alone (see "Mode detection" below).
4. **Propose the detected mode and confirm it with the user before doing any work.** The cost delta between harness-only scaffolding (minutes) and complete-project delivery (a multi-session, multi-subagent effort) is large. Complete-project mode must never be entered by inference alone. Inference proposes the default; the user confirms the operating mode and, for complete-project mode, acknowledges the scope. At this point also capture the two loop bounds: the **checkpoint interval** N (default 3 verified features) and any **effort ceiling** (optional token/time budget).
5. If user-authored or modified harness files exist, compute and present a change plan **before writing** (see [refresh.md](refresh.md)).
6. Never overwrite unrelated local changes.

### Mode detection

Consider all of these signals together:

- Git history and tracked files.
- Package/build manifests and lockfiles.
- Existing entry points and test suites.
- An existing `docs/PROJECT_SPEC.md` or `feature_list.json`.
- A harness manifest at `.claude/harness-manifest.json`.

| Signal pattern | Proposed mode |
|----------------|---------------|
| Empty/near-empty repo, no manifests, no source | **greenfield** |
| Real source + manifests, no harness | **brownfield** |
| Harness present + `feature_list.json` with in-progress/incomplete features | **resume** |
| Harness present + manifest, user asks to upgrade | **refresh** |
| User explicitly asks for scaffolding only | **harness-only** |

The table is a starting proposal only. Always confirm with the user (step 4).

---

## Phase 0.5 — Resume an in-progress project

When Phase 0 detects resume mode, reconstruct state before continuing:

1. Load `feature_list.json`, the harness manifest, `docs/PROJECT_SPEC.md`, `docs/IMPLEMENTATION_PLAN.md`, and the progress/handoff logs.
2. Treat every prior `verified` claim as **stale until its recorded evidence is rerun**. Evidence with no reproducible command, or whose command now fails, downgrades the feature from `verified` back to `implemented` (or `blocked` if it cannot be rerun).
3. Reconcile recorded state against the working tree: a feature marked `implemented` whose code is absent is `todo`; source with no corresponding feature is recorded as an assumption or new feature.
4. Recompute the dependency-ready frontier from the reconciled statuses, then re-enter Phase 6 at the first ready feature.

Resume never assumes prior runs were correct; it re-establishes evidence before adding new work.

---

## Phase 1 — Define the product

**Greenfield and brownfield:** shape the product with the developer through the [design-consensus](design-consensus.md) protocol: build the design tree, gather persona concerns, diverge on big decisions, ask adaptively, play back, and wait for explicit agreement before writing the final spec. Brownfield starts with a baseline playback of the inferred current behavior (citing files), then shapes only the requested work.

**Resume / harness-only:** gather or infer, then ask the user only about material unknowns.

Cover:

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

Write the result to `docs/PROJECT_SPEC.md`. Every uncertainty must be recorded as a structured **assumption**, **open question**, or **blocker** — never buried in a generic `{{TODO}}` marker.

For a brownfield project, inferred behavior is `unverified` until exercised by a test or a documented manual check.

Greenfield/brownfield: do not proceed to Phase 1.5 until the developer has agreed to the product playback.

---

## Phase 1.5 — Architecture consensus (greenfield and brownfield)

Agree on the technical design before planning slices, because slice boundaries depend on it. Follow [design-consensus.md](design-consensus.md).

1. Build the design tree for: tech stack, module boundaries and their interfaces, data model and persistence, external interfaces, trust boundaries, deployment model.
2. Dispatch personas (architect, security-reviewer, tester, plus designer when frontend is expected) in parallel against the agreed spec and the agent's draft architecture.
3. Diverge (2-3 parallel architect lenses) on big or contested decisions; present trade-offs with a recommendation.
4. Ask adaptively, play back, and gate on explicit agreement.
5. Write the agreed design early to `docs/ARCHITECTURE.md` ("Design decisions (ADRs)", modules, data flow, persistence) and `docs/architecture-rules.md`; unresolved items go under "Open architectural questions".

**Brownfield:** confirm the inferred current architecture as a baseline first, keep the stack fixed unless the developer opts to change it, and propose any boundary change as an amendment to `docs/architecture-rules.md` that needs agreement.

Phase 3 must honor the agreed design (greenfield toolchain selection uses the agreed stack), and Phase 4 must **preserve** these early-written docs rather than overwrite them with fresh template renders.

---

## Phase 2 — Plan an executable project

Create a dependency-ordered implementation plan:

1. Divide the project into thin, end-to-end vertical slices.
2. Give every feature a stable ID (`F-001`, …).
3. Add explicit acceptance criteria to every feature.
4. Record dependencies and order features topologically.
5. Identify the smallest **walking skeleton** that proves the architecture.
6. Define the build, test, integration, smoke, UI, security, and release checks required for each slice (these become the `verification.commands`/`verification.manual_checks` — the *planned* recipe, not yet evidence).
7. Identify external credentials or services before implementation starts.
8. Ask the user only when a missing choice materially changes the product or causes destructive/external effects.
9. Seed every feature with `design: {"status": "pending", ...}`; the walking skeleton's design is the agreed Phase 1.5 architecture, so mark it `agreed` with `risk: "escalated"` in greenfield/brownfield.

Write the narrative plan to `docs/IMPLEMENTATION_PLAN.md` and the machine-readable state to `feature_list.json`.

---

## Phase 3 — Discover or establish the toolchain

Full procedure in [command-discovery.md](command-discovery.md). In brief:

- **Brownfield:** prefer commands already encoded by the repository (package scripts, `pyproject`/`tox`/`nox`/Make, `go.mod` + targets, cargo aliases, gradle/maven wrappers, CI workflows). Do not assume a tool is installed because a language is present.
- **Greenfield:** select a maintained generator or minimal native layout, use the ecosystem's lockfile/package manager, add only dependencies an accepted feature needs, record why each direct dependency exists.
- **Validate every command in tiers before writing it into an executable file.** Installation is setup, not a build — keep install / build / lint / unit / integration / smoke / UI / security commands distinct. Record the tier reached for each command; a tool that fails Tier 1, or a Tier 2 command that fails, is a **blocker**, not a silent pass.

---

## Phase 4 — Generate the harness

Render harness files only after the project specification and command model exist.

- No executable file may contain an unresolved placeholder.
- Documentation placeholders must be represented as structured open questions with owners or blocking status.
- Write `.claude/harness-manifest.json` recording what was generated (see [refresh.md](refresh.md)).

The file map and placeholder set are in `SKILL.md`.

---

## Phase 5 — Build the walking skeleton

Before broad feature work:

1. Create the smallest runnable end-to-end path.
2. Establish configuration loading and safe secret handling.
3. Establish error reporting and project-appropriate observability.
4. Add the test framework and one meaningful automated test.
5. Add a smoke test that exercises the actual entry point (`scripts/smoke.sh`).
6. Run the full initial gate set.

The walking skeleton is complete only when a real input reaches a real output through the intended architecture. Checkpoint here: report evidence and let the user redirect.

---

## Phase 6 — Implement and verify feature slices

For each dependency-ready feature, run the state machine below. The orchestrator owns this loop.

### Feature state machine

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

Any move not listed above is invalid (e.g. `todo -> verified`, `implemented -> verified` without passing through `verifying`).

### Per-feature loop

1. **Design check-in** (while still `todo`): have the architect produce a change-specific design note (covering data migrations, security boundaries, operational impact, rollback, and risk flags). Triage risk per [design-consensus.md](design-consensus.md#per-feature-design-check-in-phase-6): a light check-in (3-5 line summary + one confirm question) or a full escalation (personas, divergence where big, adaptive questions, playback). Record the outcome in `features[].design`. Do not continue until `design.status` is `agreed`.
2. Mark it `in_progress`.
3. For user-facing work, have the designer define flows, states, accessibility, and exact copy before implementation.
4. Have the developer implement the smallest complete slice.
5. Mark it `implemented`; **never mark it verified at implementation time.**
6. Have the tester add and run acceptance-relevant unit, integration, UI, and smoke tests (`verifying`).
7. Run lint, type checking, architecture, security, and code review checks.
8. If any required check finds a product defect, **redispatch the developer with the exact failure evidence.**
9. Retest the changed area and all relevant regression gates.
10. Repeat until all acceptance criteria pass or a definitive blocker is documented.
11. Mark the feature `verified` only after each acceptance criterion has concrete evidence (see [evidence-rules.md](evidence-rules.md)).
12. Update documentation and handoff state from observed results.

### Bounding the loop

There is **no arbitrary retry limit**. Stop only for a definitive blocker, a materially ambiguous user choice, a pending design agreement, an unsafe external action requiring confirmation, or successful verification. But the absence of a limit is not a licence to loop unattended:

- **Checkpoints:** pause to report evidence and let the user redirect after the walking skeleton is verified, and after every N verified features (N agreed at Phase 0, default 3). A checkpoint reports what is verified, what is blocked, and what is next.
- **Effort ceiling:** honor the optional budget agreed at Phase 0. When exhausted, stop at a clean state, record remaining work in `feature_list.json`, and hand off rather than silently continuing.
- **No-progress escalation:** if the same acceptance criterion fails repeatedly with **identical failure evidence across attempts**, stop and escalate as a blocker. Repeating an attempt that produced the same failure is not progress.

---

## Phase 7 — Harden the complete system

After all required features are verified:

- Run the full test suite from a clean state.
- Exercise the primary user journeys end to end.
- Test failure behavior, invalid input, empty states, and recovery.
- Verify migrations, backup/restore, and data integrity when applicable.
- Run dependency, secret, and static security checks (`scripts/security.sh`).
- Review authentication, authorization, input validation, output encoding, and trust boundaries (dispatch `security-reviewer`).
- Verify accessibility for user interfaces.
- Measure performance against explicit targets.
- Build the release artifact in the same mode used by CI or deployment.
- Validate startup, health checks, shutdown, configuration errors, and rollback instructions.

Skipped checks require a reason and may **not** be reported as passes.

---

## Phase 8 — Final acceptance and handoff

Produce `docs/COMPLETION_REPORT.md` (generated from `feature_list.json`) containing:

- Delivered scope and deferred scope.
- Feature status table.
- Acceptance criterion evidence.
- Exact build, test, run, and smoke commands.
- Gate results with timestamps and exit status.
- Known limitations and residual risks.
- Deployment or release instructions.
- Rollback instructions.
- External actions still requiring user execution.

If required work is blocked, the report must say the project is **incomplete** and identify the minimum action needed to continue.

Actual deployment, publishing, account creation, billing changes, or production data mutation occurs **only when the user explicitly requests it.**
