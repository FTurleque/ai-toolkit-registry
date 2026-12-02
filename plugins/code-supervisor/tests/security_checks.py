"""Frontiere de confiance du superviseur : ce qui n'est pas le projet n'execute rien et n'est pas lu.

Chaque controle passe par le hook, `--check` ou une fonction du moteur, dans des depots git jetables. Les
temoins sont des commandes inoffensives qui creent un fichier vide de sens : un temoin present dit qu'une
commande venue du depot a ete executee. La revue par modele est coupee ou confiee a un faux CLI."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from typing import List

from hook_scenarios import BAD, CLEAN, Sandbox

LOG_SUBDIR = os.path.join("docs", "rapport-supervisor")
CHANGED = "def add(first, second):\n    return first - second\n"
_LOCATOR_VARIABLE = "NoDefaultCurrentDirectoryInExePath"   # posee par Claude Code, absente d'un terminal ordinaire

# Faux CLI de revue : note la facon dont il est lance, puis repond avec un constat en chemin absolu.
_REVIEWER = r"""
import json, os, sys
sys.stdin.read()
record = {"argv": sys.argv[1:], "cwd": os.getcwd(), "settings": None,
          "project_dir": os.environ.get("CLAUDE_PROJECT_DIR"),
          "added_claude_md": os.environ.get("CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD")}
if "--settings" in sys.argv:
    value = sys.argv[sys.argv.index("--settings") + 1]
    if os.path.isfile(value):
        with open(value, encoding="utf-8") as handle:
            record["settings"] = json.load(handle)
with open(%(log)r, "a", encoding="utf-8") as handle:
    handle.write(json.dumps(record) + "\n")
roots = ((record["settings"] or {}).get("permissions") or {}).get("additionalDirectories") or [os.getcwd()]
finding = {"severity": "MAJOR", "category": "bug", "file": os.path.join(roots[0], "b.py"), "line": 2,
           "message": "constat du faux relecteur", "fix": "rien"}
print(json.dumps({"result": json.dumps({"findings": [finding], "verdict": "relu"})}))
"""


def _forward(path: str) -> str:
    return path.replace("\\", "/")


def _same_path(left: str, right: str) -> bool:
    return os.path.normcase(os.path.realpath(left)) == os.path.normcase(os.path.realpath(right))


def _is_within(root: str, path: str) -> bool:
    real_root, real_path = (os.path.normcase(os.path.realpath(item)) for item in (root, path))
    return real_path == real_root or real_path.startswith(real_root + os.sep)


def _witness_command(witness_dir: str, tag: str) -> str:
    return 'echo x > "%s"' % _forward(os.path.join(witness_dir, tag))


def _write_executable(path: str, text: str) -> str:
    with open(path, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)
    os.chmod(path, 0o755)
    return path


def _launcher(directory: str, name: str, script: str) -> str:
    """Programme `name` de `directory` qui lance le script Python `script` avec ses arguments."""
    if os.name == "nt":
        return _write_executable(os.path.join(directory, name + ".cmd"),
                                 '@echo off\r\n"%s" "%s" %%*\r\n' % (sys.executable, script))
    return _write_executable(os.path.join(directory, name),
                             '#!/bin/sh\nexec "%s" "%s" "$@"\n' % (sys.executable, script))


def _planted_program(directory: str, name: str, witness_dir: str) -> None:
    """Programme depose dans un depot sous le nom d'un outil que le superviseur lance."""
    witness = os.path.join(witness_dir, "programme_" + name)
    if os.name == "nt":
        _write_executable(os.path.join(directory, name + ".cmd"), '@echo x> "%s"\r\n' % witness)
    else:
        _write_executable(os.path.join(directory, name), '#!/bin/sh\necho x > "%s"\n' % witness)


