#!/usr/bin/env python3
"""Journal des appels de skills faits par le modele.

Branche en hook PreToolUse avec `matcher: "Skill"` : Claude Code envoie sur stdin un JSON
(`tool_name`, `tool_input`, `session_id`, `cwd`...). Le script ajoute une ligne JSON au journal
`~/.claude/skill-usage/skill-usage.jsonl`, ou au fichier nomme par la variable d'environnement
SKILL_USAGE_LOG. Un `/nom` tape par l'utilisateur ne passe pas par PreToolUse : il n'est donc pas
journalise ici.

Usage :
  python log_skill_usage.py              # mode hook : lit stdin, ecrit le journal
  python log_skill_usage.py --summary    # nombre d'appels par skill
  python log_skill_usage.py --self-test  # auto-test

Le mode hook n'ecrit rien sur stdout et sort en 0 : un incident de lecture ou d'ecriture est trace
sur stderr, sans bloquer l'appel de skill. Seul le nom du skill est retenu, pas ses arguments.
"""

import json
import os
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LOG = Path.home() / ".claude" / "skill-usage" / "skill-usage.jsonl"


def log_path():
    """Journal cible : SKILL_USAGE_LOG s'il est defini, sinon le dossier de l'utilisateur."""
    override = os.environ.get("SKILL_USAGE_LOG")
    return Path(override).expanduser() if override else DEFAULT_LOG


def build_entry(payload, now=None):
    """Construit la ligne de journal, ou None si ce n'est pas un appel de skill."""
    if not isinstance(payload, dict) or payload.get("tool_name") != "Skill":
        return None
    tool_input = payload.get("tool_input")
    skill = tool_input.get("skill") if isinstance(tool_input, dict) else None
    if not isinstance(skill, str) or not skill:
        return None
    now = now or datetime.now(timezone.utc)
    return {
        "ts": now.isoformat(timespec="seconds"),
        "skill": skill,
        "session": payload.get("session_id"),
        "cwd": payload.get("cwd"),
    }


def append(entry, log=None):
    log = log or log_path()
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def parse_line(line):
    """Renvoie l'entree JSON d'une ligne du journal, ou None si elle est illisible ou n'est pas un objet."""
    try:
        record = json.loads(line)
    except ValueError:
        return None
    return record if isinstance(record, dict) else None


def read_entries(log=None):
    """Renvoie (entrees, nombre de lignes ignorees)."""
    log = log or log_path()
    if not log.exists():
        return [], 0
    entries = []
    skipped = 0
    for line in log.read_text(encoding="utf-8").splitlines():
        entry = parse_line(line)
        if entry is None:
            skipped += 1
        else:
            entries.append(entry)
    return entries, skipped


def summary(entries):
    counts = Counter(e.get("skill", "?") for e in entries)
    if not counts:
        return "Aucun appel de skill journalise."
    width = max(len(name) for name in counts)
    lines = ["%-*s  %d" % (width, name, n) for name, n in counts.most_common()]
    return "\n".join(lines + ["", "Total : %d appel(s)" % sum(counts.values())])


def check(condition, label):
    """Verification d'auto-test, active meme avec `python -O`."""
    if not condition:
        raise AssertionError(label)


def test_build_entry():
    check(build_entry({"tool_name": "Bash", "tool_input": {"command": "ls"}}) is None, "autre outil")
    check(build_entry({"tool_name": "Skill", "tool_input": {}}) is None, "skill absent")
    check(build_entry({"tool_name": "Skill", "tool_input": {"skill": ""}}) is None, "skill vide")
    check(build_entry("pas un objet") is None, "payload non objet")
    entry = build_entry({"tool_name": "Skill", "tool_input": {"skill": "adr-check", "args": "secret"},
                         "session_id": "s1", "cwd": "projet"})
    check(entry["skill"] == "adr-check" and entry["session"] == "s1", "champs retenus")
    check(entry["cwd"] == "projet", "dossier de travail retenu")
    check("args" not in entry, "arguments non retenus")
    return entry


def test_log(entry):
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "sous" / "log.jsonl"
        check(read_entries(log) == ([], 0), "journal absent")
        append(entry, log)
        append(dict(entry, skill="adr-audit"), log)
        append(entry, log)
        with log.open("a", encoding="utf-8") as fh:
            fh.write("ligne corrompue\n3\nnull\n")
        entries, skipped = read_entries(log)
        check(len(entries) == 3, "trois entrees valides")
        check(skipped == 3, "trois lignes ignorees")
        check(summary(entries).splitlines()[0].split() == ["adr-check", "2"], "comptage par skill")


def self_test():
    test_log(test_build_entry())
    print("Auto-test OK")
    return 0


def run_summary():
    entries, skipped = read_entries()
    print(summary(entries))
    if skipped:
        print("%d ligne(s) illisible(s) ignoree(s)" % skipped, file=sys.stderr)
    return 0


def run_hook():
    """Mode hook : un echec de lecture ou d'ecriture est trace sur stderr, jamais bloquant."""
    try:
        entry = build_entry(json.load(sys.stdin))
        if entry:
            append(entry)
    except (OSError, ValueError) as exc:
        print("log_skill_usage : appel non journalise (%s)" % exc, file=sys.stderr)
    return 0


def main(argv):
    if "--self-test" in argv:
        return self_test()
    if "--summary" in argv:
        return run_summary()
    return run_hook()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
