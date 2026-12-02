"""Configuration du superviseur : valeurs par defaut, puis surcharge utilisateur et projet."""
from __future__ import annotations

import fnmatch
import json
import os
import sys

import acceptance

# Cles de premier niveau qu'une configuration de projet ne peut pas fixer (voir _drop_untrusted_keys).
PROJECT_FORBIDDEN_KEYS = ("external_tools", "log_dir")
# Dossier de Claude Code, dans le profil de l'utilisateur comme a la racine d'un projet.
CLAUDE_DIR = ".claude"
# Sous-dossier des rapports, relatif a la racine Git du projet (cle `log_subdir`).
DEFAULT_LOG_SUBDIR = "docs/rapport-supervisor"
_GLOB_CHARS = "*?[]"

DEFAULTS = {
    "enabled": True,
    # Severites qui renvoient l'agent au travail. Le reste est signale sans bloquer.
    "block_on_severity": ["CRITICAL"],
    # Categories qui ne bloquent jamais, meme en CRITICAL.
    "never_block_categories": [],
    # Nombre maximal de blocages pour un meme lot de problemes avant de rendre la main.
    "max_block_rounds": 3,
    "max_files": 60,
    "max_findings_in_report": 40,
    "time_budget_seconds": 45,
    "thresholds": {
        "complexity_warn": 10,
        "complexity_critical": 15,
        "function_lines_warn": 50,
        "function_lines_critical": 80,
        "nesting": 4,
        "params": 5,
        "boolean_operators": 4,
        "line_length": 140,
        "file_lines": 800,
        "duplication_lines": 6,
        "duplication_max_reports": 8,
        "duplication_corpus_files": 400,
    },
    "exclude": [
        "**/target/**", "**/build/**", "**/out/**", "**/bin/**", "**/dist/**",
        "**/node_modules/**", "**/.venv/**", "**/venv/**", "**/__pycache__/**",
        "**/generated/**", "**/generated-sources/**", "**/*.min.js", "**/*.bundle.js",
        "**/vendor/**", "**/third_party/**", "**/.git/**", "**/*.lock",
        "**/*.g.dart", "**/*_pb2.py", "**/*.pb.go", "**/migrations/**",
        "**/.claude/**", "**/docs/rapport-supervisor/**", "**/*.lock.json", "**/package-lock.json",
    ],
    "excluded_dirs": [
        ".git", "target", "build", "out", "bin", "dist", "node_modules", ".venv",
        "venv", "__pycache__", ".idea", ".gradle", ".mvn", "generated", "vendor",
        CLAUDE_DIR, ".github",
    ],
    "llm": {
        "enabled": True,
        "cli": "claude",
        "model": "sonnet",
        "timeout_seconds": 180,
        # Appels au modele evites a certaines passes ; ces valeurs gardent une revue a chaque passe.
        "min_changed_lines": 0,
        "code_files_only": False,
        "on_subagent_stop": True,
        "max_diff_chars": 60000,
        "max_static_findings_in_prompt": 25,
        # Fichiers de conventions lus par le relecteur, s'ils existent.
        "convention_files": [
            "CLAUDE.md", ".claude/CLAUDE.md", "CONTRIBUTING.md", "AGENTS.md", ".editorconfig",
            "docs/conventions.md", "docs/CONVENTIONS.md", "CODING_STYLE.md",
        ],
    },
    # Commandes de l'outillage du projet. Vides par defaut : rien n'est lance sans
    # declaration explicite, pour ne jamais declencher de build ou de CI par surprise.
    "external_tools": [],
    "log_dir": "",          # vide = <racine Git>/<log_subdir>
    "log_subdir": DEFAULT_LOG_SUBDIR,   # relatif a la racine Git, admis dans une configuration de projet
    "quiet_paths": [],      # chemins ou le superviseur ne dit rien
    # Constats precis qu'un projet ecarte en ecrivant pourquoi ils sont faux (voir acceptance.py).
    "accepted_findings": [],
}


class Config:
    def __init__(self, data: dict):
        self.data = data
        self.thresholds = data["thresholds"]
        self.excluded_dirs = set(data["excluded_dirs"])
        self.log_subdir = normalize_log_subdir(data.get("log_subdir")) or DEFAULT_LOG_SUBDIR
        # Les rapports ne sont jamais relus, ou qu'ils soient ranges : le motif suit `log_subdir`.
        self._exclude = list(data["exclude"]) + ["**/%s/**" % self.log_subdir]
        self.accepted, self.acceptance_problems = acceptance.parse(data.get("accepted_findings"))

    def __getitem__(self, key):
        return self.data[key]

    def get(self, key, default=None):
        return self.data.get(key, default)

    @property
    def llm(self) -> dict:
        return self.data["llm"]

    def is_excluded(self, rel_path: str) -> bool:
        p = rel_path.replace("\\", "/")
        for pattern in self._exclude:
            if fnmatch.fnmatch(p, pattern) or fnmatch.fnmatch("/" + p, pattern):
                return True
        parts = set(p.split("/"))
        return bool(parts & self.excluded_dirs)

    def is_quiet(self, rel_path: str) -> bool:
        p = rel_path.replace("\\", "/")
        return any(fnmatch.fnmatch(p, pat) for pat in self.data.get("quiet_paths", []))