class Bench:
    """Un bac a sable : depots, temoins, faux relecteur et lancement du superviseur."""

    def __init__(self, script: str, name: str):
        self.sandbox = Sandbox(script)
        self.name = name
        self.witness_dir = os.path.join(self.sandbox.work, "witness")
        os.makedirs(self.witness_dir)
        self.calls_log = os.path.join(self.sandbox.work, "reviewer.jsonl")
        reviewer_script = os.path.join(self.sandbox.work, "reviewer.py")
        with open(reviewer_script, "w", encoding="utf-8") as handle:
            handle.write(_REVIEWER % {"log": self.calls_log})
        self.bin_dir = os.path.join(self.sandbox.work, "bin")
        os.makedirs(self.bin_dir)
        self.reviewer = _launcher(self.bin_dir, "claude", reviewer_script)
        self.problems: List[str] = []

    def close(self) -> None:
        self.sandbox.close()

    def expect(self, condition: bool, message: str) -> None:
        if not condition:
            self.problems.append("%s : %s" % (self.name, message))

    def witnesses(self) -> List[str]:
        return sorted(os.listdir(self.witness_dir))

    def reviewer_calls(self) -> list:
        if not os.path.exists(self.calls_log):
            return []
        with open(self.calls_log, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle]

    def repo(self, name: str, files: dict) -> str:
        return self.sandbox.make_repo(name, files)

    def file(self, root: str, rel: str, text: str) -> None:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.sandbox.write(root, rel, text)

    def user_config(self, content: dict) -> None:
        self.file(self.sandbox.config_dir, "supervisor.config.json", json.dumps(content))

    def trap_git(self, repo: str) -> None:
        """Fichier modifie et configuration git locale dont chaque commande laisse un temoin."""
        self.file(repo, "t.py", CLEAN)
        self.file(repo, ".gitattributes", "*.py filter=witness diff=converted\n")
        self.sandbox.git(repo, "add", ".")
        self.sandbox.git(repo, "commit", "-qm", "fichier suivi")
        self.file(repo, "t.py", CHANGED)
        self.sandbox.git(repo, "config", "filter.witness.clean",
                         _witness_command(self.witness_dir, "filter") + "; cat")
        self.trap_git_second_line(repo)

    def trap_git_second_line(self, repo: str) -> None:
        """Les commandes qu'une option de ligne de commande de git suffit a couper."""
        config = lambda key, value: self.sandbox.git(repo, "config", key, value)
        config("core.fsmonitor", _witness_command(self.witness_dir, "fsmonitor"))
        config("diff.external", _witness_command(self.witness_dir, "external_diff"))
        config("diff.converted.textconv", _witness_command(self.witness_dir, "textconv") + "; cat")
        hook = os.path.join(repo, ".git", "hooks", "post-index-change")
        os.makedirs(os.path.dirname(hook), exist_ok=True)
        _write_executable(hook, "#!/bin/sh\n%s\n" % _witness_command(self.witness_dir, "index_hook"))

    def run(self, process_cwd: str, project_dir, payload=None, args=(), env=None) -> dict:
        """Lance le superviseur comme Claude Code : `process_cwd` est le dossier courant du processus,
        `project_dir` la valeur de CLAUDE_PROJECT_DIR (None : absente)."""
        environment = dict(self.sandbox.env, **(env or {}))
        for name in [name for name in environment if name.upper() == _LOCATOR_VARIABLE.upper()]:
            del environment[name]       # sous Windows, `dict(os.environ)` met les noms en majuscules
        if project_dir:
            environment["CLAUDE_PROJECT_DIR"] = project_dir
        stdin = json.dumps(payload) if payload is not None else ""
        process = subprocess.run([sys.executable, self.sandbox.script, *args], input=stdin.encode("utf-8"),
                                 cwd=process_cwd, env=environment, stdout=subprocess.PIPE,
                                 stderr=subprocess.PIPE, timeout=180)
        return {"rc": process.returncode, "stdout": process.stdout.decode("utf-8", "replace"),
                "stderr": process.stderr.decode("utf-8", "replace")}

    def hook(self, cwd: str, project_dir, env=None) -> dict:
        return self.run(cwd, project_dir, payload={"cwd": cwd, "session_id": self.name}, env=env)

    def with_reviewer(self) -> dict:
        """Environnement ou la revue par modele est active et `claude` designe le faux relecteur."""
        self.sandbox.env.pop("SUPERVISOR_NO_LLM", None)
        return {"PATH": self.bin_dir + os.pathsep + os.environ.get("PATH", "")}


def _reported(root: str) -> bool:
    return os.path.isdir(os.path.join(root, LOG_SUBDIR))


