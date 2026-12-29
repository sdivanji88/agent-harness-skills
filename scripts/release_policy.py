"""Run with python3 -m scripts.release_policy check|publish from trusted main."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from scripts import version

NUMBER = r"(?:0|[1-9][0-9]*)"
TAG = re.compile(rf"v{NUMBER}\.{NUMBER}\.{NUMBER}")


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


def api(path, data=None):
    cmd = ["gh", "api", "repos/{owner}/{repo}/" + path]
    if data is not None:
        cmd.extend(["--method", "POST", "--input", "-"])
    result = subprocess.check_output(cmd, text=True, input=json.dumps(data) if data else None)
    return json.loads(result)


def published(tag):
    # Listing includes drafts with write access. Never interpret a failing GET
    # (including 404) as permission to create a release.
    page = 1
    while True:
        releases = api(f"releases?per_page=100&page={page}")
        require(isinstance(releases, list), "Invalid releases response")
        for release in releases:
            if release["tag_name"] == tag:
                require(release["draft"] is False, "Resolve existing draft first")
                return True
        if len(releases) < 100:
            return False
        page += 1


def check_remote(tag, oid):
    refs = api(f"git/matching-refs/tags/{tag}")
    require(isinstance(refs, list), "Invalid refs response")
    matches = [ref["object"]["sha"] for ref in refs if ref["ref"] == f"refs/tags/{tag}"]
    require(matches == ([oid] if oid else []), "Remote tag changed")


def notes_for(tag, target):
    # Export only data blobs, never a tagged script or symlink. Run the main
    # version checker against these files, even when recovering an older tag.
    with tempfile.TemporaryDirectory() as directory:
        legacy = version.manifest_at(target) != version.CLAUDE_MANIFEST
        manifests = version.MANIFESTS[:2] if legacy else version.MANIFESTS
        files = [version.CHANGELOG, *manifests, version.SKILL_MD]
        for name in files:
            dest = Path(directory, name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            source = name.removeprefix(version.HARNESS) if legacy else name
            dest.write_text(git("cat-file", "blob", f"{target}:{source}") + "\n",
                            encoding="utf-8")
        root = version.ROOT
        try:
            version.ROOT = directory
            require("v" + version.current() == tag, "Manifest disagrees with tag")
            require(version.cmd_check(None, legacy=legacy) == 0, "Inconsistent target versions")
            notes = version.changelog_section(tag[1:])
            require(notes, "Missing or empty release notes")
            return notes
        finally:
            version.ROOT = root


def publish_release(tag, notes):
    subprocess.run(["gh", "release", "create", tag, "--verify-tag", "--title", tag,
                    "--notes-file", "-"], input=notes, text=True, check=True)


def run(event, ref, sha, tag, expected=None):
    require(ref == "refs/heads/main", "Release only from main")
    manual = event == "workflow_dispatch"
    require(manual or (event == "push" and not tag), "Unexpected trigger")
    if not manual:
        tag = "v" + version.current()
    require(TAG.fullmatch(tag), "Expected canonical vX.Y.Z")
    require(git("rev-parse", "HEAD") == sha, "Checkout differs from event SHA")

    name = f"refs/tags/{tag}"
    oid = git("tag", "--list", tag, "--format=%(objectname)")
    require(oid or not manual, "Manual publication requires an existing tag")
    target = git("rev-parse", "--verify", oid + "^{commit}") if oid else sha
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", target, sha])
    require(ancestor.returncode == 0, "Tag must be on main history")

    exists = published(tag)
    require(not exists or oid, "Release has no local tag")
    require(manual or exists or target == sha, "Unpublished tag conflicts with push")
    plan = {"tag": tag, "target": target, "oid": oid, "skip": str(exists).lower()}
    if exists:
        manifest = json.loads(git("cat-file", "blob", f"{target}:{version.manifest_at(target)}"))
        require(manifest["version"] == tag[1:], "Published tag disagrees with manifest")
    check_remote(tag, oid)
    if exists:
        return plan

    notes = notes_for(tag, target)
    if expected is not None:
        require(plan == expected, "Release target changed since validation")
        if not oid:
            annotation = api("git/tags", {"tag": tag, "message": tag, "object": sha,
                                          "type": "commit"})
            require(annotation["object"]["sha"] == sha, "Unexpected tag target")
            oid = annotation["sha"]
            api("git/refs", {"ref": name, "sha": oid})
        check_remote(tag, oid)
        publish_release(tag, notes)
    return plan


def main():
    require(sys.argv[1:] in (["check"], ["publish"]), "Expected check or publish")
    env = os.environ
    expected = None
    if sys.argv[1] == "publish":
        expected = {"tag": env["TESTED_TAG"], "target": env["TESTED_SHA"],
                    "oid": env["TESTED_OID"], "skip": "false"}
    plan = run(env["GITHUB_EVENT_NAME"], env["GITHUB_REF"], env["GITHUB_SHA"],
               env.get("INPUT_TAG", ""), expected)
    if expected is None:
        with open(env["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            for key, value in plan.items():
                print(f"{key}={value}", file=output)


if __name__ == "__main__":
    main()
