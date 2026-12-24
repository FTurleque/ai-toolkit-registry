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
from typing import NamedTuple


SPRINTS = Path("docs", "project", "sprints")
MAX_PARALLEL = 3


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
            check(isinstance(spec.get(field), list), f"{name} {field} doit être une liste")
            for item in spec[field]:
                identifier(item)
    check(group, f"Sprint vide {sid}")
    for spec in group.values():
        for dep in spec["after"]:
            check(dep in changes.values(), f"Dépendance absente ou future {dep}")
    return group


def bounded(plan, field, default=None):
    value = plan.get(field, default)
    check(type(value) is int and 1 <= value <= MAX_PARALLEL, f"{field} attendu de 1 à {MAX_PARALLEL}")
    return value


def read_schedule(plan):
    """Sprints dans l'ordre du plan, chacun avec ses vagues."""
    limit = bounded(plan, "parallel")
    identifier(plan["campaign"])
    seen, changes, specs, result = set(), {}, {}, []
    for sprint in plan["sprints"]:
        sid = identifier(sprint["id"])
        check(sid.lower() != "campaigns" and sid.lower() not in seen, "Sprint réservé ou en double")
        seen.add(sid.lower())
        group = sprint_group(sprint, changes, sid)
        specs.update(group)
        result.append((sid, list(waves(group, limit))))
    check(result, "Campagne vide")
    return result, specs


def names_of(batches):
    return [name for batch in batches for name in batch]


def count_tasks(schedule, folders):
    """Tâches de chaque change, lues dans le dossier où son sprint se déroule."""
    errors, counts = [], {}
    with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
        jobs = {name: pool.submit(inspect_change, folders[sid], name)
                for sid, batches in schedule for name in names_of(batches)}
        for name, job in jobs.items():
            try:
                counts[name] = job.result()
            except (OSError, ValueError) as error:
                errors.append(f"{name} — {error}")
    check(not errors, "\n".join(errors))
    return counts


def delivery_mode(plan):
    """Portée approuvée. Un plan muet reste limité au suivi local."""
    mode = plan.get("delivery", "local")
    check(mode in ("local", "merge"), "delivery attendu local ou merge")
    return mode


def collide(left, right, specs):
    """Deux sprints qui partagent un verrou ou une dépendance ne se déroulent pas ensemble."""
    for one, other in ((left, right), (right, left)):
        for name in one:
            if set(specs[name]["after"]) & set(other):
                return True
    locks = [{lock for name in names for lock in specs[name]["locks"]} for names in (left, right)]
    return bool(locks[0] & locks[1])


def held_back(specs, done, suspended):
    """Changes suspendus et tous ceux qui en dépendent, même de loin."""
    held = set(suspended) - done
    while True:
        more = {name for name in specs.keys() - done - held if held & set(specs[name]["after"])}
        if not more:
            return held
        held |= more


class Progress(NamedTuple):
    """Avancement : changes intégrés, sprints livrés, sprints ouverts sur disque, changes écartés."""
    done: set
    delivered: set
    begun: set = frozenset()
    suspended: tuple = ()


def free_sprints(schedule, specs, closed):
    """Sprints non clos, sans collision avec un sprint antérieur lui aussi non clos."""
    waiting, free = [], []
    for sid, batches in schedule:
        if sid in closed:
            continue
        names = names_of(batches)
        if not any(collide(names, earlier, specs) for earlier in waiting):
            free.append(sid)
        waiting.append(names)
    return free


def allot(free, limit, started, held):
    """Un sprint commencé garde sa place. Un sprint dont tout le reste est retenu n'en occupe pas."""
    kept = [sid for sid in free if sid in started or sid in held]
    room = max(0, limit - sum(sid not in held for sid in kept))
    fresh = [sid for sid in free if sid not in kept][:room]
    return [sid for sid in free if sid in kept or sid in fresh]


def scope(plan, remaining, delivered):
    """Sprints clos et nombre de sprints ouverts, selon la portée approuvée."""
    if delivery_mode(plan) == "merge":
        return delivered, bounded(plan, "parallel_sprints", 1)
    return {sid for sid, names in remaining.items() if not names}, 1


def held_sprints(specs, remaining, progress):
    """Sprints dont tous les changes restants sont écartés ou dépendent d'un change écarté."""
    retained = held_back(specs, progress.done, progress.suspended)
    return {sid for sid, names in remaining.items() if names and retained.issuperset(names)}


def closing_sprints(plan, opened, remaining, held):
    """Sprints à livrer : soldés, ou réduits à des changes écartés quand la portée va jusqu'à la fusion."""
    partial = held if delivery_mode(plan) == "merge" else set()
    return [sid for sid in opened if not remaining[sid] or sid in partial]


def next_step(schedule, specs, plan, progress):
    """Sprints ouverts, changes débloqués, puis sprints à livrer."""
    done = progress.done
    everything = {sid: names_of(batches) for sid, batches in schedule}
    remaining = {sid: [name for name in names if name not in done] for sid, names in everything.items()}
    held = held_sprints(specs, remaining, progress)
    started = progress.begun | {sid for sid, names in everything.items() if not done.isdisjoint(names)}
    closed, limit = scope(plan, remaining, progress.delivered)
    opened = allot(free_sprints(schedule, specs, closed), limit, started, held)
    pending = names_of(remaining[sid] for sid in opened)
    unblocked = [name for name in pending if done.issuperset(specs[name]["after"])]
    return opened, unblocked, closing_sprints(plan, opened, remaining, held)


def sprint_rows(batches, done, active, retained, counts):
    rows = []
    for index, batch in enumerate(batches, 1):
        for name in batch:
            state = "En attente"
            if name in done:
                state = "Intégré localement"
            elif name in retained:
                state = "Écarté"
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