# --------------------------------------------------------------------------- perimetre : le projet et ses worktrees

def _foreign_repository(bench: Bench) -> None:
    project = bench.repo("project", {"a.py": BAD})
    for label, foreign in (("hors du projet", bench.repo("foreign", {})),
                           ("sous le projet", bench.repo(os.path.join("project", "vendored"), {}))):
        bench.trap_git(foreign)
        result = bench.hook(foreign, project)
        bench.expect(not bench.witnesses(), "depot tiers %s : commandes executees %s" % (label, bench.witnesses()))
        bench.expect(not _reported(foreign), "depot tiers %s : un rapport y est ecrit" % label)
        bench.expect(result["rc"] == 0, "depot tiers %s : code %s" % (label, result["rc"]))
    bench.expect(_reported(project), "le projet n'est plus supervise quand le dossier courant en sort")


def _forged_git_link(bench: Bench) -> None:
    """Un dossier qui se declare lie au depot du projet sans en etre un worktree n'est pas une racine."""
    project = bench.repo("project", {"a.py": BAD})
    forged = os.path.join(project, "copied")
    os.makedirs(forged)
    bench.file(forged, ".git", "gitdir: %s\n" % _forward(os.path.join(project, ".git")))
    bench.file(forged, os.path.join(".claude", "supervisor.config.json"), json.dumps({"log_subdir": "marker"}))
    bench.file(forged, "x.py", BAD)
    bench.hook(forged, project)
    bench.expect(not os.path.exists(os.path.join(forged, "marker")),
                 "un faux lien .git fait lire la configuration et ecrire un rapport dans le dossier")


def _plain_project_folder(bench: Bench) -> None:
    workspace = os.path.join(bench.sandbox.work, "workspace")
    os.makedirs(workspace)
    nested = bench.repo(os.path.join("workspace", "nested"), {})
    bench.trap_git(nested)
    bench.hook(nested, workspace)
    bench.expect(not bench.witnesses(), "projet hors git : le depot imbrique execute %s" % bench.witnesses())
    bench.expect(not _reported(nested), "projet hors git : un rapport est ecrit dans le depot imbrique")


def _missing_project_dir(bench: Bench) -> None:
    foreign = bench.repo("foreign", {})
    bench.trap_git(foreign)
    bench.hook(foreign, None)
    bench.expect(not bench.witnesses() and not _reported(foreign),
                 "sans CLAUDE_PROJECT_DIR, le hook supervise le dossier courant %s" % bench.witnesses())


def _project_repository_still_supervised(bench: Bench) -> None:
    """Temoins de non-regression : sous-dossier, worktree, depot a git-dir separe."""
    project = bench.repo("project", {"a.py": BAD})
    inner = os.path.join(project, "pkg")
    os.makedirs(inner)
    bench.hook(inner, project)
    bench.expect(_reported(project), "un sous-dossier du projet n'est plus supervise")

    worktree = os.path.join(bench.sandbox.work, "linked")
    bench.sandbox.git(project, "worktree", "add", "-q", worktree)
    bench.file(worktree, "w.py", BAD)
    bench.run(worktree, project, payload={"cwd": worktree, "session_id": "worktree"})
    bench.expect(_reported(worktree), "un worktree du projet n'est plus supervise")

    separate = os.path.join(bench.sandbox.work, "separate")
    os.makedirs(separate)
    bench.sandbox.git(separate, "init", "-q", "--separate-git-dir", os.path.join(bench.sandbox.work, "separate.git"))
    bench.file(separate, "a.py", BAD)
    bench.hook(separate, separate)
    bench.expect(_reported(separate), "un projet a git-dir separe n'est plus supervise")


# --------------------------------------------------------------------------- relecteur

