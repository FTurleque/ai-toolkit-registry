"""Tests de build_page.py : python -m unittest discover -s <ce dossier>."""
import unittest

import build_page as page

ROADMAP = """# Feuille de route — DÉMO

Mise à jour : 1er janvier 2026

## Vue d'ensemble

| Étape | Ce qu'elle apporte | État | Avancement |
|---|---|---|---|
| 1. Socle | Démarrer | Livré | |
| 2. Suite | Avancer | En cours | 1 / 4 |

Compte des cases.

## Étapes en détail

<details>
<summary><strong>1. Socle — Livré</strong></summary>

**Pourquoi** : démarrer.

</details>

### 2. Suite — En cours

- [x] Fait
- [ ] À faire
"""


class BuildPageTest(unittest.TestCase):
    def setUp(self):
        self.title, self.html = page.application_html("demo", ROADMAP, None)

    def test_only_delivered_steps_start_closed(self):
        self.assertEqual("DÉMO", self.title)
        self.assertIn('data-s="Livré" id="demo-e1"><summary>', self.html)
        self.assertIn('data-s="En cours" id="demo-e2" open><summary>', self.html)

    def test_progress_comes_from_the_overview(self):
        self.assertIn("width:100%", self.html)
        self.assertIn("En cours · 1 / 4", self.html)
        self.assertIn("width:25%", self.html)
        self.assertEqual(0, page.progress("À faire", ""))

    def test_checkboxes_are_rendered(self):
        self.assertIn('<li class="todo ok">Fait', self.html)
        self.assertIn('<li class="todo">À faire', self.html)

    def test_link_to_a_missing_file_becomes_text(self):
        def exists(path):
            return path == "docs/project/README.md"
        out = page.absolute_links("[a](../README.md#x) [b](absent.md) [c](https://e.org)", "o/r", "develop", exists)
        self.assertEqual("[a](https://github.com/o/r/blob/develop/docs/project/README.md#x) b [c](https://e.org)", out)

    def test_step_without_state_is_refused(self):
        with self.assertRaises(page.RoadmapError):
            page.steps_html("### 1. Socle\n\ntexte\n", "demo")

    def test_application_spec(self):
        self.assertEqual("main", page.Application("demo=../demo").branch)
        app = page.Application("demo=../demo@develop")
        self.assertEqual(("../demo", "develop"), (app.root, app.branch))
        with self.assertRaises(page.RoadmapError):
            page.Application("../demo")

    def test_repository_name_comes_from_the_remote(self):
        app = page.Application("demo=../demo")
        for remote in ("https://github.com/o/r.git", "git@github.com:o/r.git", "https://github.com/o/r/"):
            app.git = lambda *_, url=remote: page.subprocess.CompletedProcess([], 0, url + "\n")
            self.assertEqual("o/r", app.slug())


if __name__ == "__main__":
    unittest.main()
