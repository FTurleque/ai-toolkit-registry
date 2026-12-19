import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fury import load_manifest, run

HERE = Path(__file__).parent.resolve()


class Campaign(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        home = patch.object(Path, "home", return_value=Path(workspace.name))
        home.start()
        self.addCleanup(home.stop)
        self.root = Path(workspace.name) / "app"
        self.plan = json.loads((HERE / "examples/campaign.json").read_text())
        self.plan["approved"] = True
        self.group = self.plan["sprints"][0]["changes"]
        for item in self.group:
            folder = self.folder(item["id"])
            folder.mkdir(parents=True)
            (folder / "proposal.md").write_text("Example")
            (folder / "tasks.md").write_text("- [ ] task")
        self.table = self.root / "docs/sprints/SPR-01/SUIVI.md"

    def folder(self, name):
        return self.root / "openspec/changes" / name

    def go(self, action="resume", name=None):
        return run(self.root, self.plan, action, name)

    def test_two_workers_and_resume(self):
        # Deux processus factices ne reçoivent chacun que leur dossier de travail.
        procs = []
        for name in self.go()["ready"]:
            procs.append(subprocess.Popen(
                [sys.executable, "-I", "-c",
                 "from pathlib import Path; Path('tasks.md').write_text('- [x] task')"],
                cwd=self.folder(name)))
        self.assertEqual([p.wait(timeout=15) for p in procs], [0, 0])
        self.go("accept", "storage")
        self.table.unlink()
        self.assertEqual(self.go()["ready"], ["logging"])
        self.assertTrue(self.table.exists())
        self.assertEqual(self.go("accept", "logging")["ready"], ["api"])
        self.assertEqual(self.go()["integrated"], ["logging", "storage"])
        old = self.table.read_bytes()
        self.go()
        self.assertEqual(old, self.table.read_bytes())

    def test_conflict(self):
        self.group[1]["locks"] = ["data"]
        self.assertEqual(self.go()["ready"], ["storage"])

    def test_cycle(self):
        self.group[0]["after"] = ["api"]
        with self.assertRaises(ValueError):
            self.go()

    def test_changed_plan(self):
        self.go()
        self.plan["parallel"] = 1
        with self.assertRaises(ValueError):
            self.go()

    def test_unapproved(self):
        self.plan["approved"] = False
        self.go("plan")
        with self.assertRaises(ValueError):
            self.go()
        self.assertFalse(self.table.exists())

    def test_protect_existing(self):
        self.table.parent.mkdir(parents=True)
        self.table.write_text("manual")
        with self.assertRaises(ValueError):
            self.go()
        self.assertEqual(self.table.read_text(), "manual")

    def test_not_ready(self):
        for name in ["storage", "api"]:
            with self.assertRaises(ValueError):
                self.go("accept", name)

    def test_multiple_sprints(self):
        self.plan["sprints"].append({"id": "SPR-02", "changes": [self.group.pop()]})
        self.assertEqual(self.go()["ready"], ["storage", "logging"])
        self.assertNotIn("Prêt", (self.table.parents[1] / "SPR-02/SUIVI.md").read_text(encoding="utf-8"))

    def test_manifest_catalog(self):
        folder = self.root / "docs/sprints/campaigns"
        folder.mkdir(parents=True)
        for label in ("campaign.json", "docs/sprints/campaigns/demo.json"):
            (self.root / label).write_text(json.dumps(self.plan))
            self.assertEqual(load_manifest(self.root, "./" + label), self.plan)
            self.assertEqual(load_manifest(self.root, label.replace("/", '\\')), self.plan)

    def test_reject_unlisted_manifest(self):
        outside = self.root.parent / "other.json"
        outside.write_text("{}")
        (self.root / "other.json").write_text("{}")
        for label in ("../other.json", str(outside), "other.json", r"..\other.json",
                      "docs/sprints/campaigns/../../../other.json"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                load_manifest(self.root, label)

    def test_reject_redirected_manifest(self):
        outside = self.root.parent / "other.json"
        outside.write_text("{}")
        try:
            (self.root / "campaign.json").symlink_to(outside)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaises(ValueError):
            load_manifest(self.root, "campaign.json")

    def test_escape(self):
        self.group[0]["id"] = "../outside"
        with self.assertRaises(ValueError):
            self.go()


if __name__ == "__main__":
    unittest.main()
