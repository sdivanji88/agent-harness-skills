#!/usr/bin/env python3
"""Automated validation for the generate-agent-harness skill.

Renders every template with a fixture substitution set into a temp dir, then
asserts the invariants from IMPLEMENTATION.md's "Automated validations". Pure
bash + python3 (no jq). Exits non-zero if any check fails.

Run via tests/run.sh (or `python3 tests/harness_checks.py`).
"""
from __future__ import annotations
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES = os.path.join(SKILL_DIR, "templates")

# Fixture substitution set — one concrete value per placeholder.
SUBS = {
    "PROJECT_NAME": "demo-app",
    "PROJECT_INTENT": "A demo project used to self-test the harness.",
    "USER_STORY": "As a user I want to process input so that I get output.",
    "PERFORMANCE_TARGETS": "p99 < 200ms",
    "SCALE_TARGETS": "1k rps",
    "TECH_STACK": "Python 3.12",
    "DEPLOYMENT": "Docker on a VM",
    "INSTALL_COMMAND": "pip install -e .",
    "BUILD_COMMAND": "python -m build",
    "TEST_COMMAND": "pytest -q",
    "INTEGRATION_COMMAND": "pytest -m integration",
    "SMOKE_COMMAND": "printf 'hi' | demo process",
    "UI_TEST_COMMAND": "npx playwright test",
    "LINT_COMMAND": "ruff check .",
    "SECURITY_COMMAND": "pip-audit",
    "RUN_COMMAND": "python -m demo",
    "SERVICES_LIST": "- api",
    "DEPENDENCIES": "- fastapi",
    "KEY_FILES": "- src/demo/__main__.py",
    "GOTCHAS": "- none known",
    "CURRENT_DATE": "2026-07-25T00:00:00Z",
    "GENERATOR_VERSION": "2.0.0-test",
    "MANAGED_FILES": "[]",
}

PLACEHOLDER_RE = re.compile(r"\{\{[^}]*\}\}")
# A real template placeholder is two braces followed by a letter ({{TEST_COMMAND}},
# {{TODO...}}). This deliberately does NOT match a script's own literal brace
# patterns (e.g. a grep regex like {{[^}]*}}), which are not placeholders.
EXEC_LEFTOVER_RE = re.compile(r"\{\{[A-Za-z]")
EXECUTABLE_SUFFIXES = (".sh",)
EXECUTABLE_BASENAMES = {"feature_list.json", "harness-manifest.json"}

ALLOWED_FEATURE = {"todo", "in_progress", "implemented", "verifying", "verified", "blocked", "deferred"}
ALLOWED_AC = {"pending", "pass", "fail", "blocked"}
ALLOWED_DESIGN = {"pending", "agreed"}
ALLOWED_RISK = {"light", "escalated"}
DESIGN_SKILL = ".claude/skills/design-consensus/SKILL.md"
WAIT_WHAT_SKILL = ".claude/skills/wait-what/SKILL.md"
DECISION_LOG = "docs/DECISION_LOG.md"
DECISION_REF_RE = re.compile(r"^D-\d{3,}$")

# Feature state machine — allowed transitions (from -> {to}).
TRANSITIONS = {
    "todo": {"in_progress", "deferred"},
    "in_progress": {"implemented", "blocked"},
    "implemented": {"verifying", "blocked"},
    "verifying": {"verified", "blocked"},
    "verified": set(),
    "blocked": {"in_progress", "deferred"},
    "deferred": set(),
}

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, ok, detail))


def render(text: str, subs: dict) -> str:
    def repl(m):
        key = m.group(0)[2:-2]
        return subs.get(key, m.group(0))  # leave unknown placeholders intact
    return PLACEHOLDER_RE.sub(repl, text)


def is_executable_dest(rel: str) -> bool:
    return rel.endswith(EXECUTABLE_SUFFIXES) or os.path.basename(rel) in EXECUTABLE_BASENAMES


