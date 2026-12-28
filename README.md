# agent-harness-skills

Agent skills by Sughosh Divanji, packaged as a versioned plugin that Claude Code, Cursor, and any agent supported by the [skills CLI](https://github.com/vercel-labs/skills) can install and update.

| Skill | What it does |
|--------|--------------|
| [`generate-agent-harness`](skills/generate-agent-harness/SKILL.md) | Scaffolds a Claude Code agent harness and can drive a project to an evidence-verified deliverable. In greenfield and brownfield runs it brainstorms product and architecture with you like a teammate and builds only after you agree on the design. |
| [`public-repo-checklist`](skills/public-repo-checklist/SKILL.md) | Reviews source publication risks, reports blockers and verifies approved local fixes. Works without a generated harness. |

Both skills ship in the `generate-agent-harness` plugin. In Codex, try
`$public-repo-checklist Audit this repository before I make it public. Report only.`
To address findings, specify which fixes to apply and ask for a new verdict.
The skill leaves publication and changes to Git history to you.

See the [changelog](CHANGELOG.md) for version details.

## Install and update

### Claude Code

```bash
claude plugin marketplace add sdivanji88/agent-harness-skills
claude plugin install generate-agent-harness@agent-harness-skills
```

Update to the latest release:

```bash
claude plugin update generate-agent-harness@agent-harness-skills
```

Claude Code installs a new copy only when the plugin's `version` changes, which every release does. To receive releases automatically, turn on auto-update for the `agent-harness-skills` marketplace in `/plugin`.

### Cursor

Add this repository as a plugin source (`https://github.com/sdivanji88/agent-harness-skills`) from **Customize → Plugins**, or import it into a team marketplace with **Import from Repo**, then install `generate-agent-harness`. Cursor reads `.cursor-plugin/plugin.json`. On a team marketplace, turn on **Auto Refresh** to pick up each release, or click **Refresh**.

### Any agent via the skills CLI (Codex, Copilot, Gemini CLI, and others)

```bash
npx skills add sdivanji88/agent-harness-skills
npx skills update
```

## Versioning

Releases follow [Semantic Versioning](https://semver.org/). For a skill that generates files into your project, the version numbers mean:

- **Major:** breaks a contract of the generated harness, such as a `feature_list.json` or manifest schema change without migration, or renaming or removing a generated file, agent, skill, or mode.
- **Minor:** adds behavior that existing harnesses keep working with, such as a new phase, template, agent, or skill.
- **Patch:** fixes and wording changes that do not change what gets generated in a meaningful way.

The version lives in `.claude-plugin/plugin.json` (the source of truth), `.cursor-plugin/plugin.json`, and `metadata.version` in [`SKILL.md`](skills/generate-agent-harness/SKILL.md). Generated harnesses record it as `generator_version` in `.claude/harness-manifest.json`. Every release is a `vX.Y.Z` git tag with a GitHub Release whose notes come from the changelog.

## Releasing (maintainers)

1. While working, add entries under `## [Unreleased]` in [CHANGELOG.md](CHANGELOG.md).
2. Run `scripts/release.sh patch|minor|major` (or an explicit `X.Y.Z`). It bumps every version location, moves the Unreleased entries under the new version, runs the tests and the version check, and commits `chore(release): vX.Y.Z`.
3. Push and merge to `main`. The [Release workflow](.github/workflows/release.yml) tags `vX.Y.Z` and publishes the GitHub Release.

CI fails a pull request that changes plugin content (`skills/`, `.claude-plugin/`, `.cursor-plugin/`) without bumping the version, because Claude Code users would not receive the change otherwise. It also runs the skill tests, checks that all version locations agree, and runs `claude plugin validate --strict`.

Before enabling releases, protect `main` against force pushes and deletion. Require reviewed pull requests and passing CI, including review of changes to workflows and release tooling. Restrict creation of `v*` tags to trusted release automation and maintainers, and block tag updates and deletion. Allow the publisher to create annotated tags. These rules protect the interval between the final tag check and publication.

The initial push that creates main runs CI only. On subsequent pushes, the Release workflow repeats CI on the exact main commit. Only the publisher gets write access. It leaves a published version alone on subsequent pushes and stops on drafts, lookup failures or conflicting unpublished tags. Inspect the run and resolve any conflict before retrying.

To recover a missing GitHub Release, run **Release** manually from `main` with an existing `vX.Y.Z` tag on main's history. Recovery checks the tagged version, runs its tests read-only and uses its changelog. Manual runs never create or move tags.

## Updating CI dependencies

[CI](.github/workflows/ci.yml) scans all fetched Git history with Gitleaks and redacts findings. The `ubuntu-24.04` runner image still receives updates, so preinstalled tools and system libraries can change between runs.

- Verify each action's upstream release tag, then update the full commit SHA and version comment everywhere it appears in [.github/workflows](.github/workflows). Check that exact Python and Node patch releases are available for Ubuntu 24.04 x64.
- Update the GitHub CLI version and SHA-256 in the Release workflow together. Verify the Linux amd64 archive against the [upstream release](https://github.com/cli/cli/releases).
- Update the Gitleaks version and SHA-256 together. Verify the Linux x64 archive against the [upstream release](https://github.com/gitleaks/gitleaks/releases).
- From the repository root, run `npm install --prefix .github/ci --registry=https://registry.npmjs.org --save-dev --save-exact --package-lock-only @anthropic-ai/claude-code@X.Y.Z` with the chosen version. Review and commit both JSON files. Test in a clean checkout with `npm ci --prefix .github/ci` followed by `.github/ci/node_modules/.bin/claude plugin validate --strict .`.

Run `actionlint` and check the pull request's CI results before merging upgrades.

## Repository layout

```text
.claude-plugin/plugin.json        Claude Code plugin manifest (version source of truth)
.claude-plugin/marketplace.json   Makes this repo a Claude Code marketplace named agent-harness-skills
.cursor-plugin/plugin.json        Cursor plugin manifest
skills/generate-agent-harness/    The skill: SKILL.md, reference/, templates/, examples/, tests/
scripts/version.py                Check, bump, and print release notes for the version
scripts/release.sh                Local release preparation
CHANGELOG.md                      Release notes, one section per version
```

## License

[MIT](LICENSE)
