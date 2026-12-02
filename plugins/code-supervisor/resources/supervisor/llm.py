"""Couche de revue par modele : juge ce qu'une regle statique ne peut pas juger
(pertinence des noms, respect des conventions du projet, bug logique, regression).

Le depot relu est une source non fiable. Le relecteur est un `claude -p` lance d'un dossier a part : il n'en
charge ni reglages (hooks, `env`, `apiKeyHelper`, permissions), ni serveurs MCP, ni skills. Le depot lui est
seulement ouvert en lecture."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from typing import List, Optional, Tuple

from config import DEFAULTS, user_config_dir
from model import CRITICAL, LLM_NOTE_PREFIX, MAJOR, MINOR, Finding
from source import SourceFile, find_program, git_diff_text, is_inside, is_structural

# Reglages de l'utilisateur seuls, aucun serveur MCP, trois outils de lecture et rien d'autre.
REVIEWER_ISOLATION = ("--setting-sources", "user", "--strict-mcp-config", "--tools", "Read,Grep,Glob")
# `llm.model` peut venir du depot et finit sur une ligne de commande, que `cmd.exe` interprete quand `claude`
# est un script `.cmd` : seuls les caracteres d'un identifiant de modele passent.
_MODEL_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@\[\]-]*")

SYSTEM = """Tu es le superviseur de code d'une equipe. Un agent vient de modifier du code.
Tu relis SON diff, pas le reste du depot. Tu ne corriges rien : tu produis un verdict que
l'agent devra traiter.

Tu juges exactement ceci :
1. BUG introduit par le diff : erreur de logique, cas limite casse, contrat d'API rompu,
   comportement different de l'intention declaree, concurrence, nullite, ressource non liberee.