def normalize_log_subdir(value):
    """Forme normalisee (separateurs `/`) d'un sous-dossier de rapport, ou None s'il est refuse.

    Controle lexical seulement : chemin relatif non vide, sans lecteur ni `:`, sans `..`, sans dossier
    `.git` et sans caractere de motif. Le confinement sous la racine (liens symboliques compris) est
    verifie au moment d'ecrire, quand la racine est connue."""
    if not isinstance(value, str):
        return None
    text = value.strip().replace("\\", "/")
    if not text or text.startswith("/") or ":" in text or any(char in text for char in _GLOB_CHARS):
        return None
    parts = [part for part in text.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." or part.lower() == ".git" for part in parts):
        return None
    return "/".join(parts)


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in (override or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def _read_json(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            loaded = json.load(fh)
    except (OSError, ValueError):
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _drop_untrusted_keys(config: dict):
    """Retire d'une configuration de projet les cles qui designent un programme a lancer
    (`external_tools`, `llm.cli`) ou un emplacement d'ecriture libre (`log_dir`). `log_subdir`, confine
    sous la racine du projet, reste admis.

    Le depot supervise est une source non fiable (depot tiers clone) : seules la configuration
    livree avec le plugin et celle de l'utilisateur honorent ces cles. Retourne la configuration
    nettoyee et la liste des cles retirees."""
    cleaned = {k: v for k, v in config.items() if k not in PROJECT_FORBIDDEN_KEYS}
    dropped = [k for k in PROJECT_FORBIDDEN_KEYS if k in config]
    llm = cleaned.get("llm")
    if isinstance(llm, dict) and "cli" in llm:
        cleaned["llm"] = {k: v for k, v in llm.items() if k != "cli"}
        dropped.append("llm.cli")
    return cleaned, dropped


def _llm_switched_off(llm) -> bool:
    """La revue par modele est coupee : `llm.enabled` faux, ou `llm` qui n'est pas un objet."""
    return not isinstance(llm, dict) or not llm.get("enabled", True)


def _keep_switched_off(trusted: dict, merged: dict) -> dict:
    """Ce que la configuration de l'utilisateur ou du moteur coupe (`enabled`, `llm.enabled`) reste coupe,
    quoi qu'en dise le depot supervise."""
    kept = dict(merged)
    if not trusted.get("enabled", True):
        kept["enabled"] = False
    if _llm_switched_off(trusted.get("llm")):
        llm = merged.get("llm")
        kept["llm"] = dict(llm if isinstance(llm, dict) else DEFAULTS["llm"], enabled=False)
    return kept


def _merge_project_config(data: dict, path: str, user_dir: str) -> dict:
    cleaned, dropped = _drop_untrusted_keys(_read_json(path))
    if "llm" in cleaned and not isinstance(cleaned["llm"], dict):
        sys.stderr.write("superviseur : %s : `llm` n'est pas un objet, ignore\n" % path)
        del cleaned["llm"]
    if dropped:
        sys.stderr.write(
            "superviseur : %s declare %s : ignore, une configuration de projet ne peut pas lancer "
            "de programme ni ecrire hors du projet (log_subdir range les rapports sous sa racine). "
            "A declarer dans %s si c'est voulu.\n"
            % (path, ", ".join(dropped), os.path.join(user_dir, "supervisor.config.json")))
    return _deep_merge(data, cleaned)


def user_config_dir() -> str:
    """Dossier de configuration de Claude Code de la personne qui lance le superviseur."""
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), CLAUDE_DIR)


def load_config(project_dir: str, user_dir: str, script_dir: str = "") -> Config:
    """Fusionne, du plus general au plus specifique :
    valeurs par defaut du code, configuration livree a cote du script (installation
    plugin), configuration utilisateur, configuration du projet (privee de ses cles sensibles, et sans
    pouvoir rallumer ce que les precedentes coupent)."""
    trusted = DEFAULTS
    trusted_paths = [os.path.join(user_dir, "supervisor.config.json")]
    if script_dir:
        trusted_paths.insert(0, os.path.join(script_dir, "supervisor.config.json"))
    for path in trusted_paths:
        if os.path.isfile(path):
            trusted = _deep_merge(trusted, _read_json(path))
    merged = trusted
    for path in (os.path.join(project_dir, CLAUDE_DIR, "supervisor.config.json"),
                 os.path.join(project_dir, ".supervisor.json")):
        if os.path.isfile(path):
            merged = _merge_project_config(merged, path, user_dir)
    config = Config(_keep_switched_off(trusted, merged))
    for problem in config.acceptance_problems:
        sys.stderr.write("superviseur : %s\n" % problem)
    return config
