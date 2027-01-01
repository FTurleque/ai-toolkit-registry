"""Planificateur local FURY. Aucun accès réseau, shell ou moteur Docker."""
import argparse
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from typing import NamedTuple


SPRINTS = Path("docs", "project", "sprints")
MAX_PARALLEL = 3
MAX_CHANGES = 12
MAX_OPEN_TASKS = 15


def check(ok, message):
    if not ok:
        raise ValueError(message)


def identifier(name):
    check(isinstance(name, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}", name),
          f"Identifiant invalide {name!r}")
    return name


class Integration(NamedTuple):
    """Change rendu par le pilote, avec les agents qui l'ont relu."""
    change: str
    reviewers: tuple


def check_reviewers(names):
    """Nom complet de chaque agent, avec celui de son plugin s'il en a un."""
    check(names, "Relecteur attendu pour accept")
    for name in names:
        check(isinstance(name, str) and re.fullmatch(r"[\w-]{1,80}(:[\w-]{1,80}){0,3}", name),
              f"Relecteur invalide {name!r}")
        check(name not in ("developer", "fury:developer"), "Le relecteur doit être un autre agent que l'auteur")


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


def read_schedule(plan):
    """Changes de chaque sprint, leurs fiches dans l'ordre du plan, puis les vagues de la campagne."""
    limit = plan.get("parallel")
    check(type(limit) is int and 1 <= limit <= MAX_PARALLEL, f"parallel attendu de 1 à {MAX_PARALLEL}")
    check("parallel_sprints" not in plan,
          "Campagne FURY 0.5 : reprendre ses changes restants dans une nouvelle campagne")
    identifier(plan["campaign"])
    seen, changes, specs, sprints = set(), {}, {}, {}
    for sprint in plan["sprints"]:
        sid = identifier(sprint["id"])
        check(sid.lower() != "campaigns" and sid.lower() not in seen, "Sprint réservé ou en double")
        seen.add(sid.lower())
        group = sprint_group(sprint, changes, sid)
        specs.update(group)
        sprints[sid] = list(group)
    check(sprints, "Campagne vide")
    return sprints, specs, list(waves(specs, limit))


def count_tasks(root, names):
    """Tâches de chaque change, total et ouvertes."""
    errors, counts = [], {}
    with ThreadPoolExecutor(max_workers=MAX_PARALLEL) as pool:
        jobs = {name: pool.submit(inspect_change, root, name) for name in names}
        for name, job in jobs.items():
            try:
                counts[name] = job.result()
            except (OSError, ValueError) as error:
                errors.append(f"{name} — {error}")
    check(not errors, "\n".join(errors))
    return counts


def motivated(spec):
    """Raison écrite pour laquelle un gros change ne se découpe pas."""
    reason = spec.get("indivisible")
    return isinstance(reason, str) and bool(reason.strip())


def check_size(specs, counts):
    """Bornes d'un plan en préparation. Un plan déjà approuvé garde celles de son accord."""
    check(len(specs) <= MAX_CHANGES,
          f"{len(specs)} changes, {MAX_CHANGES} au plus par campagne : garder les premiers, le reste ensuite")
    large = [f"{name} ({counts[name][1]})" for name, spec in specs.items()
             if counts[name][1] > MAX_OPEN_TASKS and not motivated(spec)]
    check(not large, f"Plus de {MAX_OPEN_TASKS} tâches ouvertes, à découper ou motiver dans indivisible : "
                     + ", ".join(large))


def delivery_mode(plan):
    """Portée approuvée. Un plan muet reste limité au suivi local."""
    mode = plan.get("delivery", "local")
    check(mode in ("local", "merge"), "delivery attendu local ou merge")
    return mode


def authorized_files(plan):
    """ADR que l'accord ouvre à la modification, par leur chemin exact : les hooks des dépôts le comparent tel quel."""
    files = plan.get("authorized_files", [])
    check(isinstance(files, list), "authorized_files doit être une liste")
    for name in files:
        check(isinstance(name, str) and re.fullmatch(r"(?:\w[\w. -]*/)+\w[\w. -]*\.md", name),
              f"authorized_files attend le chemin exact d'un ADR, depuis la racine du dépôt {name!r}")
    return files