def sprint_folders(root, plan):
    """Worktree de chaque sprint s'il existe, sinon le dossier de campagne."""
    folders = {}
    merge = delivery_mode(plan) == "merge"
    home = repository(root) / ".claude" / "worktrees"
    for index, sprint in enumerate(plan["sprints"], 1):
        folder = home / f"fury-{plan['campaign']}-s{index}"
        own = merge and folder.is_dir()
        if own:
            check(folder.resolve() == home.resolve() / folder.name, f"Worktree redirigé {folder}")
        folders[sprint["id"]] = folder.resolve() if own else root
    return folders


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
    db.execute("CREATE TABLE IF NOT EXISTS left_out (name TEXT PRIMARY KEY)")
    db.execute("INSERT OR IGNORE INTO plan VALUES (?)", (digest,))
    check(db.execute("SELECT COUNT(*) FROM plan").fetchone()[0] == 1,
          "Plan modifié, nouvelle révision nécessaire")
    done = {row[0] for row in db.execute("SELECT name FROM integrated")}
    delivered = {row[0] for row in db.execute("SELECT sprint FROM delivered")}
    left = {row[0] for row in db.execute("SELECT name FROM left_out")}
    return done, delivered, left


def record(db, request, progress, step, counts):
    """Inscrire l'intégration d'un change ou la livraison d'un sprint."""
    action, target = request
    _, unblocked, closing = step
    if action == "accept":
        check(target in unblocked, "Change déjà intégré ou non débloqué")
        check(counts[target][1] == 0, "Tâches encore ouvertes")
        db.execute("INSERT INTO integrated VALUES (?)", (target,))
        progress.done.add(target)
    elif action == "deliver":
        check(target in closing, "Sprint non soldé, déjà livré ou hors portée")
        db.execute("INSERT INTO delivered VALUES (?)", (target,))
        progress.delivered.add(target)


def set_aside(db, names):
    """Écarter des changes de la campagne, sans retour."""
    db.executemany("INSERT OR IGNORE INTO left_out VALUES (?)", [(name,) for name in names])


def leave_out(db, batches, progress):
    """Un sprint se livre une fois : ses changes non intégrés sortent de la campagne."""
    names = [name for name in names_of(batches) if name not in progress.done]
    set_aside(db, names)
    return progress._replace(suspended=tuple({*progress.suspended, *names}))


def run(root, plan, action, target=None, suspended=()):
    root = root.resolve()
    schedule, specs = read_schedule(plan)
    mode = delivery_mode(plan)
    bounded(plan, "parallel_sprints", 1)
    folders = sprint_folders(root, plan)
    if action == "plan":
        opened = next_step(schedule, specs, plan, Progress(set(), set()))[0]
        return {"waves": schedule, "tasks_total_open": count_tasks(schedule, folders),
                "delivery": mode, "first_sprints": opened}
    check(specs.keys() >= set(suspended), "Change suspendu inconnu")
    check(plan["approved"] is True, "Plan non approuvé")
    begun = {sid for sid, folder in folders.items() if folder != root}
    db = open_journal(root, plan["campaign"])
    try:
        db.execute("BEGIN IMMEDIATE")
        done, delivered, left = load_state(db, plan)
        set_aside(db, suspended)
        current = [(sid, batches) for sid, batches in schedule if sid not in delivered]
        counts = count_tasks(current, folders)
        check(all(counts[n][1] == 0 for n in done if n in counts),
              "Tâche rouverte ou worktree de sprint absent, révision requise")
        progress = Progress(done, delivered, begun, tuple(left.union(suspended)))
        record(db, (action, target), progress, next_step(schedule, specs, plan, progress), counts)
        if action == "deliver":
            progress = leave_out(db, dict(schedule)[target], progress)
        opened, unblocked, closing = next_step(schedule, specs, plan, progress)
        retained = held_back(specs, done, progress.suspended)
        active = compatible({n: specs[n] for n in unblocked if n not in retained}, plan["parallel"])
        for sid, batches in current:
            rows = sprint_rows(batches, done, active, retained, counts)
            render(folders[sid], sid, rows, plan["campaign"])
        db.commit()
        return {"delivery": mode, "ready": active, "to_deliver": closing,
                "sprints": {sid: str(folders[sid]) for sid in opened},
                "integrated": sorted(done), "delivered": sorted(delivered), "left_out": sorted(retained)}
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


def catalog(root):
    """Manifestes du catalogue local, liens symboliques refusés."""
    directory = root / SPRINTS / "campaigns"
    return sorted(directory.glob("*.json")) if directory.resolve() == directory else []


def read_manifest(path):
    check(not path.is_symlink() and path.resolve() == path and path.is_file(),
          "Manifeste absent ou redirigé")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_manifest(root, selection):
    """Sélectionner un fichier du catalogue local sans ouvrir le chemin fourni."""
    root = root.resolve(strict=True)
    label = selection.replace('\\', "/").removeprefix("./")
    for candidate in catalog(root):
        if candidate.relative_to(root).as_posix() == label:
            return read_manifest(candidate)
    raise ValueError("Manifeste attendu dans docs/project/sprints/campaigns/<nom>.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["plan", "resume", "accept", "deliver"])
    parser.add_argument("manifest")
    parser.add_argument("target", nargs="?", help="change pour accept, sprint pour deliver")
    parser.add_argument("--suspend", action="append", default=[], metavar="CHANGE",
                        help="écarter pour de bon un change bloqué, répétable : son sprint se livre sans lui")
    args = parser.parse_args()
    try:
        manifest = load_manifest(Path.cwd(), args.manifest)
        state = run(Path.cwd(), manifest, args.action, args.target, args.suspend)
        print(json.dumps(state, indent=2))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
