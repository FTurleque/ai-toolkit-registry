"""Planificateur local FURY. Aucun accès réseau, shell ou moteur Docker."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(name):
    check(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", name),
          f"Identifiant invalide {name!r}")
    return name


def inside(root, path):
    check(path.resolve().is_relative_to(root), f"Chemin extérieur {path}")
    return path


def waves(changes, limit):
    pending = dict(changes)
    while pending:
        batch, busy = [], set()
        for name, spec in pending.items():
            if busy.intersection(spec["locks"]) or pending.keys() & set(spec["after"]):
                continue
            batch.append(name)
            busy.update(spec["locks"])
            if len(batch) == limit:
                break
        check(batch, f"Cycle de dépendances parmi {list(pending)}")
        for name in batch:
            del pending[name]
        yield batch


def inspect_change(root, name):
    folder = inside(root, root / "openspec" / "changes" / name)
    texts = []
    for filename in ("proposal.md", "tasks.md"):
        path = inside(root, folder / filename)
        document = path.read_text(encoding="utf-8")
        check(document.strip(), f"{path} vide")
        texts.append(document)
    boxes = re.findall(r"^\s*[-*] \[([ xX])\]", texts[1], re.M)
    check(boxes, f"{name} sans tâche cochable")
    return len(boxes), boxes.count(" ")


def sprint_group(sprint, changes, sid):
    group = {}
    for spec in sprint["changes"]:
        name = identifier(spec["id"])
        check(name.lower() != "archive" and name.lower() not in changes, "Change réservé ou en double")
        changes[name.lower()] = name
        group[name] = spec
        for field in ("after", "locks"):
            check(isinstance(spec[field], list), f"{name} {field} doit être une liste")
            for item in spec[field]:
                identifier(item)
    check(group, f"Sprint vide {sid}")
    for spec in group.values():
        for dep in spec["after"]:
            check(dep in changes.values(), f"Dépendance absente ou future {dep}")
    return group


def prepare(root, plan):
    limit = plan["parallel"]
    check(type(limit) is int and 1 <= limit <= 3, "Parallélisme attendu de 1 à 3")
    identifier(plan["campaign"])
    seen, changes = set(), {}
    errors, result = [], []
    for sprint in plan["sprints"]:
        sid = identifier(sprint["id"])
        check(sid.lower() not in seen, "Sprint en double")
        seen.add(sid.lower())
        group = sprint_group(sprint, changes, sid)
        result.append((sid, list(waves(group, limit))))
    check(result, "Campagne vide")
    with ThreadPoolExecutor(max_workers=limit) as pool:
        jobs = {n: pool.submit(inspect_change, root, n) for n in changes.values()}
        counts = {}
        for name, job in jobs.items():
            try:
                counts[name] = job.result()
            except (OSError, ValueError) as error:
                errors.append(f"{name} — {error}")
    check(not errors, "\n".join(errors))
    return result, counts


def next_batch(schedule, done):
    for _, batches in schedule:
        for batch in batches:
            remaining = [name for name in batch if name not in done]
            if remaining:
                return remaining
    return []


def sprint_rows(batches, done, active, counts):
    rows = []
    for index, batch in enumerate(batches, 1):
        for name in batch:
            state = "En attente"
            if name in done:
                state = "Intégré localement"
            elif name in active:
                state = "Prêt"
            total, left = counts[name]
            rows.append(f"| {name} | {index} | {total-left}/{total} | {state} |")
    return rows


def run(root, plan, action, change=None):
    root = root.resolve()
    schedule, counts = prepare(root, plan)
    if action == "plan":
        return {"waves": schedule, "tasks_total_open": counts}
    check(plan["approved"] is True, "Plan non approuvé")
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    key = hashlib.sha256(str(root).encode()).hexdigest()
    directory = Path.home() / ".fury" / key
    check(not directory.resolve().is_relative_to(root), "Journal interne au projet")
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / (plan["campaign"] + ".db"))
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS plan (digest TEXT PRIMARY KEY)")
        db.execute("CREATE TABLE IF NOT EXISTS integrated (name TEXT PRIMARY KEY)")
        db.execute("INSERT OR IGNORE INTO plan VALUES (?)", (digest,))
        check(db.execute("SELECT COUNT(*) FROM plan").fetchone()[0] == 1,
              "Plan modifié, nouvelle révision nécessaire")
        done = {row[0] for row in db.execute("SELECT name FROM integrated")}
        check(all(counts[n][1] == 0 for n in done), "Tâche rouverte, révision requise")
        if action == "accept":
            check(change in next_batch(schedule, done), "Change hors vague active")
            check(counts[change][1] == 0, "Tâches encore ouvertes")
            db.execute("INSERT INTO integrated VALUES (?)", (change,))
            done.add(change)
        active = next_batch(schedule, done)
        for sid, batches in schedule:
            rows = sprint_rows(batches, done, active, counts)
            render(root, sid, rows, plan["campaign"])
        db.commit()
        return {"ready": active, "integrated": sorted(done)}
    finally:
        db.close()


def has_marker(target, marker):
    return target.read_text(encoding="utf-8").startswith(marker + "\n")


def write_atomically(target, content):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False, mode="w",
                                     encoding="utf-8", newline="\n") as staging:
        staging.write(content)
    try:
        os.replace(staging.name, target)
    finally:
        Path(staging.name).unlink(missing_ok=True)


def render(root, sprint, rows, campaign):
    target = inside(root, root / "docs" / "sprints" / sprint / "SUIVI.md")
    marker = f"<!-- FURY {campaign} -->"
    check(not target.is_symlink(), "Lien symbolique refusé")
    check(not target.exists() or has_marker(target, marker), f"Tableau existant protégé {target}")
    content = "\n".join([marker, f"# {sprint} · {campaign}", "",
                         "Suivi local déclaré par le pilote. CI et fusion non vérifiées.", "",
                         "| Change | Vague | Tâches | État |", "|---|---:|---:|---|", *rows, ""])
    write_atomically(target, content)


def load_manifest(root, selection):
    """Sélectionner un fichier du catalogue local sans ouvrir le chemin fourni."""
    root = root.resolve(strict=True)
    label = selection.replace('\\', "/").removeprefix("./")
    directory = root / "docs" / "sprints" / "campaigns"
    candidates = [root / "campaign.json"]
    if directory.resolve() == directory and directory.is_dir():
        candidates.extend(directory.glob("*.json"))
    for candidate in candidates:
        if candidate.relative_to(root).as_posix() != label:
            continue
        check(not candidate.is_symlink() and candidate.resolve() == candidate
              and candidate.is_file(), "Manifeste absent ou redirigé")
        return json.loads(candidate.read_text(encoding="utf-8-sig"))
    raise ValueError("Utiliser campaign.json ou docs/sprints/campaigns/<nom>.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "resume", "accept"])
    parser.add_argument("manifest")
    parser.add_argument("change", nargs="?")
    args = parser.parse_args()
    try:
        manifest = load_manifest(Path.cwd(), args.manifest)
        print(json.dumps(run(Path.cwd(), manifest, args.action, args.change), indent=2))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
