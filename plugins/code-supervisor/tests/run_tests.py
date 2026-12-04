#!/usr/bin/env python3
"""Tests de caracterisation du superviseur de code.

  python tests/run_tests.py                  compare le moteur aux references de golden/
  python tests/run_tests.py --update         regenere les references (apres un changement voulu)
  python tests/run_tests.py --only rules     une seule suite : `manifest`, `precision`, `duration`, `security`,
                                             `hook`, `rules`, `install`, `isolation` ou `llm`
  python tests/run_tests.py --script ~/.claude/hooks/supervisor.py    teste un moteur installe

Neuf suites : la coherence du manifeste de hooks avec la documentation, l'absence de CRITICAL sur du code propre,
la duree de lecture d'une entree qui s'allonge,
la frontiere de confiance (ce qui n'est pas le projet n'execute rien), les scenarios de bout en bout du hook,
toutes les regles de detection sur un corpus statique, les scenarios de l'installeur, l'isolation du relecteur
avec le vrai CLI `claude` sans appel au modele (sur option : SUPERVISOR_CLI_IT=1) et la couche modele avec ce CLI
(sur option : SUPERVISOR_LLM_IT=1). Les suites hook, rules et install comparent a une reference et servent de filet
de securite aux refactorisations : une sortie qui change sans qu'on l'ait voulu fait echouer le test."""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import duration_checks
import hook_scenarios
import llm_integration
import manifest_checks
import precision_checks
import install_scenarios
import reviewer_isolation
import rules_corpus
import security_checks

PLUGIN_DIR = os.path.dirname(HERE)
DEFAULT_SCRIPT = os.path.join(PLUGIN_DIR, "resources", "supervisor.py")
GOLDEN_DIR = os.path.join(HERE, "golden")
CORPUS_DIR = os.path.join(HERE, "corpus")
PRECISION_DIR = os.path.join(HERE, "precision")
MAX_DIFFERENCES_SHOWN = 5


def _golden_path(name: str) -> str:
    return os.path.join(GOLDEN_DIR, name + ".json")


def _save(name: str, data: dict) -> None:
    os.makedirs(GOLDEN_DIR, exist_ok=True)
    with open(_golden_path(name), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False, sort_keys=True)
        fh.write("\n")


