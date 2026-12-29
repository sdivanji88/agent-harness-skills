# Evidence and status rules

The single most important property of this harness: **a status is only as good as the reproducible evidence behind it.** These rules bind every subagent and every script.

---

## Core rules

- Inspection is evidence of **existence**, not evidence of **correctness**.
- A generated file is not proof that its command works.
- A zero exit code is evidence only if the **intended check actually executed**.
- A skipped hard check is `blocked` or `not_run`, never `pass`.
- Manual evidence must record the **steps, observed outcome, and date**.
- Feature evidence must map to **individual acceptance criteria**.
- Do not set a brownfield feature to `verified` until its evidence is **rerun**.
- Do not claim production readiness without **deployment-equivalent build and runtime evidence**.

---

## Feature status semantics

Allowed feature statuses (`feature_list.json` → `features[].status`):

| Status | Meaning |
|--------|---------|
| `todo` | Planned, not started. |
| `in_progress` | Being designed/implemented. |
| `implemented` | Code exists; **not yet verified**. |
| `verifying` | Tests/gates are being run against it. |
| `verified` | Every acceptance criterion has matching evidence. |
| `blocked` | Cannot proceed; `blocker` field explains why + remediation. |
| `deferred` | Consciously out of this delivery; recorded, not done. |

Terminal states for a "complete" project: `verified`, `blocked`, or `deferred`. Every required feature must reach one of these.

## Acceptance-criterion status semantics

Allowed acceptance statuses (`acceptance_criteria[].status`): `pending`, `pass`, `fail`, `blocked`.

An acceptance criterion may be `pass` **only if** it has at least one `evidence[]` entry whose recorded result matches:

- a `command` evidence entry with a passing `exit_code`, or
- a `manual` evidence entry whose `observed` outcome meets the criterion.

No matching evidence ⇒ the criterion is `pending` (or `blocked`/`fail`), never `pass`.

---

## Evidence object shape

Each `evidence[]` entry is a **structured object**, not free prose, so validation can assert it carries a real result.

Command evidence:

```json
{
  "type": "command",
  "command": "npm test -- users.spec.ts",
  "exit_code": 0,
  "timestamp": "2026-07-25T00:00:00Z",
  "output_ref": "logs/f-001-test.txt"
}
```

Manual evidence:

```json
{
  "type": "manual",
  "steps": "Open /login, submit empty form",
  "observed": "Inline error 'Email required' shown, no network call",
  "timestamp": "2026-07-25T00:00:00Z"
}
```

- `type` is `command` or `manual`.
- Command evidence requires `command`, `exit_code`, `timestamp` (`output_ref` recommended).
- Manual evidence requires `steps`, `observed`, `timestamp`.

---

## Per-feature design record

Each feature carries a `design` object recording the agreement reached in the design check-in (see [design-consensus.md](design-consensus.md#per-feature-design-check-in-phase-6)):

```json
"design": {
  "status": "agreed",
  "risk": "escalated",
  "summary": "Import runs in the main process via IPC; size is checked before reading so oversized files never load. Chosen over renderer-side reading (would widen the renderer's file access).",
  "open_questions": ["Should .pdf import be planned as a follow-up feature?"],
  "decision_refs": ["D-002"]
}
```

| Field | Values | Meaning |
|-------|--------|---------|
| `status` | `pending`, `agreed` | `agreed` only after the developer explicitly approved the played-back design. |
| `risk` | `light`, `escalated` | Light check-in vs. full protocol (personas, divergence, playback). |
| `summary` | string | The agreed approach in a few lines, including the main alternative rejected. |
| `open_questions` | array of strings | Unresolved items. One that blocks progress also goes in `blocker`. |
| `decision_refs` | array of `D-NNN` IDs | Entries in `docs/DECISION_LOG.md` that explain how this design was reached (generated harness). |

Rules:

- A feature may not move from `todo` to `in_progress` unless `design.status` is `agreed`.
- The agent never sets `agreed` on its own judgment; it records the developer's approval.
- A feature with no `design` object (harness generated before this field existed) is treated as `pending` if it is `todo`. Features already past `todo` are not retroactively gated.

---

## `verification` vs `evidence[]` — distinct sets

These are **not** a rollup of each other.

- `verification.commands` and `verification.manual_checks` are the **planned** checks — the recipe describing how the feature is meant to be verified. Defined at planning time (Phase 2); may exist before any check has run.
- acceptance-criterion `evidence[]` holds the **recorded results** of checks that actually ran, mapped to the specific criterion they prove.

A planned check in `verification` with **no corresponding evidence entry is unrun**, never a pass. `verification.last_verified_at` records the last time the planned set was executed; it does **not** imply any criterion passed.

---

## v1 → v2 migration

Migration from the v1 schema (`features[]` with `status` ∈ `pass|partial|todo|fail`, a free-text `evidence` string, and no acceptance criteria) is **inherently lossy**: there are no acceptance criteria to map recorded results onto.

| v1 status | v2 result |
|-----------|-----------|
| `pass` | `implemented`, **not** `verified`, with a single open acceptance item: `"acceptance criteria unknown — re-derive and re-verify"` |
| `partial` | `in_progress` |
| `todo` | `todo` |
| `fail` | `blocked` (record the failure in `blocker`) |

Rules:

- Never silently promote v1 `pass` to v2 `verified`.
- Preserve the v1 free-text `evidence` string as a **note** on the feature; do **not** promote it into structured `evidence[]` until a real check reruns and produces a proper evidence object.
- Set `schema_version: 2` and add the `acceptance_criteria`, `verification`, `design`, and `blocker` fields with safe defaults (`design.status` is `pending`).
- Reconcile against the working tree per Phase 0.5 before trusting any migrated status.
