# Public repository checklist

Help a maintainer decide whether to publish source code, fix approved issues
and see what remains uncertain. A local demo can be ready for public source
distribution while still requiring a trusted machine.

## Approaches

- Audit only gives a quick inventory but leaves fixes and retesting to the owner.
- **Audit and remediate (selected)** covers the repeated preparation work across
  the four repositories while leaving publication decisions with the owner.
- End-to-end publication adds remote changes and history management beyond
  the selected scope.

## Workflow

1. Identify the intended audience, supported use, target revision, available
   refs and local edits. Keep unpublished changes separate from committed evidence.
2. Review Git history and identity, tracked artifacts, licensing, security
   defaults, outbound data flows, fresh-clone setup, dependencies and CI,
   and publication settings. Apply checks to the stack and intended use.
   Distinguish useful contributor guidance from private notes. Check whether
   ignored files remain tracked or appear in earlier revisions.
3. Report blockers first. Give each finding a redacted location, consequence,
   proposed fix and verification step. Mark unavailable checks as unverified.
   Respect audit-only requests and apply only authorized local fixes.
4. Preserve local work and user data. Leave license choice, credential rotation,
   history rewriting, pushes, hosting settings and publication to the owner.
5. Retest affected paths and verify the documented first run in isolation where
   feasible. Use synthetic data and avoid paid calls. Return a readiness verdict
   with evidence, remaining risks and any gaps that prevent a confident decision.

## Packaging and acceptance

Use a portable Markdown skill at `skills/public-repo-checklist/SKILL.md` in the
existing plugin. Update discovery text and the changelog, following the repo's
minor-version policy. No new mandatory tooling or generated harness required.

Validate with Skill Creator and the repository checks. Exercise a historical
log absent from the current tree, an uncommitted personal edit, and a local
demo with optional providers. Verify that the report distinguishes those cases,
preserves the edit and never treats a missing scan as a pass.