def _load(name: str):
    try:
        with open(_golden_path(name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _describe(key: str, expected, actual) -> str:
    if isinstance(expected, dict) and isinstance(actual, dict) and expected.keys() == actual.keys():
        changed = [field for field in expected if expected[field] != actual[field]]
        detail = ", ".join(changed)
        first = changed[0] if changed else ""
        return "%s : champ(s) %s\n      attendu : %.160r\n      obtenu  : %.160r" % (
            key, detail, expected.get(first), actual.get(first))
    return "%s\n      attendu : %.160r\n      obtenu  : %.160r" % (key, expected, actual)


def _compare(name: str, actual: dict) -> bool:
    expected = _load(name)
    if expected is None:
        print("  ECHEC : reference golden/%s.json absente ou illisible (python tests/run_tests.py --update)" % name)
        return False
    # Les references sont du JSON : on compare les memes types que ceux relus du disque.
    actual = json.loads(json.dumps(actual, ensure_ascii=False))
    differing = sorted(k for k in set(expected) | set(actual) if expected.get(k) != actual.get(k))
    if not differing:
        print("  OK : %d entrees identiques a la reference" % len(expected))
        return True
    print("  ECHEC : %d entree(s) different(s) de la reference" % len(differing))
    for key in differing[:MAX_DIFFERENCES_SHOWN]:
        print("    - " + _describe(key, expected.get(key), actual.get(key)))
    if len(differing) > MAX_DIFFERENCES_SHOWN:
        print("    ... et %d autre(s)" % (len(differing) - MAX_DIFFERENCES_SHOWN))
    return False


def _suite_hook(script: str) -> dict:
    return hook_scenarios.run(script)


def _suite_rules(script: str) -> dict:
    engine_dir = os.path.join(os.path.dirname(os.path.abspath(script)), "supervisor")
    result = rules_corpus.run(engine_dir, CORPUS_DIR)
    missing = rules_corpus.check_coverage(result, engine_dir)
    if missing:
        raise SystemExit("ECHEC : le corpus ne declenche plus ces regles : %s" % ", ".join(missing))
    return result


def _suite_install(script: str):
    return install_scenarios.run(script)


def _manifest_passes() -> bool:
    print("[manifest]")
    found = manifest_checks.problems(PLUGIN_DIR)
    if not found:
        print("  OK : hooks/hooks.json coherent avec le README et install.py")
        return True
    print("  ECHEC : %d incoherence(s)" % len(found))
    for problem in found:
        print("    - " + problem)
    return False



def _precision_passes(script: str) -> bool:
    print("[precision]")
    engine_dir = os.path.join(os.path.dirname(script), "supervisor")
    found = precision_checks.problems(engine_dir, PRECISION_DIR)
    if not found:
        print("  OK : aucun CRITICAL sur %d fichiers de code propre" % precision_checks.count_files(PRECISION_DIR))
        return True
    print("  ECHEC : %d CRITICAL sur du code propre" % len(found))
    for problem in found:
        print("    - " + problem)
    return False



def _assertions_pass(found: list, success: str) -> bool:
    if not found:
        print("  OK : %s" % success)
        return True
    print("  ECHEC : %d probleme(s)" % len(found))
    for problem in found:
        print("    - " + problem)
    return False


def _duration_passes(script: str) -> bool:
    print("[duration]")
    engine_dir = os.path.join(os.path.dirname(script), "supervisor")
    return _assertions_pass(duration_checks.problems(engine_dir), "lectures attendues, dans le plafond de duree")


def _security_passes(script: str) -> bool:
    print("[security]")
    return _assertions_pass(security_checks.problems(script),
                            "%d controles de la frontiere de confiance" % len(security_checks.CHECKS))


def _isolation_passes(script: str) -> bool:
    print("[isolation]")
    if not reviewer_isolation.enabled():
        print("  ignoree : %s=1 pour l'activer (lance le vrai CLI, sans appel au modele)"
              % reviewer_isolation.ENABLE_VAR)
        return True
    return _assertions_pass(reviewer_isolation.problems(script),
                            "le relecteur ne charge rien du depot et ne lit que lui")


def _llm_passes(script: str) -> bool:
    print("[llm]")
    if not llm_integration.enabled():
        print("  ignoree : %s=1 pour l'activer (appelle le vrai modele)" % llm_integration.ENABLE_VAR)
        return True
    return _assertions_pass(llm_integration.problems(script), "revue par modele et chemins d'erreur conformes")


SUITES = {"hook": ("hook_scenarios", _suite_hook), "rules": ("rules", _suite_rules),
          "install": ("install_scenarios", _suite_install)}
# Suites a assertions, sans reference : avant et apres les suites de caracterisation.
CHECKS_FIRST = (("manifest", lambda script: _manifest_passes()), ("precision", _precision_passes),
                ("duration", _duration_passes), ("security", _security_passes))
CHECKS_LAST = (("isolation", _isolation_passes), ("llm", _llm_passes))


def _run_checks(checks, script: str, only) -> bool:
    """Lance les suites demandees ; vrai si toutes passent."""
    results = [passes(script) for name, passes in checks if only in (None, name)]
    return all(results)


def main(argv) -> int:
    parser = argparse.ArgumentParser(description="Tests de caracterisation du superviseur de code.")
    parser.add_argument("--update", action="store_true", help="regenere les references")
    parser.add_argument("--only", help="une seule suite",
                        choices=sorted(list(SUITES) + [name for name, _ in CHECKS_FIRST + CHECKS_LAST]))
    parser.add_argument("--script", default=DEFAULT_SCRIPT, help="supervisor.py a tester")
    args = parser.parse_args(argv)
    script = os.path.abspath(args.script)
    if not os.path.isfile(script):
        print("supervisor.py introuvable : %s" % script)
        return 2
    failed = not _run_checks(CHECKS_FIRST, script, args.only)
    for key, (golden_name, suite) in SUITES.items():
        if args.only and args.only != key:
            continue
        print("[%s]" % key)
        actual = suite(script)
        if actual is None:
            print("  ignoree : pas d'install.py a cote de %s" % script)
            continue
        if args.update:
            _save(golden_name, actual)
            print("  reference golden/%s.json ecrite (%d entrees)" % (golden_name, len(actual)))
        elif not _compare(golden_name, actual):
            failed = True
    if not _run_checks(CHECKS_LAST, script, args.only):
        failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