def held_back(specs, done, suspended):
    """Changes suspendus et tous ceux qui en dépendent, même de loin."""
    held = set(suspended) - done
    while True:
        more = {name for name in specs.keys() - done - held if held & set(specs[name]["after"])}
        if not more:
            return held
        held |= more


class Progress(NamedTuple):
    """Journal : changes intégrés, sprints livrés, changes écartés, changes confiés à un agent, relecteurs."""
    done: set
    delivered: set
    suspended: set
    started: set
    reviewers: dict


def assign(specs, limit, progress):
    """Changes à réaliser maintenant. Un change déjà confié garde sa place et ses verrous."""
    held = held_back(specs, progress.done, progress.suspended)
    free = [name for name, spec in specs.items()
            if name not in progress.done | held and progress.done.issuperset(spec["after"])]
    first = sorted(free, key=lambda name: name not in progress.started)
    chosen = compatible({name: specs[name] for name in first}, limit)
    return [name for name in free if name in chosen]


def change_worktrees(plan, specs, names):
    """Nom court du worktree de chaque change, d'après son rang dans le plan."""
    ranks = {name: rank for rank, name in enumerate(specs, 1)}
    return {name: f"fury-{plan['campaign']}-c{ranks[name]}" for name in names}


def sprint_rows(names, wave_of, states, counts, reviewers):
    """Lignes du tableau. La colonne des relecteurs n'apparaît que si le journal en connaît un."""
    rows = ["| Change | Vague | Tâches | État |", "|---|---:|---:|---|"]
    for name in names:
        total, open_tasks = counts[name]
        rows.append(f"| {name} | {wave_of[name]} | {total-open_tasks}/{total} | {states.get(name, 'En attente')} |")
    if not reviewers:
        return rows
    column = [" Relecteur |", "---|", *(f" {reviewers.get(name, '—')} |" for name in names)]
    return [row + cell for row, cell in zip(rows, column)]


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
    db.execute("CREATE TABLE IF NOT EXISTS left_out (name TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS started (name TEXT PRIMARY KEY)")
    db.execute("CREATE TABLE IF NOT EXISTS reviewed (name TEXT PRIMARY KEY, reviewer TEXT NOT NULL)")
    db.execute("INSERT OR IGNORE INTO plan VALUES (?)", (digest,))
    check(db.execute("SELECT COUNT(*) FROM plan").fetchone()[0] == 1,
          "Plan modifié, nouvelle révision nécessaire")
    return Progress({row[0] for row in db.execute("SELECT name FROM integrated")},
                    {row[0] for row in db.execute("SELECT sprint FROM delivered")},
                    {row[0] for row in db.execute("SELECT name FROM left_out")},
                    {row[0] for row in db.execute("SELECT name FROM started")},
                    dict(db.execute("SELECT name, reviewer FROM reviewed")))


def suspend(db, specs, names, progress):
    """Écarter des changes, sans retour. Un change intégré puis annulé perd son intégration."""
    needed = {dep for name in progress.done - names for dep in specs[name]["after"]}
    check(needed.isdisjoint(names), "Un change intégré dépend du change à écarter")
    db.executemany("DELETE FROM integrated WHERE name = ?", [(name,) for name in names])
    db.executemany("DELETE FROM reviewed WHERE name = ?", [(name,) for name in names])
    progress.done.difference_update(names)
    for name in names:
        progress.reviewers.pop(name, None)
    db.executemany("INSERT OR IGNORE INTO left_out VALUES (?)", [(name,) for name in names])
    progress.suspended.update(names)


def accept(db, integration, ready, counts, progress):
    target, reviewers = integration.change, ", ".join(integration.reviewers)
    check(target in ready, "Change déjà intégré, écarté ou non attribué")
    check(counts[target][1] == 0, "Tâches encore ouvertes")
    db.execute("INSERT INTO integrated VALUES (?)", (target,))
    db.execute("INSERT OR REPLACE INTO reviewed VALUES (?, ?)", (target, reviewers))
    progress.done.add(target)
    progress.reviewers[target] = reviewers