def render_all(outdir: str, subs: dict) -> list[str]:
    """Render every *.template into outdir mirroring its path; return dest rels."""
    dests = []
    for root, _dirs, files in os.walk(TEMPLATES):
        for fn in files:
            if not fn.endswith(".template"):
                continue
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, TEMPLATES)[: -len(".template")]
            dest = os.path.join(outdir, rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(src, encoding="utf-8") as fh:
                content = fh.read()
            with open(dest, "w", encoding="utf-8") as fh:
                fh.write(render(content, subs))
            if rel.endswith(".sh"):
                os.chmod(dest, 0o755)  # simulate the generator's chmod +x
            dests.append(rel)
    return dests


def ac_pass_has_evidence(ac: dict) -> bool:
    if ac.get("status") != "pass":
        return True
    for e in ac.get("evidence", []):
        if e.get("type") == "command" and e.get("exit_code") == 0:
            return True
        if e.get("type") == "manual" and e.get("observed"):
            return True
    return False


def main() -> int:
    outdir = tempfile.mkdtemp(prefix="harness-test-")
    try:
        dests = render_all(outdir, SUBS)

        # 1. No unresolved placeholder in executable files; docs may retain markers.
        exec_leftovers = []
        for rel in dests:
            path = os.path.join(outdir, rel)
            with open(path, encoding="utf-8") as fh:
                left = EXEC_LEFTOVER_RE.findall(fh.read())
            if left and is_executable_dest(rel):
                exec_leftovers.append(f"{rel}: {len(left)} placeholder(s)")
        check("no placeholders in executable files", not exec_leftovers, "; ".join(exec_leftovers))

        # 2. Generated JSON parses + feature schema v2.
        schema_ok, schema_detail = True, ""
        try:
            fl = json.load(open(os.path.join(outdir, "feature_list.json")))
            json.load(open(os.path.join(outdir, ".claude/harness-manifest.json")))
            if fl.get("schema_version") != 2:
                schema_ok, schema_detail = False, "feature_list schema_version != 2"
            for feat in fl.get("features", []):
                if feat.get("status") not in ALLOWED_FEATURE:
                    schema_ok, schema_detail = False, f"bad feature status {feat.get('status')!r}"
                design = feat.get("design")
                if not isinstance(design, dict) or design.get("status") not in ALLOWED_DESIGN \
                        or design.get("risk") not in ALLOWED_RISK \
                        or not isinstance(design.get("open_questions"), list) \
                        or not isinstance(design.get("decision_refs"), list):
                    schema_ok, schema_detail = False, f"bad or missing design object {design!r}"
                for ac in feat.get("acceptance_criteria", []):
                    if ac.get("status") not in ALLOWED_AC:
                        schema_ok, schema_detail = False, f"bad AC status {ac.get('status')!r}"
        except Exception as e:
            schema_ok, schema_detail = False, str(e)
        check("generated JSON parses + matches v2 schema", schema_ok, schema_detail)

        # 3. AC 'pass' requires matching evidence (positive + negative).
        no_ev = {"status": "pass", "evidence": []}
        with_cmd = {"status": "pass", "evidence": [{"type": "command", "exit_code": 0}]}
        with_bad = {"status": "pass", "evidence": [{"type": "command", "exit_code": 1}]}
        with_manual = {"status": "pass", "evidence": [{"type": "manual", "observed": "worked"}]}
        rule_ok = (
            not ac_pass_has_evidence(no_ev)
            and not ac_pass_has_evidence(with_bad)
            and ac_pass_has_evidence(with_cmd)
            and ac_pass_has_evidence(with_manual)
            and ac_pass_has_evidence({"status": "pending"})
        )
        check("AC 'pass' requires matching evidence", rule_ok)

        # 4. Render determinism: rendering twice yields identical executable outputs.
        outdir2 = tempfile.mkdtemp(prefix="harness-test2-")
        try:
            render_all(outdir2, SUBS)
            drift = []
            for rel in dests:
                if not is_executable_dest(rel):
                    continue
                a = open(os.path.join(outdir, rel), "rb").read()
                b = open(os.path.join(outdir2, rel), "rb").read()
                if a != b:
                    drift.append(rel)
            check("regeneration is deterministic (executable files)", not drift, "; ".join(drift))
        finally:
            shutil.rmtree(outdir2, ignore_errors=True)

        # 5. All rendered *.sh pass `bash -n`.
        bad_syntax = []
        for rel in dests:
            if rel.endswith(".sh"):
                p = subprocess.run(["bash", "-n", os.path.join(outdir, rel)],
                                   capture_output=True, text=True)
                if p.returncode != 0:
                    bad_syntax.append(f"{rel}: {p.stderr.strip()}")
        check("all generated shell scripts pass bash -n", not bad_syntax, "; ".join(bad_syntax))

        # 6. Scripts referenced by CLAUDE.md exist and are executable.
        claude = open(os.path.join(outdir, "CLAUDE.md"), encoding="utf-8").read()
        refd = sorted(set(re.findall(r"scripts/[A-Za-z0-9_.-]+\.sh", claude)))
        missing = []
        for r in refd:
            p = os.path.join(outdir, r)
            if not (os.path.exists(p) and os.access(p, os.X_OK)):
                missing.append(r)
        check("scripts referenced by CLAUDE.md exist + are executable",
              bool(refd) and not missing, f"referenced={refd} missing={missing}")

        # 6b. CLAUDE.md stays within the 200-line bar and routes work through design consensus.
        n_lines = len(claude.splitlines())
        refs_ok = all(s in claude for s in ("design-consensus", "DECISION_LOG.md", "/wait-what"))
        check("CLAUDE.md is <= 200 lines and references design-consensus, DECISION_LOG, /wait-what",
              n_lines <= 200 and refs_ok, f"lines={n_lines} refs_ok={refs_ok}")

        # 6c. Generated project skills exist, have frontmatter, no leftovers.
        def skill_frontmatter(rel: str, name: str) -> tuple[bool, str, str]:
            path = os.path.join(outdir, rel)
            if not os.path.exists(path):
                return False, "missing", ""
            text = open(path, encoding="utf-8").read()
            fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
            fm_text = fm.group(1) if fm else ""
            has_name = re.search(rf"^name:\s*{re.escape(name)}\s*$", fm_text, re.M) is not None
            has_desc = re.search(r"^description:\s*\S", fm_text, re.M) is not None
            leftovers = EXEC_LEFTOVER_RE.findall(text)
            ok = bool(fm) and has_name and has_desc and not leftovers
            return ok, f"frontmatter={bool(fm)} name={has_name} desc={has_desc} leftovers={len(leftovers)}", fm_text

        dc_ok, dc_detail, _ = skill_frontmatter(DESIGN_SKILL, "design-consensus")
        check("design-consensus skill rendered with valid frontmatter", dc_ok, dc_detail)
        dc_text = open(os.path.join(outdir, DESIGN_SKILL), encoding="utf-8").read() if dc_ok else ""
        check("design-consensus skill appends to the decision log",
              "docs/DECISION_LOG.md" in dc_text and "decision_refs" in dc_text)

        ww_ok, ww_detail, ww_fm = skill_frontmatter(WAIT_WHAT_SKILL, "wait-what")
        user_only = re.search(r"^disable-model-invocation:\s*true\s*$", ww_fm, re.M) is not None
        check("wait-what skill rendered, user-invoked only", ww_ok and user_only,
              f"{ww_detail} user_only={user_only}")

        # 6e. Decision log renders as an append-only doc with the entry format.
        log_path = os.path.join(outdir, DECISION_LOG)
        log_text = open(log_path, encoding="utf-8").read() if os.path.exists(log_path) else ""
        check("DECISION_LOG.md rendered, append-only, premise-first format",
              "Append-only" in log_text and "**Premise:**" in log_text and "## Entries" in log_text)

        # 6f. Shipped examples are consistent: every decision_ref resolves in the example log.
        ex_fl = json.load(open(os.path.join(SKILL_DIR, "examples/example-feature-list.json")))
        ex_log = open(os.path.join(SKILL_DIR, "examples/example-decision-log.md"), encoding="utf-8").read()
        dangling = [f"{f['id']}:{r}" for f in ex_fl["features"]
                    for r in f.get("design", {}).get("decision_refs", [])
                    if not DECISION_REF_RE.match(r) or not re.search(rf"^## {re.escape(r)}\b", ex_log, re.M)]
        check("example decision_refs resolve in example-decision-log.md", not dangling, "; ".join(dangling))

        # 6d. The orchestrator enforces the design gate.
        orch = open(os.path.join(outdir, "agents/orchestrator.md"), encoding="utf-8").read()
        check("orchestrator enforces the design gate",
              "awaiting_design_agreement" in orch and "design.status" in orch)

        # 7. Feature state transitions reject invalid moves.
        valid_moves = [("todo", "in_progress"), ("implemented", "verifying"), ("verifying", "verified"),
                       ("blocked", "in_progress"), ("todo", "deferred")]
        invalid_moves = [("todo", "verified"), ("implemented", "verified"), ("verified", "in_progress"),
                         ("deferred", "in_progress")]
        sm_ok = all(t in TRANSITIONS[f] for f, t in valid_moves) and \
                all(t not in TRANSITIONS[f] for f, t in invalid_moves)
        check("feature state machine rejects invalid transitions", sm_ok)

        # 8. Required hard gates cannot pass when skipped / tool crashes (behavioral).
        # Write the variant INTO outdir/scripts/ so the script's own
        # `cd "$(dirname "$0")/.."` lands in the rendered project root (outdir),
        # exactly as it would in a real generated harness.
        scripts_dir = os.path.join(outdir, "scripts")
        os.makedirs(scripts_dir, exist_ok=True)

        def run_variant(template_rel: str, subs: dict, expect_rc: int) -> tuple[bool, str]:
            src = os.path.join(TEMPLATES, template_rel)
            content = render(open(src, encoding="utf-8").read(), subs)
            fd, path = tempfile.mkstemp(suffix=".sh", dir=scripts_dir)
            os.write(fd, content.encode()); os.close(fd); os.chmod(path, 0o755)
            try:
                p = subprocess.run(["bash", path], capture_output=True, text=True)
                return p.returncode == expect_rc, f"rc={p.returncode} (want {expect_rc})"
            finally:
                os.unlink(path)

        skip = dict(SUBS, TEST_COMMAND="NOT_CONFIGURED", SMOKE_COMMAND="NOT_CONFIGURED",
                    SECURITY_COMMAND="NOT_CONFIGURED")
        t_ok, t_d = run_variant("scripts/test.sh.template", skip, 2)
        s_ok, s_d = run_variant("scripts/smoke.sh.template", skip, 2)
        sec_ok, sec_d = run_variant("scripts/security.sh.template", skip, 3)
        check("unconfigured unit-test gate does not pass", t_ok, t_d)
        check("unconfigured smoke gate does not pass", s_ok, s_d)
        check("security gate with no configured audit is BLOCKED (not pass)", sec_ok, sec_d)

        # 9. A command containing single quotes must survive the render wrapper
        # intact (regression guard for the single-quote corruption bug).
        quoted = dict(SUBS, SMOKE_COMMAND="printf '[%s]' 'a b'")
        src = os.path.join(TEMPLATES, "scripts/smoke.sh.template")
        content = render(open(src, encoding="utf-8").read(), quoted)
        fd, path = tempfile.mkstemp(suffix=".sh", dir=scripts_dir)
        os.write(fd, content.encode()); os.close(fd); os.chmod(path, 0o755)
        try:
            p = subprocess.run(["bash", path], capture_output=True, text=True)
            q_ok = p.returncode == 0 and "[a b]" in p.stdout
            check("single-quoted args in a rendered command are preserved", q_ok,
                  f"rc={p.returncode} stdout={p.stdout!r}")
        finally:
            os.unlink(path)

        # 10. Rendered validate-harness.sh accepts the rendered harness and rejects
        # an invalid design.status. Agents are rendered under agents/ by this test;
        # the generator places them in .claude/agents/, so mirror that first.
        shutil.copytree(os.path.join(outdir, "agents"), os.path.join(outdir, ".claude/agents"),
                        dirs_exist_ok=True)
        vh = os.path.join(outdir, "scripts/validate-harness.sh")
        p = subprocess.run(["bash", vh], capture_output=True, text=True)
        check("rendered validate-harness.sh passes on the rendered harness", p.returncode == 0,
              "; ".join(l for l in p.stdout.splitlines() if l.startswith("✗")))
        fl_path = os.path.join(outdir, "feature_list.json")
        original = open(fl_path, encoding="utf-8").read()
        bad = json.loads(original)
        bad["features"][0]["design"]["status"] = "approved-by-agent"
        with open(fl_path, "w", encoding="utf-8") as fh:
            json.dump(bad, fh)
        try:
            p = subprocess.run(["bash", vh], capture_output=True, text=True)
            check("validate-harness.sh rejects an invalid design.status", p.returncode != 0,
                  f"rc={p.returncode}")
        finally:
            with open(fl_path, "w", encoding="utf-8") as fh:
                fh.write(original)

        # 11. decision_refs must resolve to an entry in docs/DECISION_LOG.md.
        log_path = os.path.join(outdir, DECISION_LOG)
        original_log = open(log_path, encoding="utf-8").read()
        cited = json.loads(original)
        cited["features"][0]["design"]["decision_refs"] = ["D-001"]
        with open(fl_path, "w", encoding="utf-8") as fh:
            json.dump(cited, fh)
        try:
            p = subprocess.run(["bash", vh], capture_output=True, text=True)
            check("validate-harness.sh rejects a decision_ref with no log entry", p.returncode != 0,
                  f"rc={p.returncode}")
            with open(log_path, "a", encoding="utf-8") as fh:
                fh.write("\n## D-001 — Example\n\n- **Premise:** Example premise.\n- **Decision:** Example.\n")
            p = subprocess.run(["bash", vh], capture_output=True, text=True)
            check("validate-harness.sh accepts a decision_ref that resolves", p.returncode == 0,
                  "; ".join(l for l in p.stdout.splitlines() if l.startswith("✗")))
        finally:
            with open(fl_path, "w", encoding="utf-8") as fh:
                fh.write(original)
            with open(log_path, "w", encoding="utf-8") as fh:
                fh.write(original_log)

    finally:
        shutil.rmtree(outdir, ignore_errors=True)

    # Report
    passed = sum(1 for _n, ok, _d in results if ok)
    for name, ok, detail in results:
        mark = "✓" if ok else "✗"
        line = f"{mark} {name}"
        if detail and not ok:
            line += f"\n    {detail}"
        print(line)
    print(f"\n{passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
