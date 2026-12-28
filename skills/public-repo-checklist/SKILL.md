---
name: public-repo-checklist
description: Review a repository before making its source public or opening it to contributors. Audit publication risks, propose and verify approved local fixes, and report readiness. Use for open-source readiness or a public repo checklist.
---

# Public repository checklist

Assess what a stranger could retrieve and what would happen if they followed
the README. Publishing source and operating a public service are separate decisions.

## Establish the target

Identify the audience, supported use and intended publication surface. By default
review HEAD and reachable history, inventory other refs that might ship, and
report pending changes separately. For a snapshot-only release, assess the
actual export and state that history is excluded. Ask only if ambiguity affects
the verdict or authorization.

Record the revision, branch, staged and unstaged paths, and untracked files
before editing. Useful starting points include `git status --short --branch`,
`git ls-files`, `git rev-parse --is-shallow-repository` and
`git for-each-ref --format='%(refname)'`. Local refs can be stale. Check remote
coverage read-only where accessible. Avoid printing remote URLs with credentials.

## Audit

Use evidence from the target revision. Mark each area **pass**, **finding**,
**unverified** or **out of scope**, with a reason. Keep sensitive values out of
tool output, patches shown to the user and reports. Use redacted scanner output
and file names or counts before inspecting content.

1. **History and privacy.** Scan the proposed refs for secrets using an available
   local scanner, for example `gitleaks git --redact --log-opts="--all" .` for
   all local refs. Check current files separately. Review commit messages,
   author and committer identities, and tag annotations for unintended disclosures.
   Distinguish deliberate public attribution from personal details. A shallow
   clone, failed scan or missing refs limit what can be verified.
2. **Files that ship.** Compare tracked and packaged files against ignore rules.
   Inspect logs, caches, databases, exports, environment files, agent state and
   internal plans. Keep intentional examples, templates and contributor guidance.
   Inventory historical filenames across proposed refs before choosing suspect
   paths. For all local refs, `git log --all --full-history -m --no-renames --name-only --format= -z`
   includes deleted names and both sides of renames. Filter the NUL-separated
   results locally and deduplicate before reporting safe names. Trace candidates
   with `git log --all --format=%h -- path`. Mark incomplete coverage unverified.
   Ignoring a file leaves tracked and historical copies intact.
3. **Rights and licensing.** Compare the owner's intended terms with the license,
   README, package manifests and bundled assets or datasets. Flag uncertain
   rights and missing attribution for owner review. Distinguish public viewing
   from a promise of open-source reuse.
4. **Runtime defaults.** Compare launchers, examples and actual defaults for
   listeners, proxies, authentication, TLS verification and untrusted inputs.
   For a local demo check loopback bindings, shared state and warnings about
   exposing the UI or API. Evaluate the advertised use case.
5. **Outbound data.** Trace which settings enable providers, fallbacks, telemetry
   and evaluation. Identify who receives queries, prompts, tool results or user
   files, what persists and which calls cost money. Check example configs for
   accidental opt-ins and explain missing-key behavior.
6. **First run.** Inspect commands before executing them. In an isolated clean
   copy of the target without inherited credentials or user data, try the
   documented core flow with synthetic inputs. Check links, prerequisites,
   optional services and whether cleanup preserves user data. Use mocks for
   paid providers. Skip unsafe commands and record the gap.
7. **Dependencies and CI.** Discover the project's own locked install, tests,
   lint, build and dependency checks. Review workflow permissions, third-party
   pins and whether untrusted contributions can access secrets or publish.
   Record actual outcomes and distinguish unrelated baseline failures.
8. **Publication settings.** Check relevant branch and tag rules, release
   permissions, published artifacts and the private reporting route. Compare
   hosting settings with workflow assumptions. A workflow file alone cannot
   confirm that a hosting rule is enabled.

## Decide and verify

Lead with the verdict and exact target. **Needs fixes** takes precedence when
there is a confirmed blocker, including sensitive content in reachable history.
Otherwise use **Unable to verify** if essential evidence is missing, even when
the visible tree looks clean. Use **Ready** only for the checked scope when
essential checks passed. Separate optional improvements from blockers.

List blockers first. For each finding give a safe path or short revision,
consequence, proposed change and verification step. Summarize covered refs,
commands and results, skipped checks and residual risks. If a credential may
have leaked, advise the owner privately to revoke or rotate it promptly.
Removing a current copy cannot invalidate a credential.

Stop after reporting for audit-only requests. For remediation, use existing
authorization or ask which proposed local fixes to apply. Preserve unrelated
edits, the index and user data. Leave license decisions, credential rotation,
history rewrites, pushes, repository settings and publication to the owner.

Review the resulting diff, repeat affected checks and report what changed.
Label results for a repaired working copy separately from HEAD or remote refs.
Never clear a historical finding solely because a local retest passed.
