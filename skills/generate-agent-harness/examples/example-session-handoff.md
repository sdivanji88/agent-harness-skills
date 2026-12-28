# Session Handoff — project-06

> Read this at the start of every session. Update it before ending every session.

**Last updated:** 2026-07-24T17:00:00Z

---

## What was accomplished

- **F-001 Window launch** — verified (unit test + manual launch; evidence in feature_list.json).
- **F-002 Document import** — verified (import + oversized-file rejection tested).
- **F-004 Grounded Q&A** — implemented and partially verified: AC-005 (answer with citation) passes; **AC-006 (no fabricated citation on unsupported questions) fails** and needs a developer fix.

## What remains

- **F-003 Text indexing** — implemented; needs the chunk-boundary test (AC-004) written and run before it can verify.
- **F-004** — fix AC-006, then retest the full `qa.spec.ts`.
- **F-006 Clean-state reset** — not started (todo).
- **F-007 Semantic search** — deferred (out of scope this delivery).

## Blockers / decisions made

- **Blocker (F-005 Feedback):** storage model undecided — local-only vs backend sync. Needs a product decision before implementing persistence. Recorded in `feature_list.json.blocker`.
- **Blocker (security gate):** `scripts/security.sh` returns BLOCKED — dependency-audit policy not configured. This is **not** a pass; must be resolved before completion.
- **Decision:** keyword retrieval accepted for v1; semantic search deferred to F-007.

## Files modified

**Feature F-004 (Q&A):**
- src/services/qa-service.ts — retrieval scoring + confidence
- tests/qa.spec.ts — added citation + no-support cases (no-support currently failing)

## Gate snapshot (this session)

- `npm run test` → exit 1 (AC-006 failing)
- `bash scripts/smoke.sh` → exit 0
- `bash scripts/security.sh` → exit 3 (BLOCKED — audit unconfigured)
- `bash scripts/architecture-review.sh` → exit 0 (LLM audit SKIPPED, claude CLI absent)

## Next session — start here

Fix F-004 AC-006 first (stop the fabricated citation on unsupported questions), rerun `qa.spec.ts`, then write AC-004 for F-003. Do not mark anything `verified` without rerun evidence. Resolve the two blockers with the user when available.
