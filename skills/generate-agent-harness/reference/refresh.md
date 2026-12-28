# Safe generation and refresh

Refresh upgrades an existing harness **without destroying user-authored content**. It is driven by a manifest and deterministic hashing.

---

## Harness manifest

Written to `.claude/harness-manifest.json` during Phase 4. It records:

- Harness **schema** and **generator** version.
- Managed file **paths**.
- The **normalized hash** of the last generated content for each file.
- Whether each file is **fully generated** or contains **managed sections** (mixed ownership).
- Generation **timestamp**.

Shape:

```json
{
  "schema_version": 1,
  "generator_version": "2.0.0",
  "generated_at": "2026-07-25T00:00:00Z",
  "files": [
    {
      "path": "CLAUDE.md",
      "ownership": "fully-generated",
      "hash": "sha256:...",
      "managed_sections": []
    },
    {
      "path": "docs/PROJECT_SPEC.md",
      "ownership": "managed-sections",
      "hash": "sha256:...",
      "managed_sections": ["<!-- harness:begin commands -->..<!-- harness:end commands -->"]
    }
  ]
}
```

`ownership` is `fully-generated` or `managed-sections`. Append-only logs (`claude-progress.md`, `docs/DECISION_LOG.md`) and runtime evidence (`logs/`, `feature_list.json` once features have real evidence) are **never** listed as fully-generated overwrite targets.

---

## Deterministic hashing

Hash-based change detection only works if regeneration is **deterministic**: the same inputs must produce byte-identical output. Volatile fields would otherwise make every file look modified.

Before hashing, **normalize**:

- Mask volatile fields to a stable placeholder: `{{CURRENT_DATE}}`, any embedded timestamps, `generated_at`, `generator_version`, and environment-derived values.
- Alternatively, hash only the explicitly delimited generated regions (`<!-- harness:begin X -->` … `<!-- harness:end X -->`).

The **stored hash and the comparison hash must use the same normalization.** Otherwise idempotent refresh will report spurious conflicts.

---

## Refresh algorithm

1. **Compute** desired output for every managed file — without writing.
2. **Compare** current files with recorded (normalized) hashes.
3. **Freely replace** only files that are unchanged since generation **and** fully generated.
4. **Update only the explicitly delimited generated sections** in mixed-ownership files; leave the rest.
5. If a managed file **changed outside a generated section**, preserve it and **report a conflict** (do not overwrite).
6. **Never** overwrite append-only logs or runtime evidence.
7. **Validate** the proposed output (`scripts/validate-harness.sh`, JSON parse, `bash -n`).
8. Show a concise **create / update / skip / conflict** summary.
9. **Write atomically** (write to temp, then move into place).
10. Display the resulting **Git diff**.

If an old harness lacks a manifest, treat **all** existing files as user-authored during the first refresh — create missing files, and for anything that already exists, diff and report rather than overwrite. The first refresh then writes a manifest so subsequent refreshes can be precise.

## Idempotency contract

- Regenerating unmodified output twice produces identical normalized hashes.
- Refresh on an unmodified harness is a no-op (all files "skip").
- Refresh preserves modified files (reported as conflicts) and append-only files (never touched).