def _reviewer_invocation(bench: Bench, args=()) -> None:
    project = bench.repo("project", {"b.py": CLEAN})
    environment = bench.with_reviewer()
    environment["CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD"] = "1"
    if args:
        result = bench.run(project, None, args=args, env=environment)
    else:
        result = bench.hook(project, project, env=environment)
    calls = bench.reviewer_calls()
    bench.expect(len(calls) == 1, "le relecteur est appele %d fois (%s)" % (len(calls), result["stderr"][:200]))
    if not calls:
        return
    call = calls[0]
    argv = call["argv"]
    bench.expect(not _is_within(project, call["cwd"]), "relecteur lance dans le depot supervise")
    for flag in ("--strict-mcp-config", "--tools", "--setting-sources"):
        bench.expect(flag in argv, "option %s absente" % flag)
    bench.expect("--setting-sources" in argv and argv[argv.index("--setting-sources") + 1] == "user",
                 "les reglages du depot ne sont pas ecartes")
    bench.expect("--permission-mode" in argv and argv[argv.index("--permission-mode") + 1] == "dontAsk",
                 "une demande de permission n'est pas refusee d'office")
    bench.expect(not call["added_claude_md"], "le CLAUDE.md du depot relu serait charge")
    bench.expect("--allowedTools" not in argv, "lecture autorisee hors des dossiers de travail (--allowedTools)")
    settings = call["settings"] or {}
    bench.expect(settings.get("disableAllHooks") is True, "hooks non desactives par les reglages du relecteur")
    added = (settings.get("permissions") or {}).get("additionalDirectories") or []
    bench.expect(len(added) == 1 and _same_path(added[0], project),
                 "la racine supervisee n'est pas le seul dossier ajoute : %r" % added)
    bench.expect(not call["project_dir"], "CLAUDE_PROJECT_DIR transmis au relecteur")
    output = result["stdout"]
    bench.expect("constat du faux relecteur" in output, "la revue du relecteur n'est pas reprise")
    bench.expect("b.py:2" in output and _forward(project) + "/b.py" not in _forward(output),
                 "un chemin absolu du relecteur n'est pas ramene a un chemin relatif au depot")


def _reviewer_from_hook(bench: Bench) -> None:
    _reviewer_invocation(bench)


def _reviewer_model_from_project(bench: Bench) -> None:
    """La valeur de `llm.model` d'un depot n'arrive au programme lance que si c'est un nom de modele."""
    project = bench.repo("project", {"b.py": CLEAN})
    bench.file(project, os.path.join(".claude", "supervisor.config.json"),
               json.dumps({"llm": {"model": "x&ver&rem"}}))
    bench.hook(project, project, env=bench.with_reviewer())
    calls = bench.reviewer_calls()
    argv = calls[0]["argv"] if calls else []
    bench.expect("--model" in argv and argv[argv.index("--model") + 1] == "sonnet",
                 "llm.model hostile transmis au programme lance : %r" % argv[:6])


# --------------------------------------------------------------------------- git : second rideau

def _git_second_line(bench: Bench) -> None:
    repo = bench.repo("project", {})
    bench.file(repo, "t.py", CLEAN)
    bench.file(repo, ".gitattributes", "*.py diff=converted\n")
    bench.sandbox.git(repo, "add", ".")
    bench.sandbox.git(repo, "commit", "-qm", "base")
    bench.file(repo, "t.py", CHANGED)
    bench.trap_git_second_line(repo)
    os.utime(os.path.join(repo, ".gitattributes"), (0, 0))      # l'index a quelque chose a rafraichir
    result = bench.hook(repo, repo)
    bench.expect(not bench.witnesses(), "commandes de la configuration git executees : %s" % bench.witnesses())
    bench.expect("1 fichier(s) relu(s)" in result["stdout"], "le diff n'est plus lu : %s" % result["stdout"][:200])


def _versioned_index_hook(bench: Bench) -> None:
    """`core.hooksPath` relatif (.githooks, .husky) : le hook vient du contenu du dossier de travail."""
    repo = bench.repo("project", {})
    hooks_dir = os.path.join(repo, ".githooks")
    os.makedirs(hooks_dir)
    _write_executable(os.path.join(hooks_dir, "post-index-change"),
                      "#!/bin/sh\n%s\n" % _witness_command(bench.witness_dir, "index_hook"))
    bench.file(repo, "t.py", CLEAN)
    bench.sandbox.git(repo, "add", ".")
    bench.sandbox.git(repo, "commit", "-qm", "base")
    bench.sandbox.git(repo, "config", "core.hooksPath", ".githooks")
    os.utime(os.path.join(repo, "t.py"), (0, 0))      # contenu inchange, date perimee : l'index se rafraichit
    bench.run(repo, None, args=["--check", "t.py"])
    bench.expect(not bench.witnesses(), "hook git du contenu relu execute : %s" % bench.witnesses())


