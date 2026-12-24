import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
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

    def test_missing_field(self):
        del self.group[0]["locks"]
        with self.assertRaises(ValueError):
            self.go("plan")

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
        self.assertEqual((state["ready"], state["to_deliver"]), ([], ["SPR-01"]))
        table = self.table.read_bytes()
        state = self.go("deliver", "SPR-01")
        self.assertEqual((state["ready"], state["to_deliver"]), (["api"], []))
        self.assertEqual(table, self.table.read_bytes())
        with self.assertRaises(ValueError):
            self.go("deliver", "SPR-01")

    def test_silent_plan_stays_local(self):
        del self.plan["delivery"]
        self.two_sprints()
        self.finish("storage", "logging")
        state = self.go()
        self.assertEqual((state["delivery"], state["ready"], state["to_deliver"]), ("local", ["api"], []))
        with self.assertRaises(ValueError):
            self.go("deliver", "SPR-01")

    def test_suspended_change_frees_the_others(self):
        self.plan["parallel"] = 1
        self.group[2]["after"] = ["logging"]
        self.assertEqual(self.go()["ready"], ["storage"])
        ready = run(self.root, self.plan, "resume", suspended=["storage"])["ready"]
        self.assertEqual(ready, ["logging"])
        self.finish("logging")
        # Écarté une fois, le change le reste sans que le drapeau soit répété.
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"]), (["api"], []))
        self.finish("api")
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"], state["left_out"]), ([], ["SPR-01"], ["storage"]))
        with self.assertRaises(ValueError):
            run(self.root, self.plan, "resume", suspended=["unknown"])

    def three_sprints(self):
        """storage puis api, avec logging indépendant des deux."""
        storage, logging, api = self.group
        api["after"] = ["storage"]
        self.plan["parallel_sprints"] = 3
        self.plan["sprints"] = [{"id": f"SPR-0{index}", "changes": [item]}
                                for index, item in enumerate((storage, api, logging), 1)]

    def test_independent_sprints_run_together(self):
        self.three_sprints()
        state = self.go()
        self.assertEqual((state["ready"], list(state["sprints"])), (["storage", "logging"], ["SPR-01", "SPR-03"]))
        self.assertEqual(self.go("plan")["first_sprints"], ["SPR-01", "SPR-03"])
        self.finish("logging")
        self.assertEqual(self.go()["to_deliver"], ["SPR-03"])
        self.assertEqual(self.go("deliver", "SPR-03")["ready"], ["storage"])
        self.finish("storage")
        self.assertEqual(self.go()["ready"], [])
        self.assertEqual(self.go("deliver", "SPR-01")["ready"], ["api"])

    def test_shared_lock_keeps_sprints_in_order(self):
        self.three_sprints()
        self.plan["sprints"][2]["changes"][0]["locks"] = ["api"]
        self.assertEqual(list(self.go()["sprints"]), ["SPR-01"])

    def test_silent_plan_keeps_one_sprint(self):
        self.three_sprints()
        del self.plan["parallel_sprints"]
        self.assertEqual(self.go()["ready"], ["storage"])

    def test_local_delivery_keeps_one_sprint(self):
        self.three_sprints()
        self.plan["delivery"] = "local"
        self.assertEqual(self.go()["ready"], ["storage"])

    def test_parallel_sprints_bounds(self):
        for value in (0, 4, True, "2"):
            self.plan["parallel_sprints"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.go("plan")

    def test_each_sprint_uses_its_worktree(self):
        self.three_sprints()
        home = self.root / ".claude/worktrees"
        trees = [home / f"fury-DEMO-01-s{index}" for index in (1, 3)]
        for tree, name in zip(trees, ("storage", "logging")):
            shutil.copytree(self.folder(name), tree / "openspec/changes" / name)
        self.assertEqual(self.go()["sprints"], {"SPR-01": str(trees[0]), "SPR-03": str(trees[1])})
        (trees[1] / "openspec/changes/logging/tasks.md").write_text("- [x] task")
        self.assertEqual(self.go("accept", "logging")["to_deliver"], ["SPR-03"])
        self.assertTrue((trees[1] / "docs/project/sprints/SPR-03/SUIVI.md").exists())
        self.assertFalse((self.root / "docs/project/sprints/SPR-03").exists())
        shutil.rmtree(trees[1])
        with self.assertRaises(ValueError):
            self.go()

    def test_delivered_sprint_is_left_alone(self):
        self.three_sprints()
        self.finish("logging")
        self.go("deliver", "SPR-03")
        shutil.rmtree(self.folder("logging"))
        self.assertEqual(self.go()["delivered"], ["SPR-03"])

    def four_sprints(self):
        """a retient b et c, d ne dépend de rien."""
        specs = {"a": [], "b": ["a"], "c": ["a"], "d": []}
        for name in specs:
            self.folder(name).mkdir(parents=True)
            (self.folder(name) / "proposal.md").write_text("Example")
            (self.folder(name) / "tasks.md").write_text("- [ ] task")
        self.plan["parallel_sprints"] = 2
        self.plan["sprints"] = [{"id": f"SPR-{name}", "changes": [{"id": name, "after": after, "locks": []}]}
                                for name, after in specs.items()]

    def test_started_sprint_keeps_its_place(self):
        self.four_sprints()
        tree = self.root / ".claude/worktrees/fury-DEMO-01-s4"
        shutil.copytree(self.folder("d"), tree / "openspec/changes/d")
        self.finish("a")
        self.assertEqual(list(self.go("deliver", "SPR-a")["sprints"]), ["SPR-b", "SPR-d"])
        (tree / "openspec/changes/d/tasks.md").write_text("- [x] task")
        self.assertEqual(self.go("accept", "d")["to_deliver"], ["SPR-d"])
        self.assertEqual(self.go("deliver", "SPR-d")["ready"], ["b", "c"])

    def test_suspended_sprint_leaves_its_place(self):
        self.four_sprints()
        self.plan["parallel_sprints"] = 1
        for delivery in ("merge", "local"):
            with self.subTest(delivery=delivery):
                self.plan |= {"delivery": delivery, "campaign": f"DEMO-{delivery}"}
                shutil.rmtree(self.root / "docs", ignore_errors=True)
                state = run(self.root, self.plan, "resume", suspended=["a"])
                self.assertEqual(state["ready"], ["d"])

    def test_sprint_is_delivered_once_without_its_suspended_change(self):
        self.two_sprints()
        self.finish("storage")
        with self.assertRaises(ValueError):
            self.go("deliver", "SPR-01")
        state = run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertEqual((state["ready"], state["to_deliver"]), ([], ["SPR-01"]))
        table = self.table.read_bytes()
        self.assertIn("| logging | 1 | 0/1 | Écarté |", table.decode())
        self.go("deliver", "SPR-01")
        self.assertEqual(table, self.table.read_bytes())
        # Le sprint qui dépend du change écarté se clôt sans rien livrer.
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"], state["left_out"]),
                         ([], ["SPR-02"], ["api", "logging"]))
        state = self.go("deliver", "SPR-02")
        self.assertEqual((state["to_deliver"], state["delivered"]), ([], ["SPR-01", "SPR-02"]))

    def test_journal_without_left_out_table_resumes(self):
        self.finish("storage")
        journal = next((Path.home() / ".fury").rglob("DEMO-01.db"))
        with closing(sqlite3.connect(journal)) as db, db:
            db.execute("DROP TABLE left_out")
        self.assertEqual(self.go()["integrated"], ["storage"])

    def test_local_plan_keeps_a_suspended_sprint_open(self):
        self.plan["delivery"] = "local"
        self.two_sprints()
        self.finish("storage")
        state = run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertEqual((state["to_deliver"], state["left_out"]), ([], ["api", "logging"]))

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
