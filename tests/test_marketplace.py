import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class MarketplaceTests(unittest.TestCase):
    def test_each_plugin_installs_only_its_own_skill(self):
        for client in (".claude-plugin", ".cursor-plugin"):
            catalog = json.loads((ROOT / client / "marketplace.json").read_text())
            self.assertCountEqual(
                [entry["name"] for entry in catalog["plugins"]],
                ["generate-agent-harness", "public-repo-checklist"],
            )
            for entry in catalog["plugins"]:
                name = entry["name"]
                with self.subTest(client=client, plugin=name):
                    source = ROOT / entry["source"]
                    manifest = json.loads((source / client / "plugin.json").read_text())
                    self.assertEqual(manifest["name"], name)
                    skills = source / manifest.get("skills", "skills")
                    self.assertEqual(list(skills.glob("*/SKILL.md")), [skills / name / "SKILL.md"])