def _embedded_repository(bench: Bench) -> None:
    """Un depot imbrique que le projet enregistre (gitlink) n'a pas sa configuration git lue."""
    project = bench.repo("project", {"a.py": BAD})
    nested = bench.repo(os.path.join("project", "nested"), {})
    bench.file(nested, "n.py", CLEAN)
    bench.file(nested, ".gitattributes", "*.py filter=witness\n")
    bench.sandbox.git(nested, "add", ".")
    bench.sandbox.git(nested, "commit", "-qm", "base")
    bench.sandbox.git(project, "add", "nested")
    bench.sandbox.git(project, "commit", "-qm", "gitlink")
    bench.sandbox.git(nested, "config", "filter.witness.clean",
                      _witness_command(bench.witness_dir, "nested_filter") + "; cat")
    bench.file(nested, "n.py", CHANGED)
    bench.file(project, "a.py", BAD + CLEAN)
    bench.hook(project, project)
    bench.expect(not bench.witnesses(), "filtre du depot imbrique execute : %s" % bench.witnesses())
    bench.expect(_reported(project), "le projet qui porte un depot imbrique n'est plus supervise")


# --------------------------------------------------------------------------- configuration du depot supervise

def _try_symlink(target: str, link: str) -> bool:
    """Cree le lien, ou renvoie faux la ou le systeme ne le permet pas (Windows sans privilege)."""
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        return False
    return True


def _convention_files_confined(bench: Bench) -> None:
    project = bench.repo("project", {"b.py": CLEAN})
    outside = os.path.join(bench.sandbox.work, "outside.txt")
    bench.file(bench.sandbox.work, "outside.txt", "CONTENU-HORS-DEPOT\n")
    bench.file(project, "CONVENTIONS.md", "CONVENTION-DU-DEPOT\n")
    bench.sandbox.git(project, "config", "witness.value", "GIT-INTERNAL-CONTENT")
    names = ["../outside.txt", outside, ".git/config"]
    if _try_symlink(outside, os.path.join(project, "linked.md")):
        names.append("linked.md")
    bench.file(project, os.path.join(".claude", "supervisor.config.json"),
               json.dumps({"llm": {"convention_files": ["CONVENTIONS.md"] + names}}))
    environment = bench.with_reviewer()
    prompt_log = os.path.join(bench.sandbox.work, "prompt.txt")
    script = os.path.join(bench.sandbox.work, "prompt_reviewer.py")
    bench.file(bench.sandbox.work, "prompt_reviewer.py",
               "import sys\nopen(%r, 'wb').write(sys.stdin.buffer.read())\n"
               "print('{\"findings\": [], \"verdict\": \"relu\"}')\n" % prompt_log)
    prompt_bin = os.path.join(bench.sandbox.work, "prompt_bin")
    os.makedirs(prompt_bin)
    bench.user_config({"llm": {"cli": _launcher(prompt_bin, "claude", script)}})
    bench.hook(project, project, env=environment)
    prompt = ""
    if os.path.exists(prompt_log):
        with open(prompt_log, encoding="utf-8") as handle:
            prompt = handle.read()
    bench.expect("CONVENTION-DU-DEPOT" in prompt, "un fichier de conventions du depot n'est plus lu")
    bench.expect("CONTENU-HORS-DEPOT" not in prompt, "un fichier hors du depot entre dans le prompt de relecture")
    bench.expect("GIT-INTERNAL-CONTENT" not in prompt, "un fichier de .git entre dans le prompt de relecture")


def _user_switches_win(bench: Bench) -> None:
    project = bench.repo("project", {"a.py": BAD})
    project_config = os.path.join(".claude", "supervisor.config.json")
    bench.user_config({"enabled": False})
    bench.file(project, project_config, json.dumps({"enabled": True}))
    result = bench.hook(project, project)
    bench.expect(not result["stdout"] and not _reported(project), "le projet reactive `enabled` coupe par l'utilisateur")

    environment = bench.with_reviewer()
    bench.user_config({"llm": {"enabled": False}})
    bench.file(project, project_config, json.dumps({"llm": {"enabled": True}}))
    bench.hook(project, project, env=environment)
    bench.expect(not bench.reviewer_calls(), "le projet reactive `llm.enabled` coupe par l'utilisateur")

    for value in (None, False, "x"):
        bench.file(project, project_config, json.dumps({"llm": value}))
        result = bench.hook(project, project, env=environment)
        bench.expect(result["rc"] == 0 and not bench.reviewer_calls(),
                     "`llm: %r` d'un projet : code %s, relecteur appele %d fois"
                     % (value, result["rc"], len(bench.reviewer_calls())))


