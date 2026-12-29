#!/usr/bin/env python3
"""Single tool for the plugin version. Python 3 stdlib only.

Both plugins share a release version with the harness skill and changelog.

Commands:
  current                 print the current version
  check [--base REF]      verify all versions agree and the CHANGELOG has the
                          current version; with --base, also require a version
                          bump if plugin content changed since REF and REF's
                          version is already tagged (released)
  bump PART|X.Y.Z         PART is major|minor|patch; rewrites every version
                          location and moves CHANGELOG "Unreleased" entries
                          under the new version
  notes [X.Y.Z]           print the CHANGELOG section for a version (release body)
"""
from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARNESS = "plugins/generate-agent-harness/"
CHECKLIST = "plugins/public-repo-checklist/"
CLAUDE_MANIFEST = HARNESS + ".claude-plugin/plugin.json"
CURSOR_MANIFEST = HARNESS + ".cursor-plugin/plugin.json"
SKILL_MD = HARNESS + "skills/generate-agent-harness/SKILL.md"
CHANGELOG = "CHANGELOG.md"
# A change under these paths ships to users, so it needs a version bump.
MANIFESTS = (CLAUDE_MANIFEST, CURSOR_MANIFEST,
             CHECKLIST + ".claude-plugin/plugin.json", CHECKLIST + ".cursor-plugin/plugin.json")
PLUGIN_PATHS = ("plugins/", "skills/", ".claude-plugin/", ".cursor-plugin/")

SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
# A CHANGELOG section ends at the next version heading or the link references.
SECTION_END = r"(?=^## \[|^\[[^\]]+\]:|\Z)"
COMPARE_URL = "https://github.com/sdivanji88/agent-harness-skills/compare"
SKILL_VERSION_RE = re.compile(r'^(  version:\s*)"?([^"\n]*)"?\s*$', re.M)


def path(rel: str) -> str:
    return os.path.join(ROOT, rel)


def read(rel: str) -> str:
    with open(path(rel), encoding="utf-8") as fh:
        return fh.read()


def write(rel: str, text: str) -> None:
    with open(path(rel), "w", encoding="utf-8") as fh:
        fh.write(text)


def manifest_version(rel: str) -> str | None:
    return json.loads(read(rel)).get("version")


def skill_frontmatter(text: str) -> tuple[int, int]:
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise SystemExit(f"{SKILL_MD}: missing YAML frontmatter")
    return m.start(1), m.end(1)


def skill_version() -> str | None:
    text = read(SKILL_MD)
    start, end = skill_frontmatter(text)
    fm = text[start:end]
    meta = re.search(r"^metadata:\n((?:  .*\n?)*)", fm, re.M)
    if not meta:
        return None
    m = SKILL_VERSION_RE.search(meta.group(1))
    return m.group(2) if m else None


def changelog_section(version: str) -> str | None:
    text = read(CHANGELOG)
    m = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?){SECTION_END}", text, re.M | re.S)
    return m.group(1).strip() if m else None


def current() -> str:
    v = manifest_version(CLAUDE_MANIFEST)
    if not v or not SEMVER_RE.match(v):
        raise SystemExit(f"{CLAUDE_MANIFEST}: version {v!r} is not X.Y.Z")
    return v


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def manifest_at(ref: str) -> str:
    # Older releases shipped one plugin at the repository root.
    if git("ls-tree", "--name-only", ref, "--", "plugins"):
        return CLAUDE_MANIFEST
    return ".claude-plugin/plugin.json"


def version_at(ref: str) -> str | None:
    try:
        return json.loads(git("show", f"{ref}:{manifest_at(ref)}")).get("version")
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        return None


def is_tagged(version: str) -> bool:
    return subprocess.run(["git", "rev-parse", "-q", "--verify", f"refs/tags/v{version}"],
                          cwd=ROOT, capture_output=True).returncode == 0


def as_tuple(v: str) -> tuple[int, int, int]:
    return tuple(int(x) for x in SEMVER_RE.match(v).groups())  # type: ignore[union-attr]


