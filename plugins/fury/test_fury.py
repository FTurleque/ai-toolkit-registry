import json
import shutil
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
        self.table = self.root / "docs/project/sprints/SPR-01/SUIVI.md"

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

    def finish(self, *names):
        for name in names:
            (self.folder(name) / "tasks.md").write_text("- [x] task")
            self.go("accept", name)

    def two_sprints(self):
        self.plan["sprints"].append({"id": "SPR-02", "changes": [self.group.pop()]})

    def test_next_sprint_waits_for_delivery(self):
        self.two_sprints()
        for sprint in ("SPR-01", None):
            with self.assertRaises(ValueError):
                self.go("deliver", sprint)
        self.finish("storage", "logging")
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"]), ([], "SPR-01"))
        table = self.table.read_bytes()
        state = self.go("deliver", "SPR-01")
        self.assertEqual((state["ready"], state["to_deliver"]), (["api"], None))
        self.assertEqual(table, self.table.read_bytes())
        with self.assertRaises(ValueError):
            self.go("deliver", "SPR-01")

    def test_silent_plan_stays_local(self):
        del self.plan["delivery"]
        self.two_sprints()
        self.finish("storage", "logging")
        state = self.go()
        self.assertEqual((state["delivery"], state["ready"], state["to_deliver"]), ("local", ["api"], None))
        with self.assertRaises(ValueError):
            self.go("deliver", "SPR-01")

    def test_suspended_change_frees_the_others(self):
        self.plan["parallel"] = 1
        self.group[2]["after"] = ["logging"]
        self.assertEqual(self.go()["ready"], ["storage"])
        ready = run(self.root, self.plan, "resume", suspended=["storage"])["ready"]
        self.assertEqual(ready, ["logging"])
        self.finish("logging")
        state = run(self.root, self.plan, "resume", suspended=["storage"])
        self.assertEqual((state["ready"], state["to_deliver"]), (["api"], None))
        self.finish("api")
        self.assertEqual(self.go()["ready"], ["storage"])
        with self.assertRaises(ValueError):
            run(self.root, self.plan, "resume", suspended=["unknown"])

    def test_name_already_archived(self):
        (self.folder("archive") / "2026-01-01-storage").mkdir(parents=True)
        with self.assertRaises(ValueError):
            self.go("plan")

    def test_empty_sprint(self):
        self.plan["sprints"].append({"id": "SPR-02", "changes": []})
        with self.assertRaises(ValueError):
            self.go("plan")

    def test_unknown_delivery(self):
        self.plan["delivery"] = "release"
        with self.assertRaises(ValueError):
            self.go("plan")

    def test_archived_change(self):
        self.finish("storage")
        archive = self.folder("archive")
        archive.mkdir()
        self.folder("storage").rename(archive / "2026-12-23-storage")
        (archive / "2026-12-23-old-storage").mkdir()
        self.assertEqual(self.go()["integrated"], ["storage"])
        (archive / "2026-12-24-storage").mkdir()
        with self.assertRaises(ValueError):
            self.go()

    def test_worktrees_share_journal(self):
        self.finish("storage")
        copy = self.root / ".claude/worktrees/sprint"
        shutil.copytree(self.root / "openspec", copy / "openspec")
        private = self.root / ".git/worktrees/sprint"
        private.mkdir(parents=True)
        (private / "commondir").write_text("../..\n")
        (copy / ".git").write_text(f"gitdir: {private.as_posix()}\n")
        self.assertEqual(run(copy, self.plan, "resume")["integrated"], ["storage"])

    def catalog(self):
        folder = self.root / "docs/project/sprints/campaigns"
        folder.mkdir(parents=True)
        return folder

    def test_reserved_sprint(self):
        self.plan["sprints"][0]["id"] = "campaigns"
        with self.assertRaises(ValueError):
            self.go("plan")

    def test_manifest_catalog(self):
        label = "docs/project/sprints/campaigns/demo.json"
        self.catalog().joinpath("demo.json").write_text(json.dumps(self.plan))
        self.assertEqual(load_manifest(self.root, "./" + label), self.plan)
        self.assertEqual(load_manifest(self.root, label.replace("/", '\\')), self.plan)

    def test_reject_unlisted_manifest(self):
        outside = self.root.parent / "other.json"
        outside.write_text("{}")
        self.catalog()
        (self.root / "campaign.json").write_text("{}")
        for label in ("../other.json", str(outside), "campaign.json", r"..\other.json",
                      "docs/project/sprints/campaigns/../../../../campaign.json"):
            with self.subTest(label=label), self.assertRaises(ValueError):
                load_manifest(self.root, label)

    def test_reject_redirected_manifest(self):
        outside = self.root.parent / "other.json"
        outside.write_text("{}")
        try:
            (self.catalog() / "demo.json").symlink_to(outside)
        except OSError as exc:
            self.skipTest(str(exc))
        with self.assertRaises(ValueError):
            load_manifest(self.root, "docs/project/sprints/campaigns/demo.json")

    def test_escape(self):
        self.group[0]["id"] = "../outside"
        with self.assertRaises(ValueError):
            self.go()


if __name__ == "__main__":
    unittest.main()