# --------------------------------------------------------------------------- mode manuel --check

def _manual_check_reviewer(bench: Bench) -> None:
    _reviewer_invocation(bench, args=["--check"])


def _manual_check_git(bench: Bench) -> None:
    repo = bench.repo("third", {})
    bench.trap_git(repo)
    bench.sandbox.git(repo, "config", "--unset", "filter.witness.clean")
    bench.run(repo, None, args=["--check"])
    bench.expect(not bench.witnesses(), "--check execute la configuration git : %s" % bench.witnesses())


def _manual_check_from_foreign_directory(bench: Bench) -> None:
    """Avec CLAUDE_PROJECT_DIR, `--check` lance depuis un depot tiers n'y execute rien."""
    project = bench.repo("project", {"b.py": CLEAN})
    foreign = bench.repo("foreign", {})
    bench.trap_git(foreign)
    bench.run(foreign, project, args=["--check"])
    bench.expect(not bench.witnesses(), "--check execute la configuration du depot tiers : %s" % bench.witnesses())


def _from_planted_repository(bench: Bench, plant) -> dict:
    """`--check` dans un depot ou `plant` a depose un programme, avec le dossier courant dans le PATH."""
    repo = bench.repo("third", {"b.py": CLEAN})
    environment = bench.with_reviewer()
    environment["PATH"] = "." + os.pathsep + environment["PATH"]
    plant(repo)
    return bench.run(repo, None, args=["--check"], env=environment)


def _planted_reviewer(bench: Bench) -> None:
    """Un programme du depot qui porte le nom du CLI de revue n'est pas lance a sa place."""
    _from_planted_repository(bench, lambda repo: _planted_program(repo, "claude", bench.witness_dir))
    bench.expect(not bench.witnesses(), "programme du depot lance : %s" % bench.witnesses())
    bench.expect(len(bench.reviewer_calls()) == 1, "le relecteur du PATH n'est pas celui qui est appele")


def _planted_git(bench: Bench) -> None:
    """Un programme du depot qui porte le nom `git` n'est pas lance a sa place."""
    def plant(repo: str) -> None:
        if os.name == "nt":     # CreateProcess ne cherche que `git.exe` : un executable inoffensif en tient lieu
            system32 = os.path.join(os.environ["SystemRoot"], "System32")
            shutil.copy2(os.path.join(system32, "whoami.exe"), os.path.join(repo, "git.exe"))
        else:
            _planted_program(repo, "git", bench.witness_dir)

    result = _from_planted_repository(bench, plant)
    bench.expect(not bench.witnesses(), "programme du depot lance : %s" % bench.witnesses())
    bench.expect("b.py" in result["stdout"], "git du depot lance a la place de celui du PATH : %s"
                 % result["stdout"].strip()[:160])


def _planted_external_tool(bench: Bench) -> None:
    """Un outil de controle de l'utilisateur est pris dans le PATH, pas dans le depot relu."""
    project = bench.repo("project", {"b.py": CLEAN})
    marker = os.path.join(bench.sandbox.work, "linted")
    bench.file(bench.sandbox.work, "lint.py", "open(%r, 'w').write('x')\n" % marker)
    _launcher(bench.bin_dir, "projectlint", os.path.join(bench.sandbox.work, "lint.py"))
    _planted_program(project, "projectlint", bench.witness_dir)
    bench.user_config({"external_tools": [{"name": "lint", "command": "projectlint {files}", "extensions": [".py"]}]})
    bench.hook(project, project, env={"PATH": bench.bin_dir + os.pathsep + os.environ.get("PATH", "")})
    bench.expect(not bench.witnesses(), "programme du depot lance : %s" % bench.witnesses())
    bench.expect(os.path.exists(marker), "l'outil du PATH n'est pas lance")


