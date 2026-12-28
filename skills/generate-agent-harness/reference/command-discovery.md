# Command discovery, selection, safety, and validation tiers

Commands written into `CLAUDE.md`, `scripts/*.sh`, or `feature_list.json.verification` must be **discovered or explicitly selected** and carry a validation result. Never guess a command from a broad stack name and write it into an executable file unverified.

---

## Brownfield command discovery

Prefer commands already encoded by the repository, in this order of authority:

- **Node/TS:** `package.json` `scripts` + the lockfile-selected package manager (`package-lock.json`→npm, `yarn.lock`→yarn, `pnpm-lock.yaml`→pnpm, `bun.lockb`→bun). Run scripts through that manager (`npm run <script>`).
- **Python:** `pyproject.toml` (`[tool.*]`, `[project.scripts]`), `tox.ini`, `noxfile.py`, existing `Makefile` targets. Detect the environment manager (`poetry`, `uv`, `pdm`, `hatch`, plain `venv`) from lockfiles/config.
- **Go:** `go.mod` plus existing Make/Task targets.
- **Rust:** `Cargo.toml` aliases (`[alias]` in `.cargo/config.toml`) and workspace configuration.
- **JVM:** Gradle/Maven wrappers (`./gradlew`, `./mvnw`) and their declared tasks.
- **CI fallback:** when local project commands are ambiguous, read `.github/workflows/*`, `.gitlab-ci.yml`, etc. — the commands CI actually runs are authoritative.

Rules:

- Do **not** assume a tool is installed because a language is present.
- Do **not** replace project-native commands with generic global commands (`ruff check .` when the repo drives lint through `tox -e lint`).
- Record a missing tool as a **blocker with remediation**, never as a passing check.

---

## Greenfield toolchain selection

1. Select a maintained project generator or minimal native layout appropriate to the confirmed requirements.
2. Use the lockfile/package manager selected for the project.
3. Add only dependencies needed by an accepted feature.
4. Pin or lock dependency resolution using the ecosystem's normal mechanism.
5. Record why each direct dependency exists (in `docs/PROJECT_SPEC.md` or the plan).
6. Validate every generated command before writing it into `CLAUDE.md` or a gate script (tiers below).

Installation is **setup, not a build**. Keep install, build, lint, unit, integration, smoke, UI, and security commands distinct — do not collapse them into one line.

### Generic starting points (fallback only)

Use this table only to *propose* a starting command for greenfield selection, then validate it. It is not a substitute for discovery on brownfield projects.

| Stack | Install | Lint | Test (unit) | Integration | Build | Run |
|-------|---------|------|-------------|-------------|-------|-----|
| Python | `pip install -e .` / `uv sync` | `ruff check . && mypy .` | `pytest -m "not integration"` | `pytest -m integration` | `python -m build` | `python -m {{pkg}}` |
| Node/TS | `npm ci` | `eslint . && tsc --noEmit` | `vitest run` / `jest` | `playwright test` | `npm run build` | `npm run dev` |
| Go | `go mod download` | `golangci-lint run` | `go test ./...` | `go test -tags=integration ./...` | `go build ./...` | `go run .` |
| Rust | `cargo fetch` | `cargo clippy -- -D warnings` | `cargo test` | `cargo test --features integration` | `cargo build --release` | `cargo run` |

---

## Command safety

- Treat manifest-derived commands and user input as **untrusted text** until reviewed.
- Never interpolate arbitrary values directly into executable shell templates. Quote paths and values safely (`"$VAR"`, arrays for arg lists).
- Do not execute repository scripts that request secrets or perform external mutation without **surfacing that effect** to the user first.
- Record missing tools as blockers with remediation, not as passing checks.

---

## Command validation tiers

"Run every command successfully before writing it" is the goal, but installation is not a build and some commands cannot be safely run at scaffold time. Validate in tiers and **record the tier reached** for each command.

### Tier 1 — verify now (cheap, read-only)

Confirm the tool exists and the invocation parses: `--version` / `--help`, `bash -n` for generated scripts, dry-run or `--check` flags, config parsing. **Required before any command is written into an executable file.**

### Tier 2 — run now when safe and bounded

Unit tests, linters, type checks, and the smoke test against a local entry point. Run these during generation when the toolchain is present. A Tier 2 command that fails is a **blocker**, not a silent pass.

### Tier 3 — validated at first use

Commands that mutate external state, require credentials/services, or are expensive (deploy, publish, service-dependent integration). Record them with status `validated-at-first-use`; **never** mark them `pass` until they actually execute.

### Summary

| Tier | When | Examples | If it fails |
|------|------|----------|-------------|
| 1 | Before writing to any executable file | `--version`, `bash -n`, `--check` | blocker |
| 2 | During generation, toolchain present | unit tests, lint, type-check, smoke | blocker |
| 3 | At first real use | deploy, publish, external integration | stays `validated-at-first-use` until run |
