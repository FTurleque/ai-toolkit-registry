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

from fury import Integration, load_manifest, run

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

    def go(self, action="resume", name=None, reviewers=("fury:reviewer",)):
        return run(self.root, self.plan, action, name and Integration(name, reviewers))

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

    def test_next_sprint_starts_without_delivery(self):
        self.two_sprints()
        with self.assertRaises(ValueError):
            self.go("deliver")
        self.finish("storage", "logging")
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"]), (["api"], False))
        with self.assertRaises(ValueError):
            self.go("deliver")

    def test_campaign_is_delivered_once(self):
        self.two_sprints()
        self.finish("storage", "logging", "api")
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"], state["delivered"]), ([], True, False))
        table = self.table.read_bytes()
        # Après la fusion, le worktree et ses changes peuvent avoir disparu.
        shutil.rmtree(self.root / "openspec")
        state = self.go("deliver")
        self.assertEqual((state["to_deliver"], state["delivered"]), (False, True))
        self.assertEqual(table, self.table.read_bytes())
        self.assertTrue(self.go()["delivered"])
        with self.assertRaises(ValueError):
            self.go("deliver")

    def test_local_plan_is_never_delivered(self):
        for delivery in ("local", None):
            with self.subTest(delivery=delivery):
                self.plan |= {"delivery": delivery, "campaign": f"DEMO-{delivery}"}
                if delivery is None:
                    del self.plan["delivery"]
                shutil.rmtree(self.root / "docs", ignore_errors=True)
                self.finish("storage", "logging", "api")
                state = self.go()
                self.assertEqual((state["delivery"], state["ready"], state["to_deliver"]), ("local", [], False))
                with self.assertRaises(ValueError):
                    self.go("deliver")

    def test_suspended_change_frees_the_others(self):
        self.plan["parallel"] = 1
        self.group[2]["after"] = ["logging"]
        self.assertEqual(self.go()["ready"], ["storage"])
        ready = run(self.root, self.plan, "resume", suspended=["storage"])["ready"]
        self.assertEqual(ready, ["logging"])
        self.finish("logging")
        # Écarté une fois, le change le reste sans que le drapeau soit répété.
        self.assertEqual(self.go()["ready"], ["api"])
        with self.assertRaises(ValueError):
            self.finish("storage")
        (self.folder("storage") / "tasks.md").write_text("- [ ] task")
        self.finish("api")
        state = self.go()
        self.assertEqual((state["ready"], state["to_deliver"], state["left_out"]), ([], True, ["storage"]))
        with self.assertRaises(ValueError):
            run(self.root, self.plan, "resume", suspended=["unknown"])

    def test_campaign_is_delivered_without_what_depends_on_a_suspended_change(self):
        self.two_sprints()
        self.finish("storage")
        state = run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertEqual((state["ready"], state["to_deliver"], state["left_out"]), ([], True, ["api", "logging"]))
        self.assertIn("| logging | 1 | 0/1 | Écarté |", self.table.read_text(encoding="utf-8"))
        self.assertTrue(self.go("deliver")["delivered"])

    def test_independent_sprints_run_together(self):
        storage, logging, api = self.group
        api["after"] = ["storage"]
        self.plan["sprints"] = [{"id": f"SPR-0{index}", "changes": [item]}
                                for index, item in enumerate((storage, api, logging), 1)]
        self.assertEqual(self.go("plan")["waves"], [["storage", "logging"], ["api"]])
        state = self.go()
        self.assertEqual(state["ready"], ["storage", "logging"])
        self.assertEqual(state["worktrees"], {"storage": "fury-DEMO-01-c1", "logging": "fury-DEMO-01-c3"})

    def test_started_change_keeps_its_place(self):
        # storage libère api, placé avant logging et de même verrou : logging, déjà confié, passe d'abord.
        storage, logging, api = self.group
        api |= {"after": ["storage"], "locks": ["logs"]}
        self.plan["sprints"][0]["changes"] = [storage, api, logging]
        self.assertEqual(self.go()["ready"], ["storage", "logging"])
        self.finish("storage")
        self.assertEqual(self.go()["ready"], ["logging"])
        (self.folder("api") / "tasks.md").write_text("- [x] task")
        with self.assertRaises(ValueError):
            self.go("accept", "api")
        self.finish("logging")
        self.assertEqual(self.go()["ready"], ["api"])

    def test_parallel_bounds(self):
        for value in (0, 4, True, "2", None):
            self.plan["parallel"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.go("plan")

    def test_target_belongs_to_accept(self):
        for action, name in (("accept", None), ("resume", "storage"), ("deliver", "SPR-01")):
            with self.subTest(action=action), self.assertRaises(ValueError):
                self.go(action, name)

    def test_accept_names_another_agent_as_reviewer(self):
        (self.folder("storage") / "tasks.md").write_text("- [x] task")
        self.go()
        for name in (None, "", "developer", "fury:developer", "a b", "a,b", "x|y", ":a", "agent\n", 3):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.go("accept", "storage", ("fury:reviewer", name))
        with self.assertRaises(ValueError):
            self.go("accept", "storage", ())
        state = self.go("accept", "storage", ("relecteur-données", "plugin:review:security"))
        self.assertEqual(state["reviewers"], {"storage": "relecteur-données, plugin:review:security"})
        self.assertIn("| État | Relecteur |\n|---|---:|---:|---|---|\n"
                      "| storage | 1 | 1/1 | Intégré localement | relecteur-données, plugin:review:security |",
                      self.table.read_text(encoding="utf-8"))

    def test_cancelled_change_loses_its_reviewer(self):
        self.finish("storage", "logging")
        run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertIn("| logging | 1 | 1/1 | Écarté | — |", self.table.read_text(encoding="utf-8"))

    def test_journal_without_reviewers_resumes(self):
        self.finish("storage")
        with self.journal() as db, db:
            db.execute("DROP TABLE reviewed")
        self.assertEqual(self.go()["integrated"], ["storage"])
        # Sans relecteur connu, le tableau garde la forme écrite par la version précédente.
        self.assertIn("| État |\n|---|---:|---:|---|\n| storage | 1 | 1/1 | Intégré localement |\n",
                      self.table.read_text(encoding="utf-8"))

    def journal(self):
        return closing(sqlite3.connect(next((Path.home() / ".fury").rglob("DEMO-01.db"))))

    def test_previous_campaign_format_is_refused(self):
        self.plan["parallel_sprints"] = 3
        with self.assertRaises(ValueError):
            self.go("plan")

    def test_cancelled_change_leaves_the_campaign(self):
        self.finish("storage", "logging")
        (self.folder("logging") / "tasks.md").write_text("- [ ] task")
        state = run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertEqual((state["integrated"], state["left_out"], state["to_deliver"]),
                         (["storage"], ["api", "logging"], True))
        self.assertIn("| logging | 1 | 0/1 | Écarté |", self.table.read_text(encoding="utf-8"))
        self.assertTrue(self.go("deliver")["delivered"])

    def test_needed_change_is_not_cancelled(self):
        self.finish("storage", "logging", "api")
        with self.assertRaises(ValueError):
            run(self.root, self.plan, "resume", suspended=["logging"])
        self.assertEqual(self.go()["integrated"], ["api", "logging", "storage"])

    def test_journal_without_left_out_table_resumes(self):
        self.finish("storage")
        with self.journal() as db, db:
            db.execute("DROP TABLE left_out")
        self.assertEqual(self.go()["integrated"], ["storage"])

    def test_unchanged_table_is_not_rewritten(self):
        self.go()
        with patch("fury.write_atomically") as write:
            self.go()
        write.assert_not_called()

    def test_reopened_task(self):
        self.finish("storage")
        (self.folder("storage") / "tasks.md").write_text("- [ ] task")
        with self.assertRaises(ValueError):
            self.go()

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

    def test_authorized_files_are_shown(self):
        self.assertEqual(self.go("plan")["authorized_files"], self.plan["authorized_files"])
        del self.plan["authorized_files"]
        self.assertEqual(self.go("plan")["authorized_files"], [])
        self.assertEqual(self.go()["ready"], ["storage", "logging"])

    def test_authorized_files_accept_current_and_archived_decisions(self):
        self.plan["authorized_files"] = ["docs/architecture/adr/ARCH-0017-mcp-stdio-read-only.md",
                                         "docs/project/history/adr/0001-language-and-indexer-agnostic-core.md",
                                         "docs/project/history/adr/README.md"]
        self.assertEqual(self.go("plan")["authorized_files"], self.plan["authorized_files"])

    def test_authorized_files_are_exact_decision_paths(self):
        for name in ("docs/adr/*.md", "docs/../LICENSE.md", "/docs/adr/a.md", "C:/docs/adr/a.md", "docs\\adr\\a.md",
                     "./docs/adr/a.md", "docs//a.md", "docs/adr/", ".claude/rules/a.md", ".claude/settings.json",
                     "a.md", "docs/adr/a.md\n", "", None, 3, ["docs/adr/a.md"]):
            self.plan["authorized_files"] = [name]
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.go("plan")
        self.plan["authorized_files"] = "docs/adr/a.md"
        with self.assertRaises(ValueError):
            self.go()

    def test_campaign_size_is_bounded(self):
        self.plan["approved"] = False
        for rank in range(10):
            name = f"extra-{rank}"
            self.group.append({"id": name, "after": [], "locks": [name]})
            self.folder(name).mkdir()
            (self.folder(name) / "proposal.md").write_text("Example")
            (self.folder(name) / "tasks.md").write_text("- [ ] task")
        with self.assertRaises(ValueError):
            self.go("plan")
        self.plan["approved"] = True
        self.assertEqual(len(self.go("plan")["tasks_total_open"]), 13)

    def test_large_change_is_split_or_motivated(self):
        self.plan["approved"] = False
        (self.folder("storage") / "tasks.md").write_text("- [x] done\n" + "- [ ] task\n" * 15)
        self.go("plan")
        (self.folder("storage") / "tasks.md").write_text("- [ ] task\n" * 16)
        with self.assertRaisesRegex(ValueError, "storage \\(16\\)"):
            self.go("plan")
        for empty in (" ", "", None, False, 0, ["raison"]):
            self.group[0]["indivisible"] = empty
            with self.subTest(empty=empty), self.assertRaises(ValueError):
                self.go("plan")
        self.group[0]["indivisible"] = "migration en une seule transaction"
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