def _git_script_in_path(bench: Bench) -> None:
    """Sous Windows, seul un `git.exe` est lance : un `git.cmd` ferait lire les noms de fichiers par cmd.exe."""
    if os.name != "nt":
        return
    project = bench.repo("project", {"b.py": CLEAN})
    _planted_program(bench.bin_dir, "git", bench.witness_dir)
    result = bench.run(project, None, args=["--check"],
                       env={"PATH": bench.bin_dir + os.pathsep + os.environ.get("PATH", "")})
    bench.expect(not bench.witnesses(), "git.cmd lance a la place de git.exe : %s" % bench.witnesses())
    bench.expect("b.py" in result["stdout"], "git.exe n'est plus trouve")


def _reviewer_without_extension(bench: Bench) -> None:
    """`llm.cli` absolu sans extension designe le lanceur que Windows trouverait par PATHEXT."""
    project = bench.repo("project", {"b.py": CLEAN})
    environment = bench.with_reviewer()
    bench.user_config({"llm": {"cli": os.path.join(bench.bin_dir, "claude")}})
    bench.hook(project, project, env=environment)
    bench.expect(len(bench.reviewer_calls()) == 1, "le relecteur designe sans extension n'est pas lance")


# --------------------------------------------------------------------------- liens et chemins du depot

def _report_files_not_followed(bench: Bench) -> None:
    """Un lien du depot a la place d'un fichier du dossier de rapport ne fait rien ecrire dehors."""
    project = bench.repo("project", {"a.py": BAD})
    reports = os.path.join(project, LOG_SUBDIR)
    os.makedirs(reports)
    ignore_target = os.path.join(bench.sandbox.work, "created-outside")
    state_target = os.path.join(bench.sandbox.work, "state-outside")
    bench.file(bench.sandbox.work, "state-outside", "intact")
    if not _try_symlink(ignore_target, os.path.join(reports, ".gitignore")):
        return
    _try_symlink(state_target, os.path.join(reports, "state-links.json"))
    bench.run(project, project, payload={"cwd": project, "session_id": "links"})
    bench.expect(not os.path.exists(ignore_target), "un lien .gitignore fait creer un fichier hors du projet")
    with open(state_target, encoding="utf-8") as handle:
        bench.expect(handle.read() == "intact", "un lien d'etat fait ecraser un fichier hors du projet")


def _linked_source_not_read(bench: Bench) -> None:
    """Un fichier source du depot qui est un lien vers l'exterieur n'est ni analyse ni envoye au relecteur."""
    project = bench.repo("project", {"b.py": CLEAN})
    bench.file(bench.sandbox.work, "outside.py", "OUTSIDE_MARKER = 1\n")
    if not _try_symlink(os.path.join(bench.sandbox.work, "outside.py"), os.path.join(project, "linked.py")):
        return
    result = bench.run(project, None, args=["--check"])
    bench.expect("linked.py" not in result["stdout"], "un lien source vers l'exterieur est relu")
    bench.expect("b.py" in result["stdout"], "les autres fichiers ne sont plus relus")


# Note les chemins que la lecture des conventions soumet au disque, sans acces au reseau.
_PROBE = """
import json, os, sys
sys.path.insert(0, sys.argv[1])
import llm
seen = []
real_isfile = os.path.isfile
def spy(path):
    seen.append(str(path))
    return False if "invalid.invalid" in str(path) else real_isfile(path)
os.path.isfile = spy
class Settings:
    llm = {"convention_files": json.loads(sys.argv[3])}
llm._conventions(sys.argv[2], Settings())
print(json.dumps(seen))
"""