def deliver(db, sprints, state, progress):
    check(state["to_deliver"], "Campagne non soldée, déjà livrée ou limitée au suivi local")
    db.executemany("INSERT OR IGNORE INTO delivered VALUES (?)", [(sid,) for sid in sprints])
    progress.delivered.update(sprints)


def describe(plan, sprints, specs, progress):
    """État rendu au pilote : quoi réaliser, puis s'il faut livrer."""
    ready = assign(specs, plan["parallel"], progress)
    closed = progress.delivered.issuperset(sprints)
    mode = delivery_mode(plan)
    return {"delivery": mode, "ready": ready, "worktrees": change_worktrees(plan, specs, ready),
            "to_deliver": mode == "merge" and not ready and not closed, "delivered": closed,
            "integrated": sorted(progress.done),
            "left_out": sorted(held_back(specs, progress.done, progress.suspended)),
            "reviewers": progress.reviewers}


def write_tables(root, plan, schedule, state, counts):
    """Tableau de chaque sprint non livré."""
    sprints, batches = schedule
    wave_of = {name: index for index, batch in enumerate(batches, 1) for name in batch}
    states = (dict.fromkeys(state["ready"], "Prêt") | dict.fromkeys(state["left_out"], "Écarté")
              | dict.fromkeys(state["integrated"], "Intégré localement"))
    for sid, names in sprints.items():
        render(root, sid, sprint_rows(names, wave_of, states, counts, state["reviewers"]), plan["campaign"])


def track(db, root, plan, progress, integration):
    """Contrôler les tâches, intégrer le change donné s'il y en a un, puis écrire les tableaux."""
    sprints, specs, batches = read_schedule(plan)
    current = {sid: names for sid, names in sprints.items() if sid not in progress.delivered}
    counts = count_tasks(root, [name for names in current.values() for name in names])
    check(all(counts[name][1] == 0 for name in progress.done if name in counts),
          "Tâche rouverte dans un change intégré, révision requise")
    if integration is not None:
        accept(db, integration, assign(specs, plan["parallel"], progress), counts, progress)
    state = describe(plan, sprints, specs, progress)
    db.execute("DELETE FROM started")
    db.executemany("INSERT INTO started VALUES (?)", [(name,) for name in state["ready"]])
    write_tables(root, plan, (current, batches), state, counts)
    return state


def run(root, plan, action, integration=None, suspended=()):
    root = root.resolve()
    sprints, specs, batches = read_schedule(plan)
    mode, files = delivery_mode(plan), authorized_files(plan)
    if action == "plan":
        counts = count_tasks(root, specs)
        if plan.get("approved") is not True:
            check_size(specs, counts)
        return {"sprints": sprints, "waves": batches, "tasks_total_open": counts,
                "delivery": mode, "authorized_files": files}
    check(specs.keys() >= set(suspended), "Change suspendu inconnu")
    check((action == "accept") == (integration is not None), "Change et relecteur attendus pour accept seulement")
    if integration is not None:
        check_reviewers(integration.reviewers)
    check(plan["approved"] is True, "Plan non approuvé")
    with closing(open_journal(root, plan["campaign"])) as db, db:
        db.execute("BEGIN IMMEDIATE")
        progress = load_state(db, plan)
        suspend(db, specs, set(suspended), progress)
        if action != "deliver":
            return track(db, root, plan, progress, integration)
        deliver(db, sprints, describe(plan, sprints, specs, progress), progress)
        return describe(plan, sprints, specs, progress)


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
                         *rows, ""])
    if not target.exists() or target.read_text(encoding="utf-8") != content:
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
    parser.add_argument("target", nargs="?", help="change, pour accept")
    parser.add_argument("--suspend", action="append", default=[], metavar="CHANGE",
                        help="écarter pour de bon un change bloqué, répétable : la campagne se livre sans lui")
    parser.add_argument("--reviewer", action="append", default=[], metavar="AGENT",
                        help="agent qui a relu le change, répétable, obligatoire pour accept")
    args = parser.parse_args()
    try:
        manifest = load_manifest(Path.cwd(), args.manifest)
        given = Integration(args.target, tuple(args.reviewer)) if args.target or args.reviewer else None
        state = run(Path.cwd(), manifest, args.action, given, args.suspend)
        print(json.dumps(state, indent=2))
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        parser.error(str(exc))