2. REGRESSION : un appelant existant, un test, un schema ou un contrat devient faux.
3. SECURITE : entree non validee, secret expose, autorisation contournee, injection.
4. CONVENTIONS du projet : ce que montrent les fichiers de conventions fournis et le code voisin
   (structure en couches, gestion d'erreur, journalisation, immuabilite, style de test).
5. NOMMAGE : un nom de methode, de classe ou de variable qui ne decrit pas ce qu'il est ou fait,
   qui ment sur son effet, ou qui est incoherent avec le vocabulaire du domaine deja employe.
6. DUPLICATION ou reinvention : le diff reecrit quelque chose qui existe deja dans le depot.
7. COMPLEXITE evitable : methode qui fait plusieurs choses, abstraction inutile, indirection gratuite.

Regles de verdict :
- Severite CRITICAL seulement si le code est faux, dangereux, ou casse l'existant. Ces points
  seront imposes a l'agent : ne mets CRITICAL que si tu es sur, preuve en main.
- MAJOR : defaut reel de qualite a corriger, sans danger immediat.
- MINOR : amelioration souhaitable.
- Pas de remarque de style que l'outillage automatique traite deja (espaces, longueur de ligne).
- Pas de remarque sur du code non touche par le diff, sauf si le diff le casse.
- Si tu ne trouves rien de solide, renvoie une liste vide. Un faux positif coute plus cher
  qu'un oubli : il envoie l'agent modifier du code correct.

Tu reponds UNIQUEMENT par un objet JSON, sans texte autour, de la forme :
{"findings":[{"severity":"CRITICAL|MAJOR|MINOR","category":"bug|securite|duplication|complexite|nommage|convention","file":"chemin/relatif","line":123,"symbol":"Classe.methode","message":"ce qui est faux, une phrase","fix":"l'action precise a faire","evidence":"la ligne ou l'extrait concerne"}],"verdict":"une phrase de synthese"}
"""

PROMPT = """## Depot relu
{root}
Les chemins de ce message sont relatifs a ce dossier. Ton dossier courant est ailleurs : donne a Read un
chemin absolu sous ce dossier et passe ce dossier en `path` a Grep et Glob. Le champ `file` de ta reponse
reste relatif a ce dossier.

## Conventions du projet
{conventions}

## Fichiers modifies
{files}

## Constats de l'analyse statique (deja detectes, ne les repete pas)
{static}

## Diff a relire
```diff
{diff}
```

Tu peux lire des fichiers du depot avec tes outils pour verifier un appelant, un test ou une
convention avant de te prononcer. Fais-le pour tout point que tu veux classer CRITICAL.
Puis reponds par le seul objet JSON demande.
"""

CAT_MAP = {
    "bug": "bug", "securite": "securite", "security": "securite",
    "duplication": "duplication", "complexite": "complexite", "complexity": "complexite",
    "nommage": "nommage", "naming": "nommage", "convention": "convention",
    "conventions": "convention",
}


def available(cfg) -> Optional[str]:
    if not cfg.llm.get("enabled", True):
        return None
    if os.environ.get("SUPERVISOR_NO_LLM"):
        return None
    return find_program(cfg.llm.get("cli") or "claude")


def skip_reason(files: List[SourceFile], cfg, event: str = "") -> str:
    """Raison de ne pas appeler le modele a cette passe, ou chaine vide. Le verdict la reprend : le rapport dit
    « analyse statique seule » au lieu de laisser croire a une relecture complete."""
    if not available(cfg):
        return ""
    if event == "SubagentStop" and not cfg.llm.get("on_subagent_stop", True):
        return "%s non demandee sur SubagentStop (llm.on_subagent_stop)" % LLM_NOTE_PREFIX
    if cfg.llm.get("code_files_only") and not any(is_structural(sf.path) for sf in files):
        return "%s non demandee : aucun fichier de code (llm.code_files_only)" % LLM_NOTE_PREFIX
    threshold = int(cfg.llm.get("min_changed_lines") or 0)
    changed = sum(len(sf.changed) or sf.nb_lines for sf in files)
    if changed < threshold:
        return "%s non demandee : %d ligne(s) modifiee(s), seuil %d (llm.min_changed_lines)" % (
            LLM_NOTE_PREFIX, changed, threshold)
    return ""


def _read_head(path: str, limit: int) -> Optional[str]:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read(limit)
    except OSError:
        return None  # fichier illisible : il est ignore, la revue continue sans lui


def _under_root_outside_git(base: str, path: str) -> bool:
    """`path` est ecrit sous `base`, et ne passe par aucun dossier `.git`."""
    try:
        parts = os.path.relpath(path, base).replace("\\", "/").lower().split("/")
    except ValueError:
        return False        # lecteur ou partage different sous Windows
    return parts[0] != ".." and ".git" not in parts


def _convention_path(root: str, name) -> Optional[str]:
    """Chemin du fichier de conventions `name`, ou None s'il est absent ou refuse.

    Le texte du chemin est controle avant tout acces au disque : un chemin reseau venu du depot ne doit pas etre
    ouvert. Les liens sont ensuite resolus. `.git` n'est jamais lu : sa configuration peut porter un jeton."""
    base = os.path.abspath(root)
    path = os.path.normpath(os.path.join(base, str(name)))
    allowed = _under_root_outside_git(base, path)
    if allowed and not os.path.isfile(path):
        return None
    if allowed and is_inside(root, path) and _under_root_outside_git(os.path.realpath(base), os.path.realpath(path)):
        return path
    sys.stderr.write("superviseur : llm.convention_files %r hors de la racine du projet ou sous .git : ignore\n" % name)
    return None


def _conventions(root: str, cfg) -> str:
    blocks = []
    for name in cfg.llm.get("convention_files", []):
        path = _convention_path(root, name)
        if path is None:
            continue
        content = _read_head(path, 6000)
        if content is None:
            continue
        blocks.append("### %s\n%s" % (name, content))
        if len(blocks) >= 3:
            break
    return "\n\n".join(blocks) if blocks else "(aucun fichier de conventions trouve : deduis les conventions du code voisin)"


def _build_prompt(root: str, files: List[SourceFile], static_findings: List[Finding], cfg) -> str:
    """Prompt de relecture, ou chaine vide s'il n'y a rien a relire."""
    budget = cfg.llm.get("max_diff_chars", 60000)
    diff = git_diff_text(root, [sf.path for sf in files], budget)
    # Un fichier neuf n'apparait pas dans `git diff` : on fournit son contenu tel quel.
    diff += _new_file_blocks(files, diff, budget - len(diff))
    if not diff.strip():
        return ""
    top = static_findings[: cfg.llm.get("max_static_findings_in_prompt", 25)]
    static_txt = "\n".join("- [%s] %s %s : %s" % (f.severity, f.rule, f.location(), f.message) for f in top) or "(aucun)"
    return PROMPT.format(
        root=os.path.abspath(root),
        conventions=_conventions(root, cfg),
        files="\n".join("- %s%s" % (sf.path, " (nouveau)" if sf.is_new else "") for sf in files),
        static=static_txt,
        diff=diff,
    )


def _model_name(cfg) -> str:
    default = DEFAULTS["llm"]["model"]
    value = str(cfg.llm.get("model") or default)
    if _MODEL_NAME.fullmatch(value):
        return value
    sys.stderr.write("superviseur : llm.model %r n'est pas un nom de modele : %s utilise\n" % (value, default))
    return default


def _reviewer_dir() -> str:
    """Dossier courant du relecteur : hors du depot relu, a l'utilisateur seul, et toujours le meme pour que
    Claude Code range les sessions de relecture ensemble."""
    directory = os.path.join(os.path.abspath(user_config_dir()), "code-supervisor", "reviewer")
    os.makedirs(directory, exist_ok=True)
    return directory


def _write_reviewer_settings(directory: str, root: str) -> str:
    """Reglages d'un appel. La racine passe par ce fichier, jamais par la ligne de commande."""
    settings = {"disableAllHooks": True, "permissions": {"additionalDirectories": [os.path.abspath(root)]}}
    handle, path = tempfile.mkstemp(prefix="settings-", suffix=".json", dir=directory)
    with os.fdopen(handle, "w", encoding="utf-8") as fh:
        json.dump(settings, fh)
    return path


def _remove_reviewer_settings(path: str) -> None:
    try:
        os.remove(path)
    except OSError as err:
        sys.stderr.write("superviseur : %s non supprime (%s)\n" % (path, err))


def _call_reviewer(exe: str, prompt: str, root: str, cfg, timeout) -> subprocess.CompletedProcess:
    directory = _reviewer_dir()
    settings = _write_reviewer_settings(directory, root)
    # Le prompt systeme, sur plusieurs lignes, vient en dernier : un lanceur `.cmd` coupe la ligne de commande
    # au premier saut de ligne, ce qui ne doit emporter aucune option d'isolation.
    cmd = [
        exe, "-p", *REVIEWER_ISOLATION,
        "--settings", settings,
        "--model", _model_name(cfg),
        "--permission-mode", "dontAsk",
        "--output-format", "json",
        "--append-system-prompt", SYSTEM,
    ]
    env = dict(os.environ)
    env.pop("CLAUDE_PROJECT_DIR", None)
    env.pop("CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD", None)     # le CLAUDE.md du depot ouvert reste non charge
    env["CLAUDE_CODE_DISABLE_HOOKS"] = "1"       # le relecteur ne doit pas redeclencher le hook
    env["SUPERVISOR_ACTIVE"] = "1"
    try:
        # Le prompt passe par l'entree standard : en argument, un diff de quelques dizaines de milliers
        # de caracteres depasse la limite de ligne de commande de Windows (WinError 206).
        return subprocess.run(cmd, input=prompt.encode("utf-8"), cwd=directory,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              timeout=timeout, env=env)
    finally:
        _remove_reviewer_settings(settings)


def _run_reviewer(exe: str, prompt: str, root: str, cfg) -> Tuple[Optional[str], str]:
    """(sortie du relecteur, message d'erreur) : l'un des deux est vide."""
    timeout = cfg.llm.get("timeout_seconds", 180)
    try:
        proc = _call_reviewer(exe, prompt, root, cfg, timeout)
    except subprocess.TimeoutExpired:
        # Le message de l'exception recopie la ligne de commande, prompt systeme compris : il ne dirait rien.
        return None, "%s indisponible (delai de %s s depasse)" % (LLM_NOTE_PREFIX, timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, "%s indisponible (%s)" % (LLM_NOTE_PREFIX, exc)
    output = proc.stdout.decode("utf-8", "replace")
    if not output.strip():
        detail = proc.stderr.decode("utf-8", "replace").strip()[:200] or "aucune sortie"
        return None, "%s en echec (code %d : %s)" % (LLM_NOTE_PREFIX, proc.returncode, detail)
    return output, ""


def _relative_to_root(root: str, path: str) -> str:
    """Chemin d'un constat relatif a la racine : le relecteur, lance ailleurs, peut le donner absolu."""
    if os.path.isabs(path) and is_inside(root, path):
        path = os.path.relpath(os.path.realpath(path), os.path.realpath(root))
    return path.replace("\\", "/")


def _to_finding(item: dict, default_path: str, root: str) -> Finding:
    severity = str(item.get("severity", MAJOR)).upper()
    if severity not in (CRITICAL, MAJOR, MINOR):
        severity = MAJOR
    category = CAT_MAP.get(str(item.get("category", "")).lower(), "convention")
    path = str(item.get("file") or default_path)
    return Finding(
        rule="LLM.%s" % category.upper(), category=category, severity=severity,
        message=str(item.get("message", "")).strip()[:500],
        fix=str(item.get("fix", "")).strip()[:800],
        file=_relative_to_root(root, path),
        line=_as_int(item.get("line")),
        symbol=(str(item.get("symbol")) if item.get("symbol") else None),
        evidence=str(item.get("evidence", ""))[:300],
        source="llm",
    )


def review(root: str, files: List[SourceFile], static_findings: List[Finding], cfg) -> Tuple[List[Finding], str]:
    exe = available(cfg)
    if not exe or not files:
        return [], ""
    prompt = _build_prompt(root, files, static_findings, cfg)
    if not prompt:
        return [], ""
    output, error = _run_reviewer(exe, prompt, root, cfg)
    if output is None:
        return [], error
    failure = _envelope_error(output)
    if failure:
        return [], "%s indisponible (%s)" % (LLM_NOTE_PREFIX, failure)
    payload = _extract_result(output)
    if payload is None:
        return [], "%s sans resultat exploitable" % LLM_NOTE_PREFIX
    findings = [_to_finding(item, files[0].path, root) for item in payload.get("findings", [])[:30]]
    return findings, str(payload.get("verdict", ""))[:400]


def _new_file_blocks(files: List[SourceFile], diff: str, budget: int) -> str:
    if budget <= 0:
        return ""
    blocks = []
    for sf in files:
        if ("b/" + sf.path) in diff:
            continue
        head = "\n".join("+" + l for l in sf.lines[:400])
        block = "\n--- /dev/null\n+++ b/%s\n@@ fichier entier @@\n%s\n" % (sf.path, head)
        if len(block) > budget:
            break
        blocks.append(block)
        budget -= len(block)
    return "".join(blocks)


def _as_int(value) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return 0


def _load_json(text: str):
    try:
        return json.loads(text)
    except (ValueError, RecursionError):
        return None  # pas du JSON (texte libre autour de la reponse) : l'appelant cherche plus loin


def _envelope_error(raw: str):
    """Message du CLI quand il repond `is_error` : session expiree, quota, modele refuse..."""
    envelope = _load_json(raw.strip())
    if isinstance(envelope, dict) and envelope.get("is_error"):
        return str(envelope.get("result") or envelope.get("subtype") or "erreur sans detail")[:200]
    return None


def _extract_result(raw: str):
    """La sortie de `claude -p --output-format json` enveloppe la reponse dans .result."""
    text = raw.strip()
    if not text:
        return None
    envelope = _load_json(text)
    if isinstance(envelope, dict):
        if "findings" in envelope:
            return envelope
        inner = envelope.get("result") or envelope.get("content") or ""
        if isinstance(inner, list):
            inner = " ".join(str(x.get("text", "")) if isinstance(x, dict) else str(x) for x in inner)
        text = str(inner)
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if m:
        text = m.group(1)
    else:
        start = text.find("{")
        end = text.rfind("}")
        if start == -1 or end <= start:
            return None
        text = text[start:end + 1]
    parsed = _load_json(text)
    return parsed if isinstance(parsed, dict) else None