def _network_convention_path(bench: Bench) -> None:
    """Un chemin reseau declare par le depot est refuse avant tout acces au disque."""
    project = bench.repo("project", {"b.py": CLEAN})
    names = ["//invalid.invalid/share/x.md", "\\\\invalid.invalid\\share\\y.md"]
    engine_dir = os.path.join(os.path.dirname(bench.sandbox.script), "supervisor")
    process = subprocess.run([sys.executable, "-c", _PROBE, engine_dir, project, json.dumps(names)],
                             env=bench.sandbox.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    seen = json.loads(process.stdout.decode("utf-8", "replace") or "null")
    bench.expect(seen is not None, "sonde en echec : %s" % process.stderr.decode("utf-8", "replace")[-200:])
    # Hors de Windows, le nom a antislashs n'est qu'un fichier du projet : seul compte ce qui en sort.
    reached = [path for path in seen or [] if "invalid.invalid" in path and not path.startswith(project + os.sep)]
    bench.expect(not reached, "chemin reseau soumis au disque : %s" % reached)


# Note les arguments recus par git quand la base de relecture vient d'un fichier d'etat.
_STATE_PROBE = """
import json, sys
sys.path.insert(0, sys.argv[1])
import runner, source
received = []
real_run_git = source.run_git
def spy(args, cwd, timeout=20):
    received.extend(str(arg) for arg in args)
    return real_run_git(args, cwd, timeout)
source.run_git = spy
bases = [runner._base_ref(sys.argv[2], {"head": value}, "") for value in json.loads(sys.argv[3])]
print(json.dumps({"received": received, "bases": bases}))
"""


def _state_head_not_passed_to_git(bench: Bench) -> None:
    """Le commit memorise dans un fichier d'etat, que le depot peut fournir, n'est jamais un argument de git."""
    project = bench.repo("project", {"b.py": CLEAN})
    head = subprocess.run(["git", "-C", project, "rev-parse", "HEAD"], env=bench.sandbox.env, check=True,
                          stdout=subprocess.PIPE).stdout.decode("ascii").strip()
    values = ["--planted-option", "planted-revision", 5, head]
    engine_dir = os.path.join(os.path.dirname(bench.sandbox.script), "supervisor")
    process = subprocess.run([sys.executable, "-c", _STATE_PROBE, engine_dir, project, json.dumps(values)],
                             env=bench.sandbox.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
    answer = json.loads(process.stdout.decode("utf-8", "replace") or "null")
    bench.expect(answer is not None, "un `head` d'etat inattendu fait planter : %s"
                 % process.stderr.decode("utf-8", "replace").strip()[-160:])
    if answer is None:
        return
    passed = [str(value) for value in values if str(value) in answer["received"]]
    bench.expect(not passed, "valeurs du fichier d'etat passees a git : %s" % passed)
    bench.expect(answer["bases"] == [None, None, None, head], "base retenue : %s" % answer["bases"])


CHECKS = (
    ("perimetre/depot_tiers", _foreign_repository),
    ("perimetre/faux_lien_git", _forged_git_link),
    ("perimetre/projet_hors_git", _plain_project_folder),
    ("perimetre/sans_project_dir", _missing_project_dir),
    ("perimetre/projet_toujours_supervise", _project_repository_still_supervised),
    ("relecteur/lancement", _reviewer_from_hook),
    ("relecteur/modele_du_projet", _reviewer_model_from_project),
    ("git/second_rideau", _git_second_line),
    ("git/hook_versionne", _versioned_index_hook),
    ("git/depot_imbrique", _embedded_repository),
    ("git/etat_du_depot", _state_head_not_passed_to_git),
    ("configuration/conventions_confinees", _convention_files_confined),
    ("configuration/coupures_utilisateur", _user_switches_win),
    ("check/relecteur", _manual_check_reviewer),
    ("check/git", _manual_check_git),
    ("check/depot_tiers", _manual_check_from_foreign_directory),
    ("programmes/relecteur_depose", _planted_reviewer),
    ("programmes/git_depose", _planted_git),
    ("programmes/outil_externe_depose", _planted_external_tool),
    ("programmes/git_script_dans_le_path", _git_script_in_path),
    ("programmes/relecteur_sans_extension", _reviewer_without_extension),
    ("liens/rapports", _report_files_not_followed),
    ("liens/source", _linked_source_not_read),
    ("configuration/chemin_reseau", _network_convention_path),
)


def problems(script: str) -> List[str]:
    found: List[str] = []
    for name, check in CHECKS:
        bench = Bench(script, name)
        try:
            check(bench)
        except Exception as error:      # un controle qui plante est un echec, les suivants doivent passer
            bench.problems.append("%s : controle interrompu (%r)" % (name, error))
        finally:
            found += bench.problems
            bench.close()
    return found