def cmd_check(base: str | None, *, legacy: bool = False) -> int:
    v = current()
    problems = []
    manifests = MANIFESTS[:2] if legacy else MANIFESTS
    versions = [(rel, manifest_version(rel)) for rel in manifests[1:]]
    versions.append((f"{SKILL_MD} metadata.version", skill_version()))
    for label, found in versions:
        if found != v:
            problems.append(f"{label} is {found!r}, expected {v!r} (from {CLAUDE_MANIFEST})")
    if changelog_section(v) is None:
        problems.append(f"{CHANGELOG} has no '## [{v}]' section")

    if base:
        changed = [f for f in git("diff", "--name-only", f"{base}...HEAD").splitlines()
                   if f.startswith(PLUGIN_PATHS)]
        old = version_at(base)
        if changed and old and SEMVER_RE.match(old):
            if as_tuple(v) < as_tuple(old):
                problems.append(f"version went backwards: {v} is lower than {old} on {base}")
            # An untagged version on base is still unreleased, so more changes can join it.
            elif v == old and is_tagged(old):
                problems.append(
                    f"plugin content changed since {base} ({len(changed)} file(s), e.g. {changed[0]}) "
                    f"but version is still {v}, which is already released as v{v}; "
                    f"run scripts/release.sh patch|minor|major")

    for p in problems:
        print(f"✗ {p}")
    if problems:
        return 1
    print(f"✓ version {v} is consistent across manifests, SKILL.md, and CHANGELOG")
    return 0


def cmd_bump(target: str) -> int:
    old = current()
    major, minor, patch = as_tuple(old)
    new = {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0",
           "patch": f"{major}.{minor}.{patch + 1}"}.get(target, target)
    if not SEMVER_RE.match(new) or as_tuple(new) <= as_tuple(old):
        raise SystemExit(f"new version {new!r} must be X.Y.Z and greater than {old}")

    log = read(CHANGELOG)
    m = re.search(rf"^## \[Unreleased\][^\n]*\n(.*?){SECTION_END}", log, re.M | re.S)
    if not m or not m.group(1).strip():
        raise SystemExit(f"{CHANGELOG}: add entries under '## [Unreleased]' before bumping")
    today = datetime.date.today().isoformat()
    log = log[:m.start()] + f"## [Unreleased]\n\n## [{new}] - {today}\n\n{m.group(1).strip()}\n\n" + log[m.end():]
    log, n = re.subn(r"^\[Unreleased\]:.*$",
                     f"[Unreleased]: {COMPARE_URL}/v{new}...HEAD\n[{new}]: {COMPARE_URL}/v{old}...v{new}",
                     log, count=1, flags=re.M)
    if n != 1:
        log = log.rstrip("\n") + f"\n\n[Unreleased]: {COMPARE_URL}/v{new}...HEAD\n[{new}]: {COMPARE_URL}/v{old}...v{new}\n"
    write(CHANGELOG, log)

    for rel in MANIFESTS:
        text = read(rel)
        text, n = re.subn(r'("version":\s*")[^"]*(")', rf"\g<1>{new}\g<2>", text, count=1)
        if n != 1:
            raise SystemExit(f"{rel}: no version field to update")
        write(rel, text)

    text = read(SKILL_MD)
    start, end = skill_frontmatter(text)
    fm, n = SKILL_VERSION_RE.subn(rf'\g<1>"{new}"', text[start:end], count=1)
    if n != 1:
        raise SystemExit(f"{SKILL_MD}: no metadata.version in frontmatter")
    write(SKILL_MD, text[:start] + fm + text[end:])

    print(f"{old} -> {new}")
    return 0


def cmd_notes(version: str | None) -> int:
    v = version or current()
    section = changelog_section(v)
    if section is None:
        raise SystemExit(f"{CHANGELOG} has no '## [{v}]' section")
    print(section)
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "current":
        print(current())
        return 0
    if cmd == "check":
        base = rest[rest.index("--base") + 1] if "--base" in rest else None
        return cmd_check(base)
    if cmd == "bump" and len(rest) == 1:
        return cmd_bump(rest[0])
    if cmd == "notes":
        return cmd_notes(rest[0] if rest else None)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
