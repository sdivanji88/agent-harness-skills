# Skill validation harness

Automated checks for the `generate-agent-harness` skill. They render every
template with a fixture substitution set into a temp directory and assert the
invariants from `IMPLEMENTATION.md`.

## Run

```bash
bash tests/run.sh
```

Requires `bash` and `python3` only (no `jq`). Exits non-zero if any check fails.

## What is asserted (behaviorally, against rendered output)

- No unresolved template placeholder in executable files (`scripts/*.sh`, `feature_list.json`, `.claude/harness-manifest.json`). Docs may keep instructional markers.
- Generated JSON parses and matches the v2 feature schema (statuses within the allowed sets, and every feature carries a `design` object with allowed `status`/`risk` values).
- An acceptance criterion cannot be `pass` without a matching evidence object (passing `exit_code`, or a manual `observed` outcome).
- Regeneration is deterministic: rendering unmodified templates twice yields byte-identical executable output.
- Every generated shell script passes `bash -n`.
- Every `scripts/*.sh` referenced by the generated `CLAUDE.md` exists and is executable.
- The feature state machine rejects invalid transitions (e.g. `todo -> verified`).
- The generated `CLAUDE.md` is at most 200 lines and routes non-trivial work through the `design-consensus` skill; that skill renders with valid frontmatter and no leftover placeholders; the orchestrator enforces the design gate (`awaiting_design_agreement`).
- The generated harness ships an append-only, premise-first `docs/DECISION_LOG.md` and a user-invoked-only `/wait-what` skill; `CLAUDE.md` and the `design-consensus` skill point at both. Every `decision_refs` ID in the shipped examples resolves to an entry in `examples/example-decision-log.md`.
- The rendered `validate-harness.sh` passes on the rendered harness, fails when a feature's `design.status` is invalid, and fails when a `design.decision_refs` ID has no matching entry in `docs/DECISION_LOG.md` (and passes once it does).
- Required hard gates cannot pass when unconfigured/skipped: `test.sh` and `smoke.sh` exit non-zero when their command is `NOT_CONFIGURED`; `security.sh` exits BLOCKED (not pass) when no audit is configured.

## Out of scope here

The end-to-end fixture scenarios (greenfield build, brownfield baseline, resume,
refresh conflict, missing tooling) from `IMPLEMENTATION.md` require actually
running the harness with live agents and are not part of this static test
suite. Refresh's preserve-modified / preserve-append-only behavior is a property
of the refresh procedure documented in `reference/refresh.md`; the determinism
check here covers the "regenerating unmodified output is stable" precondition it
depends on.
