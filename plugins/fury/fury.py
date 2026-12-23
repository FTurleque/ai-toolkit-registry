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


SPRINTS = Path("docs", "project", "sprints")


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


def compatible(candidates, limit):
    """Premiers changes réalisables ensemble, sans verrou partagé."""
    batch, busy = [], set()
    for name, spec in candidates.items():
        if len(batch) == limit:
            break
        if not busy.intersection(spec["locks"]):
            batch.append(name)
            busy.update(spec["locks"])
    return batch


def waves(changes, limit):
    pending = dict(changes)
    while pending:
        free = {name: spec for name, spec in pending.items() if not pending.keys() & set(spec["after"])}
        batch = compatible(free, limit)
        check(batch, f"Cycle de dépendances parmi {list(pending)}")
        for name in batch:
            del pending[name]
        yield batch


def change_folder(root, name):
    """Unique dossier du change, actif ou archivé et daté."""
    base = root / "openspec" / "changes"
    dated = re.compile(r"\d{4}-\d{2}-\d{2}-" + re.escape(name))
    found = [path for path in (base / "archive").glob("*") if dated.fullmatch(path.name)]
    if (base / name).is_dir():
        found.append(base / name)
    check(len(found) == 1, f"{name} attendu une fois, actif ou archivé, trouvé {len(found)}")
    return found[0]


def inspect_change(root, name):
    folder = inside(root, change_folder(root, name))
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
    seen, changes, specs = set(), {}, {}
    errors, result = [], []
    for sprint in plan["sprints"]:
        sid = identifier(sprint["id"])
        check(sid.lower() != "campaigns" and sid.lower() not in seen, "Sprint réservé ou en double")
        seen.add(sid.lower())
        group = sprint_group(sprint, changes, sid)
        specs.update(group)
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
    return result, specs, counts


def delivery_mode(plan):
    """Portée approuvée. Un plan muet reste limité au suivi local."""
    mode = plan.get("delivery", "local")
    check(mode in ("local", "merge"), "delivery attendu local ou merge")
    return mode


def next_step(schedule, specs, done, delivered, mode):
    """Changes débloqués du sprint courant, puis sprint soldé qui attend sa livraison."""
    for sid, batches in schedule:
        remaining = [name for batch in batches for name in batch if name not in done]
        if remaining:
            return [name for name in remaining if done.issuperset(specs[name]["after"])], None
        if mode == "merge" and sid not in delivered:
            return [], sid
    return [], None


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


def repository(root):
    """Dépôt principal, commun à tous ses worktrees."""
    link = root / ".git"
    if not link.is_file():
        return root
    gitdir = root / link.read_text(encoding="utf-8").removeprefix("gitdir:").strip()
    common = gitdir / "commondir"
    if not common.is_file():
        return root
    return (gitdir / common.read_text(encoding="utf-8").strip()).resolve().parent


def open_journal(root, campaign):
    key = hashlib.sha256(str(repository(root)).encode()).hexdigest()
    directory = Path.home() / ".fury" / key
    check(not directory.resolve().is_relative_to(root), "Journal interne au projet")
    directory.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(directory / (campaign + ".db"))


def load_state(db, plan):
    digest = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    db.execute("CREATE TABLE IF NOT EXISTS plan (digest TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS integrated (name TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS delivered (sprint TEXT PRIMARY KEY)")
    db.execute("INSERT OR IGNORE INTO plan VALUES (?)", (digest,))
    check(db.execute("SELECT COUNT(*) FROM plan").fetchone()[0] == 1,
          "Plan modifié, nouvelle révision nécessaire")
    done = {row[0] for row in db.execute("SELECT name FROM integrated")}
    delivered = {row[0] for row in db.execute("SELECT sprint FROM delivered")}
    return done, delivered


def run(root, plan, action, target=None, suspended=()):
    root = root.resolve()
    schedule, specs, counts = prepare(root, plan)
    mode = delivery_mode(plan)
    if action == "plan":
        return {"waves": schedule, "tasks_total_open": counts, "delivery": mode}
    check(specs.keys() >= set(suspended), "Change suspendu inconnu")
    check(plan["approved"] is True, "Plan non approuvé")
    db = open_journal(root, plan["campaign"])
    try:
        db.execute("BEGIN IMMEDIATE")
        done, delivered = load_state(db, plan)
        check(all(counts[n][1] == 0 for n in done), "Tâche rouverte, révision requise")
        unblocked, closing = next_step(schedule, specs, done, delivered, mode)
        if action == "accept":
            check(target in unblocked, "Change déjà intégré ou non débloqué")
            check(counts[target][1] == 0, "Tâches encore ouvertes")
            db.execute("INSERT INTO integrated VALUES (?)", (target,))
            done.add(target)
        elif action == "deliver":
            check(closing is not None and target == closing, "Sprint non soldé, déjà livré ou hors portée")
            db.execute("INSERT INTO delivered VALUES (?)", (target,))
            delivered.add(target)
        unblocked, closing = next_step(schedule, specs, done, delivered, mode)
        active = compatible({n: specs[n] for n in unblocked if n not in suspended}, plan["parallel"])
        for sid, batches in schedule:
            rows = sprint_rows(batches, done, active, counts)
            render(root, sid, rows, plan["campaign"])
        db.commit()
        return {"delivery": mode, "ready": active, "to_deliver": closing,
                "integrated": sorted(done), "delivered": sorted(delivered)}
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
    target = inside(root, root / SPRINTS / sprint / "SUIVI.md")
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
    directory = root / SPRINTS / "campaigns"
    candidates = directory.glob("*.json") if directory.resolve() == directory else []
    for candidate in candidates:
        if candidate.relative_to(root).as_posix() != label:
            continue
        check(not candidate.is_symlink() and candidate.resolve() == candidate
              and candidate.is_file(), "Manifeste absent ou redirigé")
        return json.loads(candidate.read_text(encoding="utf-8-sig"))
    raise ValueError("Manifeste attendu dans docs/project/sprints/campaigns/<nom>.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "resume", "accept", "deliver"])
    parser.add_argument("manifest")
    parser.add_argument("target", nargs="?", help="change pour accept, sprint pour deliver")
    parser.add_argument("--suspend", action="append", default=[], metavar="CHANGE",
                        help="écarter un change bloqué des changes prêts, répétable")
    args = parser.parse_args()
    try:
        manifest = load_manifest(Path.cwd(), args.manifest)
        state = run(Path.cwd(), manifest, args.action, args.target, args.suspend)
        print(json.dumps(state, indent=2))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
