"""Lecture du code source : langages, nettoyage, extraction des fonctions, diff git.

Appels a git : `run_git` lance `git` avec une liste d'arguments, sans shell, et chaque appelant place
les chemins apres `--` : un nom de fichier du depot supervise ne peut ni ajouter une commande ni etre
pris pour une option. Le constat « commande construite a partir de valeurs dynamiques » du superviseur
sur `run_git` est un faux positif.

La configuration git d'un depot peut designer des programmes a lancer. `run_git` coupe ceux qu'une option
de ligne de commande sait couper ; les filtres `clean` n'en ont pas, d'ou la regle de `runner.project_root` :
seul le depot du projet est lu."""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from js_calls import is_call_without_body

C_FAMILY = {
    ".java": "java", ".kt": "kotlin", ".kts": "kotlin", ".scala": "scala",
    ".js": "js", ".jsx": "js", ".mjs": "js", ".cjs": "js",
    ".ts": "ts", ".tsx": "ts",
    ".cs": "csharp", ".go": "go", ".rs": "rust", ".swift": "swift",
    ".c": "c", ".h": "c", ".cc": "cpp", ".cpp": "cpp", ".hpp": "cpp", ".hh": "cpp",
    ".php": "php", ".groovy": "groovy", ".dart": "dart",
}
INDENT_FAMILY = {".py": "python", ".pyi": "python"}
OTHER_CODE = {
    ".sql": "sql", ".sh": "shell", ".bash": "shell", ".ps1": "powershell",
    ".rb": "ruby", ".yml": "yaml", ".yaml": "yaml", ".xml": "xml",
    ".json": "json", ".tf": "terraform", ".gradle": "groovy",
}

ALL_LANGS = {}
ALL_LANGS.update(C_FAMILY)
ALL_LANGS.update(INDENT_FAMILY)
ALL_LANGS.update(OTHER_CODE)

# Fichiers dont la structure est analysee (fonctions, complexite, duplication).
STRUCTURAL = set(C_FAMILY) | set(INDENT_FAMILY)

TEST_HINTS = (
    "/test/", "/tests/", "\\test\\", "\\tests\\", "/src/test/", "/it/",
    "__tests__", "/spec/", "/testfixtures/", "/fixtures/",
)
TEST_NAME_HINTS = ("test", "spec", "_test", "test_", "it")


def lang_of(path: str) -> Optional[str]:
    return ALL_LANGS.get(os.path.splitext(path)[1].lower())


def is_structural(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in STRUCTURAL


def is_c_family(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in C_FAMILY


def is_python(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in INDENT_FAMILY


def is_test_file(path: str) -> bool:
    p = path.replace("\\", "/").lower()
    if any(h in p for h in (h.replace("\\", "/") for h in TEST_HINTS)):
        return True
    base = os.path.basename(p)
    stem = os.path.splitext(base)[0]
    return stem.startswith("test") or stem.endswith(("test", "tests", "spec", "_spec", "it"))


@dataclass
class SourceFile:
    path: str                       # relatif au depot, separateurs /
    abspath: str
    lang: str
    text: str
    lines: List[str] = field(default_factory=list)      # lignes brutes
    clean_lines: List[str] = field(default_factory=list)  # commentaires et litteraux neutralises
    changed: Set[int] = field(default_factory=set)      # lignes modifiees (1-indexe), vide = tout le fichier
    is_new: bool = False
    is_test: bool = False

    @property
    def nb_lines(self) -> int:
        return len(self.lines)

    def is_changed(self, line: int, slack: int = 2) -> bool:
        if not self.changed:
            return True
        for d in range(-slack, slack + 1):
            if (line + d) in self.changed:
                return True
        return False

    def range_changed(self, start: int, end: int) -> bool:
        if not self.changed:
            return True
        return any(start <= l <= end for l in self.changed)

    def snippet(self, line: int, width: int = 160) -> str:
        if 1 <= line <= len(self.lines):
            return self.lines[line - 1].strip()[:width]
        return ""


# JavaScript et TypeScript : un litteral `'...'` ou `"..."` se ferme sur sa ligne, le `;` est facultatif.
_JAVASCRIPT_LANGS = {"js", "ts"}
# Sauf la valeur d'un attribut JSX (` nom="`), qui peut courir sur plusieurs lignes, sans echappement.
_JSX_EXTENSIONS = {".js", ".jsx", ".tsx"}
_ATTRIBUTE_OPENING = re.compile(r"(?:^|\s)[A-Za-z_][\w:-]*=$")
_ATTRIBUTE_LOOKBEHIND = 80
_AFTER_ATTRIBUTE = ("", " ", "\t", "\r", "\n", "/", ">")


def _closes_jsx_attribute(text: str, start: int) -> bool:
    """Le guillemet text[start] ouvre une valeur d'attribut qu'un guillemet d'une ligne suivante ferme."""
    if not _ATTRIBUTE_OPENING.search(text[max(0, start - _ATTRIBUTE_LOOKBEHIND):start]):
        return False
    end = text.find(text[start], start + 1)      # lineaire : aucun guillemet de meme espece entre les deux
    return end != -1 and text[end + 1:end + 2] in _AFTER_ATTRIBUTE


def _quote_search(text: str, start: int) -> Tuple[int, bool]:
    """Cherche la fermante du guillemet text[start] sur sa ligne, continuations comprises :
    (position atteinte, True si c'est la fermante)."""
    quote, i = text[start], start + 1
    while i < len(text):
        c = text[i]
        if c == "\\":
            i += 3 if text[i + 1:i + 3] == "\r\n" else 2
            continue
        if c == quote or c == "\n":
            return i, c == quote
        i += 1
    return i, False


# Un pas de nettoyage : (texte emis, caracteres consommes, etat suivant, delimiteur du litteral ouvert).
# Etats : None (code), "line", "block", "str", "char", "tpl", "attribute".
_Step = Tuple[str, int, Optional[str], str]


def _comment_opening(text: str, i: int) -> Optional[_Step]:
    state = {"//": "line", "/*": "block"}.get(text[i:i + 2])
    return ("  ", 2, state, "") if state else None


def _js_quote(text: str, i: int, jsx: bool, unclosed_until: Dict[str, int]) -> _Step:
    """Un guillemet JavaScript n'ouvre une chaine que s'il se ferme sur sa ligne, ou en attribut JSX :
    sinon (expression reguliere, apostrophe d'un texte JSX) le code qui suit reste lu."""
    quote = text[i]
    if jsx and _closes_jsx_attribute(text, i) and not _quote_search(text, i)[1]:
        return quote, 1, "attribute", quote
    if i >= unclosed_until.get(quote, 0):
        end, closed = _quote_search(text, i)
        if closed:
            return quote, 1, "str", quote
        unclosed_until[quote] = end     # la recherche ne se refait pas sur cette ligne
    return quote, 1, None, ""


def _js_step(text: str, i: int, jsx: bool, unclosed_until: Dict[str, int]) -> Optional[_Step]:
    """Ce que JavaScript et TypeScript lisent autrement que les autres langages a accolades, ou None."""
    c, nxt = text[i], text[i + 1:i + 2]
    if c == "\\" and nxt and nxt in "/\\\"'`":
        # Hors chaine, `\` n'echappe que dans une expression reguliere : `\/` n'ouvre pas de commentaire,
        # `\"` pas de chaine. Les accolades restent : leur paire peut etre nue.
        return "__", 2, None, ""
    if c in "\"'":
        return _js_quote(text, i, jsx, unclosed_until)
    if c == "`" and nxt == "]" and i and text[i - 1] in "\"'":
        return c, 1, None, ""           # ``'`]`` : fin de classe d'une expression reguliere
    return None


def _literal_opening(text: str, i: int) -> _Step:
    """Ouverture d'un litteral, ou caractere de code ordinaire."""
    if text[i:i + 3] == '"""':
        return '"""', 3, "str", '"""'
    c = text[i]
    state = {'"': "str", "'": "char", "`": "tpl"}.get(c)
    return (c, 1, state, c) if state else (c, 1, None, "")


def _code_step(text: str, i: int, javascript: bool, jsx: bool, unclosed_until: Dict[str, int]) -> _Step:
    if text[i] == "#" and (i == 0 or text[i - 1] == "\n"):
        return "#", 1, None, ""         # directive preprocesseur ou shebang : garde la ligne
    step = _comment_opening(text, i)
    if step is None and javascript:
        step = _js_step(text, i, jsx, unclosed_until)
    return step or _literal_opening(text, i)


def _comment_step(text: str, i: int, state: str) -> _Step:
    c = text[i]
    if state == "line":
        return ("\n", 1, None, "") if c == "\n" else (" ", 1, "line", "")
    if text[i:i + 2] == "*/":
        return "  ", 2, None, ""
    return "\n" if c == "\n" else " ", 1, "block", ""


def _literal_step(text: str, i: int, state: str, quote: str) -> _Step:
    c = text[i]
    if c == "\\" and state != "attribute":
        return " \n" if text[i + 1:i + 2] == "\n" else "  ", 2, state, quote     # une continuation garde sa ligne
    if text[i:i + len(quote)] == quote:
        return quote, len(quote), None, ""
    return "\n" if c == "\n" else "_", 1, state, quote


def _scrub_c_like(text: str, single_line_quotes: bool = False, jsx: bool = False) -> str:
    """Remplace commentaires et litteraux par des blancs / placeholders, en gardant
    la geometrie du fichier (meme nombre de lignes, meme longueur de ligne)."""
    out: List[str] = []
    i, state, quote = 0, None, ""
    # Par guillemet, fin de la ligne ou la recherche d'une fermante a echoue.
    unclosed_until: Dict[str, int] = {}
    while i < len(text):
        if state is None:
            step = _code_step(text, i, single_line_quotes, jsx, unclosed_until)
        elif state in ("line", "block"):
            step = _comment_step(text, i, state)
        else:
            step = _literal_step(text, i, state, quote)
        emitted, consumed, state, quote = step
        out.append(emitted)
        i += consumed
    return "".join(out)


def _scrub_python(text: str) -> str:
    out = []
    i, n = 0, len(text)
    state = None
    quote = ""
    while i < n:
        c = text[i]
        if state is None:
            if c == "#":
                state = "line"; out.append(" "); i += 1; continue
            if c in "\"'":
                tri = text[i:i + 3]
                if tri in ('"""', "'''"):
                    state = "str"; quote = tri; out.append(tri); i += 3; continue
                state = "str"; quote = c; out.append(c); i += 1; continue
            out.append(c); i += 1; continue
        if state == "line":
            if c == "\n":
                state = None; out.append("\n")
            else:
                out.append(" ")
            i += 1; continue
        if c == "\\":
            out.append("  "); i += 2; continue
        if len(quote) == 3 and text[i:i + 3] == quote:
            state = None; out.append(quote); i += 3; continue
        if len(quote) == 1 and c == quote:
            state = None; out.append(c); i += 1; continue
        out.append("\n" if c == "\n" else "_"); i += 1; continue
    return "".join(out)


def scrub(text: str, path: str) -> str:
    if is_python(path):
        return _scrub_python(text)
    return _scrub_c_like(text, single_line_quotes=lang_of(path) in _JAVASCRIPT_LANGS,
                         jsx=os.path.splitext(path)[1].lower() in _JSX_EXTENSIONS)


# --------------------------------------------------------------------------- git

def _program_suffixes(name: str) -> List[str]:
    """Suffixes a essayer pour trouver `name` : ceux de PATHEXT sous Windows quand il n'a pas d'extension."""
    if os.name != "nt":
        return [""]
    extensions = os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(os.pathsep)
    has_extension = os.path.splitext(name)[1].upper() in [extension.upper() for extension in extensions]
    return [""] if has_extension else extensions


def find_program(name: str) -> Optional[str]:
    """Chemin absolu du programme `name`, cherche dans les seules entrees absolues du PATH, ou None.

    Le dossier courant n'est jamais consulte, ni une entree relative : il peut etre un depot tiers, et
    Windows comme `shutil.which` y prendraient un `git.exe` ou un `claude.cmd` avant ceux du PATH. Un chemin
    absolu sans extension designe, sous Windows, le programme que PATHEXT permet de trouver."""
    if os.path.isabs(name):
        return next((name + suffix for suffix in _program_suffixes(name) if os.path.isfile(name + suffix)), None)
    if os.path.dirname(name):
        return None
    suffixes = _program_suffixes(name)
    for entry in os.environ.get("PATH", "").split(os.pathsep):
        directory = entry.strip('"')
        if not os.path.isabs(directory):
            continue
        for suffix in suffixes:
            candidate = os.path.join(directory, name + suffix)
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
    return None


# Sous Windows, seul l'executable : un `git.cmd` ferait interpreter les noms de fichiers du depot par cmd.exe.
_GIT_PROGRAM = "git.exe" if os.name == "nt" else "git"
# Aucun programme `core.fsmonitor`, aucun hook (`core.hooksPath` peut designer un dossier du contenu relu, et
# git rafraichit l'index meme pour lire), pas d'ecriture opportuniste de l'index.
_GIT_OPTIONS = ["--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=" + os.devnull]
# Un depot imbrique n'est pas ouvert : sa propre configuration designerait des programmes.
_NO_SUBMODULE = "--ignore-submodules=all"
# Pour `diff`, ni `diff.external`, ni pilote `diff.<nom>.command` ou `textconv`.
_COMMAND_OPTIONS = {"status": [_NO_SUBMODULE], "diff": [_NO_SUBMODULE, "--no-ext-diff", "--no-textconv"]}


def run_git(args: List[str], cwd: str, timeout: int = 20) -> Tuple[int, str]:
    git = find_program(_GIT_PROGRAM)
    if not git:
        return 1, ""
    args = args[:1] + _COMMAND_OPTIONS.get(args[0], []) + args[1:]
    try:
        process = subprocess.run([git] + _GIT_OPTIONS + args, cwd=cwd, stdout=subprocess.PIPE,
                                 stderr=subprocess.DEVNULL, timeout=timeout)
        return process.returncode, process.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError, ValueError):   # git absent, dossier inexistant, delai depasse
        return 1, ""


def git_root(cwd: str) -> Optional[str]:
    rc, out = run_git(["rev-parse", "--show-toplevel"], cwd)
    if rc == 0 and out.strip():
        return out.strip()
    return None


def canonical_path(path: str) -> str:
    """Forme comparable d'un chemin : liens resolus, casse du systeme de fichiers."""
    return os.path.normcase(os.path.realpath(path))


def is_inside(root: str, path: str) -> bool:
    """`path` designe, liens symboliques resolus, un fichier ou un dossier strictement sous `root`."""
    real_root, real_path = canonical_path(root), canonical_path(path)
    try:
        return real_path != real_root and os.path.commonpath([real_root, real_path]) == real_root
    except ValueError:
        return False        # lecteurs differents sous Windows : hors de la racine


def leaves_root_through_link(root: str, rel_path: str) -> bool:
    """`rel_path`, ecrit sous la racine, designe par un lien un fichier qui n'y est pas. Un chemin ecrit hors
    de la racine (`../`, donne a `--check`) est un choix de la personne et n'est pas concerne."""
    written = os.path.normpath(rel_path).replace("\\", "/")
    if os.path.isabs(written) or written == ".." or written.startswith("../"):
        return False
    return not is_inside(root, os.path.join(root, written))


def git_common_dir(root: str) -> Optional[str]:
    """Dossier git partage par un depot et ses worktrees, en forme comparable, ou None."""
    rc, out = run_git(["rev-parse", "--git-common-dir"], root)
    return canonical_path(os.path.join(root, out.strip())) if rc == 0 and out.strip() else None


def git_worktrees(root: str) -> List[str]:
    """Dossiers de travail que le depot de `root` declare."""
    rc, out = run_git(["worktree", "list", "--porcelain"], root)
    prefix = "worktree "
    return [line[len(prefix):] for line in out.splitlines() if line.startswith(prefix)] if rc == 0 else []


def git_changed_files(root: str) -> Tuple[Set[str], Set[str]]:
    """Retourne (fichiers modifies, fichiers nouveaux) relatifs a la racine."""
    changed, new = set(), set()
    rc, out = run_git(["status", "--porcelain", "-z", "--untracked-files=all"], root)
    if rc != 0:
        return changed, new
    for entry in out.split("\0"):
        if len(entry) < 4:
            continue
        code, path = entry[:2], entry[3:]
        if " -> " in path:          # renomme
            path = path.split(" -> ")[-1]
        path = path.strip().strip('"')
        if not path:
            continue
        if code.strip() in ("??", "A", "AM", "A "):
            new.add(path)
        changed.add(path)
    return changed, new


# Arbre vide de git : base d'un depot dont tous les commits datent de la session.
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"


def content_fingerprint(root: str, rel_path: str) -> Optional[str]:
    """Empreinte du contenu d'un fichier, ou None s'il est illisible : ce qui a deja ete relu ne l'est pas deux fois."""
    if leaves_root_through_link(root, rel_path):
        return None
    try:
        with open(os.path.join(root, rel_path), "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def git_head(root: str) -> Optional[str]:
    rc, out = run_git(["rev-parse", "--verify", "-q", "HEAD"], root)
    return out.strip() if rc == 0 and out.strip() else None


def git_commit_in_history(root: str, commit_id) -> Optional[str]:
    """Le commit `commit_id`, tel que git l'ecrit, s'il appartient a l'historique de HEAD (pas de reecriture
    entre-temps), sinon None.

    `commit_id` vient d'un fichier d'etat que le depot peut fournir : il est compare, jamais passe a git."""
    rc, out = run_git(["rev-list", "HEAD"], root)
    return next((line for line in out.split() if line == commit_id), None) if rc == 0 else None


def git_files_since(root: str, base: str) -> Set[str]:
    """Fichiers modifies par les commits faits depuis `base`."""
    rc, out = run_git(["diff", "--name-only", "-z", "--diff-filter=ACMR", base, "HEAD"], root)
    return {p for p in out.split("\0") if p} if rc == 0 else set()


def git_commit_before(root: str, timestamp: str) -> Optional[str]:
    """Dernier commit anterieur a `timestamp` (ISO 8601), ou None."""
    rc, out = run_git(["rev-list", "-1", "--before=%s" % timestamp, "HEAD"], root)
    return out.strip() if rc == 0 and out.strip() else None


_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


def git_changed_lines(root: str, paths: List[str], base: Optional[str] = None) -> Dict[str, Set[int]]:
    """Lignes ajoutees/modifiees par fichier, via git diff -U0 (index + worktree), ou depuis `base`."""
    result: Dict[str, Set[int]] = {}
    if not paths:
        return result
    commands = ([["diff", "-U0", "--no-color", base, "--"]] if base else
                [["diff", "-U0", "--no-color", "--"], ["diff", "-U0", "--no-color", "--cached", "--"]])
    for extra in commands:
        rc, out = run_git(extra + paths, root, timeout=30)
        if rc != 0:
            continue
        current = None
        for line in out.splitlines():
            if line.startswith("+++ b/"):
                current = line[6:].strip()
                result.setdefault(current, set())
                continue
            m = _HUNK.match(line)
            if m and current:
                start = int(m.group(1))
                count = int(m.group(2) or 1)
                for i in range(start, start + max(count, 1)):
                    result[current].add(i)
    return result


def git_diff_text(root: str, paths: List[str], max_chars: int) -> str:
    """Diff unifie compact, tronque, pour le brief envoye au LLM."""
    chunks = []
    total = 0
    rc, out = run_git(["diff", "-U3", "--no-color", "--"] + paths, root, timeout=30)
    if out:
        chunks.append(out)
        total += len(out)
    rc, out = run_git(["diff", "-U3", "--no-color", "--cached", "--"] + paths, root, timeout=30)
    if out:
        chunks.append(out)
        total += len(out)
    text = "\n".join(chunks)
    if len(text) > max_chars:
        text = text[:max_chars] + "\n[... diff tronque ...]\n"
    return text


# --------------------------------------------------------------------------- chargement

def _read_text(abspath: str, max_bytes: int):
    """Contenu texte d'un fichier, ou None s'il est trop gros, binaire ou illisible."""
    try:
        if os.path.getsize(abspath) > max_bytes:
            return None
        with open(abspath, "rb") as fh:
            raw = fh.read()
    except OSError as err:
        # Fichier supprime entre-temps ou inaccessible : il n'est pas relu, mais on le dit.
        sys.stderr.write("superviseur : %s illisible, ignore (%s)\n" % (abspath, err))
        return None
    if b"\0" in raw[:4096]:
        return None
    return raw.decode("utf-8", "replace")


def load(root: str, rel_paths, changed_lines=None, new_files=None, max_bytes=600000) -> List[SourceFile]:
    changed_lines = changed_lines or {}
    new_files = new_files or set()
    files = []
    for rel in rel_paths:
        rel_norm = rel.replace("\\", "/")
        abspath = os.path.join(root, rel_norm)
        if not os.path.isfile(abspath):
            continue
        if leaves_root_through_link(root, rel_norm):
            sys.stderr.write("superviseur : %s est un lien qui sort de la racine : non relu\n" % rel_norm)
            continue
        text = _read_text(abspath, max_bytes)
        if text is None:
            continue
        lang = lang_of(rel_norm)
        if not lang:
            continue
        sf = SourceFile(
            path=rel_norm, abspath=abspath, lang=lang, text=text,
            lines=text.splitlines(),
            clean_lines=scrub(text, rel_norm).splitlines(),
            changed=set(changed_lines.get(rel_norm, set())),
            is_new=rel_norm in new_files,
            is_test=is_test_file(rel_norm),
        )
        if sf.is_new:
            sf.changed = set()      # tout le fichier est neuf
        files.append(sf)
    return files


# --------------------------------------------------------------------------- fonctions

@dataclass
class Function:
    name: str
    start: int          # ligne de la signature, 1-indexe
    end: int            # derniere ligne du corps
    params: List[str]
    body: List[str]     # lignes nettoyees du corps
    owner: str = ""     # classe englobante si connue
    returns: str = ""   # type de retour declare, best effort
    modifiers: str = ""

    @property
    def length(self) -> int:
        return max(0, self.end - self.start)

    @property
    def qualified(self) -> str:
        return ("%s.%s" % (self.owner, self.name)) if self.owner else self.name


_C_SIG = re.compile(
    r"""^[ \t]*
    (?P<mods>(?:(?:public|private|protected|internal|static|final|abstract|synchronized|native|
      default|override|open|suspend|async|export|fun|func|def|sealed|inline|operator|virtual|
      unsafe|extern|const|readonly)\s+)*)
    (?P<ret>[A-Za-z_$][\w$<>\[\],.\s?*&:]*?\s+)?
    (?P<name>[A-Za-z_$][\w$]*)
    \s*\(
    """,
    re.VERBOSE,
)
_C_KEYWORDS_NOT_FUNC = {
    "if", "for", "while", "switch", "catch", "return", "new", "else", "do", "try",
    "synchronized", "case", "throw", "super", "this", "assert", "import", "package",
    "yield", "await", "typeof", "instanceof", "in", "of", "and", "or", "not", "with",
    "elif", "except", "finally", "lambda", "match", "when", "require", "println",
}
# Methode Go : `func (s *Server) Name(` : le receveur precede le nom, et son type tient lieu de classe englobante.
_GO_METHOD = re.compile(
    r"^[ \t]*(?P<mods>func)\s*\((?P<receiver>[^)]*)\)\s*(?P<ret>)(?P<name>[A-Za-z_]\w*)\s*\("
)
# Corps-expression (Kotlin, Scala) : `= valeur` juste apres les parametres, avec un type de retour eventuel.
# `= {` ouvre un corps a bloc (Scala) ; `=>` est traite a part.
_EXPRESSION_BODY = re.compile(r"^\s*(?::[^={;]*)?=(?![=>])\s*(?=[^\s{])")
_CLASS_DECL = re.compile(
    r"^[ \t]*(?:[\w@\[\]()., ]*\s)?(?:class|interface|enum|record|struct|trait|object)\s+([A-Za-z_$][\w$]*)"
)


def _match_params(sig_text: str) -> Optional[Tuple[List[str], int]]:
    """A partir d'un texte commencant juste apres '(' : retourne (params, index apres ')')."""
    depth = 1
    buf = []
    i = 0
    while i < len(sig_text):
        c = sig_text[i]
        if c in "(<[":
            depth += 1
        elif c in ")>]":
            depth -= 1
            if depth == 0:
                raw = "".join(buf)
                params = [p.strip() for p in _split_top(raw) if p.strip()]
                return params, i + 1
        buf.append(c)
        i += 1
    return None


def _split_top(raw: str) -> List[str]:
    parts, depth, cur = [], 0, []
    for c in raw:
        if c in "(<[{":
            depth += 1
        elif c in ")>]}":
            depth -= 1
        if c == "," and depth == 0:
            parts.append("".join(cur)); cur = []
            continue
        cur.append(c)
    parts.append("".join(cur))
    return parts


def extract_functions(sf: SourceFile) -> List[Function]:
    if is_python(sf.path):
        return _extract_python(sf)
    if is_c_family(sf.path):
        return _extract_c(sf)
    return []


_BODY_SEARCH_WINDOW = 400   # caracteres examines apres la liste de parametres pour trouver `{`, `;` ou `=>`


def _line_offsets(lines: List[str]) -> List[int]:
    """Position, dans le texte joint par des sauts de ligne, du premier caractere de chaque ligne."""
    offsets, pos = [], 0
    for line in lines:
        offsets.append(pos)
        pos += len(line) + 1
    return offsets


def _body_marks(tail: str) -> Tuple[Optional[int], Optional[int]]:
    """Positions, dans `tail`, de la `{` et de la `=>` qui precedent tout `;`, ou None."""
    semi = tail.find(";")
    brace, arrow = (mark if mark != -1 and (semi == -1 or mark < semi) else None
                    for mark in (tail.find("{"), tail.find("=>")))
    return brace, arrow


def _function_from_signature(sf: SourceFile, text: str, offsets: List[int], i: int, match, owner: str) -> Optional[Function]:
    """Fonction dont la signature (reconnue par `match`) commence a la ligne i, ou None : declaration sans corps,
    ou appel."""
    clean = sf.clean_lines
    after = text[offsets[i] + match.end():]
    parsed = _match_params(after)
    if parsed is None:
        return None
    params, consumed = parsed
    tail = after[consumed:consumed + _BODY_SEARCH_WINDOW]
    brace, arrow = _body_marks(tail)
    mark = arrow if brace is None else brace
    if mark is not None and sf.lang in _JAVASCRIPT_LANGS and is_call_without_body(after, consumed + mark):
        return None
    semi = tail.find(";")
    returns = (match.group("ret") or "").strip()
    modifiers = (match.group("mods") or "").strip()
    # Corps-expression : il n'a pas d'accolade a lui, celle qui suit est a une autre fonction. Un `;` sur la
    # meme ligne dit autre chose (`= default;`, `= delete;`, `= 0;` en C++) : pas de corps.
    ends_on_line = semi != -1 and "\n" not in tail[:semi]
    if _EXPRESSION_BODY.match(tail) and not ends_on_line:
        return Function(
            name=match.group("name"), start=i + 1, end=i + 1, params=params,
            body=[clean[i]], owner=owner, returns=returns, modifiers=modifiers,
        )
    if brace is not None:
        end_abs = _match_brace(text, offsets[i] + match.end() + consumed + brace)
        start_line = i + 1
        end_line = _line_of(offsets, end_abs) if end_abs else min(len(clean), i + 1)
        return Function(
            name=match.group("name"), start=start_line, end=end_line, params=params,
            body=clean[start_line:end_line], owner=owner, returns=returns, modifiers=modifiers,
        )
    if arrow is not None:
        return Function(
            name=match.group("name"), start=i + 1, end=i + 1, params=params,
            body=[clean[i]], owner=owner, returns=returns, modifiers=modifiers,
        )
    return None


def _go_receiver_type(receiver: str) -> str:
    """Type du receveur d'une methode Go (`s *Stack[T]` -> `Stack`), ou "" s'il n'y en a pas."""
    names = re.findall(r"[A-Za-z_]\w*", re.sub(r"\[.*?\]", "", receiver))
    return names[-1] if names else ""


def _function_on_line(sf: SourceFile, text: str, offsets: List[int], i: int, owner: str) -> Optional[Function]:
    line = sf.clean_lines[i]
    go_method = _GO_METHOD.match(line)
    if go_method:
        return _function_from_signature(sf, text, offsets, i, go_method, _go_receiver_type(go_method.group("receiver")) or owner)
    match = _C_SIG.match(line)
    if not match or match.group("name") in _C_KEYWORDS_NOT_FUNC:
        return None
    return _function_from_signature(sf, text, offsets, i, match, owner)


def _extract_c(sf: SourceFile) -> List[Function]:
    clean = sf.clean_lines
    text = "\n".join(clean)
    offsets = _line_offsets(clean)
    functions: List[Function] = []
    classes: List[Tuple[str, int]] = []   # (nom, profondeur d'accolade)
    depth = 0
    for i, line in enumerate(clean):
        class_match = _CLASS_DECL.match(line)
        if class_match:
            classes.append((class_match.group(1), depth))
        else:
            function = _function_on_line(sf, text, offsets, i, classes[-1][0] if classes else "")
            if function:
                functions.append(function)   # on ne saute pas : les fonctions imbriquees restent detectables
        depth += line.count("{") - line.count("}")
        while classes and depth <= classes[-1][1]:
            classes.pop()
    return functions


def _match_brace(text: str, open_idx: int) -> Optional[int]:
    depth = 0
    for i in range(open_idx, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
    return None


def _line_of(offsets: List[int], abs_idx: int) -> int:
    lo, hi = 0, len(offsets) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if offsets[mid] <= abs_idx:
            lo = mid
        else:
            hi = mid - 1
    return lo + 1


_PY_DEF = re.compile(r"^(?P<indent>[ \t]*)(?:async\s+)?def\s+(?P<name>[A-Za-z_]\w*)\s*\(")
_PY_CLASS = re.compile(r"^(?P<indent>[ \t]*)class\s+(?P<name>[A-Za-z_]\w*)")


def _extract_python(sf: SourceFile) -> List[Function]:
    clean = sf.clean_lines
    functions: List[Function] = []
    classes: List[Tuple[int, str]] = []
    for i, line in enumerate(clean):
        cm = _PY_CLASS.match(line)
        if cm:
            indent = len(cm.group("indent").expandtabs(4))
            classes = [c for c in classes if c[0] < indent]
            classes.append((indent, cm.group("name")))
        m = _PY_DEF.match(line)
        if not m:
            continue
        indent = len(m.group("indent").expandtabs(4))
        rest = "\n".join(clean[i:])
        parsed = _match_params(rest[rest.find("(") + 1:])
        params = parsed[0] if parsed else []
        params = [p for p in params if p.split(":")[0].strip() not in ("self", "cls")]
        end = i + 1
        for j in range(i + 1, len(clean)):
            stripped = clean[j].strip()
            if not stripped:
                continue
            j_indent = len(clean[j]) - len(clean[j].lstrip())
            j_indent = len(clean[j][:j_indent].expandtabs(4))
            if j_indent <= indent:
                break
            end = j + 1
        owner = ""
        for ci, cname in classes:
            if ci < indent:
                owner = cname
        return_type = ""
        sig_line = line
        if "->" in sig_line:
            return_type = sig_line.split("->")[-1].split(":")[0].strip()
        functions.append(Function(
            name=m.group("name"), start=i + 1, end=end, params=params,
            body=clean[i + 1:end], owner=owner, returns=return_type, modifiers="",
        ))
    return functions
