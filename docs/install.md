# Installer un artefact du registre

Chaque type d'artefact s'installe à sa façon. Ce document donne la procédure exacte, type par type,
et les emplacements par surface.

---

## Les deux portées

| Portée | Emplacement | Effet |
|--------|-------------|-------|
| Utilisateur | `~/.claude/` | tous vos projets |
| Projet | `<projet>/.claude/` | ce dépôt seulement, et partageable avec l'équipe si versionné |

Sous Windows, `~` est `%USERPROFILE%`, donc `C:\Users\<vous>\.claude\`.

---

## Plugins

La seule installation automatisée, parce que le dépôt est une marketplace.

```bash
claude plugin marketplace add FTurleque/ai-toolkit-registry
claude plugin install <nom>@ai-toolkit-registry

claude plugin list                  # vérifier
claude plugin details <nom>         # voir ce qu'il apporte
claude plugin update <nom>@ai-toolkit-registry
claude plugin uninstall <nom>@ai-toolkit-registry
```

Depuis un clone local, pour essayer avant publication :

```bash
claude plugin marketplace add .
claude plugin install <nom>@ai-toolkit-registry
```

Un plugin ne modifie pas votre `settings.json` : il porte lui-même la déclaration de ses hooks, de
ses sous-agents et de ses commandes. Le désinstaller les retire tous.

---

## Skills

| Surface | Emplacement |
|---------|-------------|
| Claude Code, portée utilisateur | `~/.claude/skills/<nom>/` |
| Claude Code, portée projet | `<projet>/.claude/skills/<nom>/` |
| Application de bureau | les réglages de l'application, ou via un plugin |
| claude.ai | téléverser le dossier dans les skills du compte ou du projet |
| API / Agent SDK | pointer le chemin du dossier dans la configuration de l'agent |

```bash
python tools/install_skill.py install java-code-review
python tools/install_skill.py check java-code-review       # la copie correspond-elle au dépôt ?
python tools/install_skill.py uninstall java-code-review
```

`install_skill.py` copie le dossier du skill dans `~/.claude/skills/<nom>/` (ou
`$CLAUDE_CONFIG_DIR/skills/`, ou `--dest`), sans lien symbolique. Il livre les fichiers que Git ne
masque pas dans ce dossier : suivis, ou non suivis et non ignorés
(`git ls-files --cached --others --exclude-standard`). Un fichier ignoré par Git, comme un rapport
du superviseur écrit dans `docs/rapport-supervisor/` par une commande lancée depuis le dossier du
skill, n'est ni copié ni comparé. Hors d'un dépôt Git, tout le dossier est livré. Les caches Python
(`__pycache__`, `.pytest_cache`, `*.pyc`) ne le sont jamais, et un skill dont `SKILL.md` serait
ignoré est refusé.

Le dépôt reste la source de vérité : après une modification, relancer `install` ; `check` échoue
tant que la copie installée diffère des fichiers livrés. Une
copie installée puis retouchée à la main n'est jamais écrasée sans sauvegarde : elle est d'abord
recopiée dans `~/.claude/skills-backup/<nom>-<horodatage>/` (suffixe `-2`, `-3`… quand une
sauvegarde de la même seconde existe déjà).

La copie manuelle reste possible, à condition de prendre le dossier entier — `SKILL.md` seul perd
les `resources/` et les `examples/` auxquels il renvoie :

```bash
cp -r skills/development/java-code-review ~/.claude/skills/
```

Certains skills s'appuient sur un dossier de ressources voisin, à installer avec eux : `adr-policy`
pour les skills `adr-*`, `git-submodule-common` pour `publish-git-submodule` et
`install-git-submodule`, dont l'usage est décrit dans [git-submodule-sync.md](git-submodule-sync.md).

---

## Sous-agents

```bash
cp agents/<nom>.md ~/.claude/agents/
```

Invocation : `@<nom>`. Pour un sous-agent livré par un plugin : `@<plugin>:<agent>`.

---

## Commandes

```bash
cp commands/<nom>.md ~/.claude/commands/
```

Invocation : `/<nom>`, ou `/<plugin>:<commande>` pour une commande livrée par un plugin.

---

## Hooks

Un hook autonome se déclare dans un `settings.json`. Fusionner l'extrait `settings.hooks.json` de
l'artefact dans `~/.claude/settings.json` ou `<projet>/.claude/settings.json`, **sans écraser les
hooks déjà présents** : la structure est `hooks` → événement → liste de groupes → liste de
handlers, et plusieurs handlers peuvent coexister sur un même événement.

```json
{
  "hooks": {
    "Stop": [
      {
        "matcher": "",
        "hooks": [
          { "type": "command", "command": "python \"$HOME/.claude/hooks/mon-hook.py\"", "timeout": 60 }
        ]
      }
    ]
  }
}
```

La chaîne `command` passe par un shell : `sh -c` sous Linux et macOS, Git Bash sous Windows, ou
PowerShell si Git Bash est absent. `$HOME` se développe dans les trois ; `~` entre guillemets, non.
La forme exec existe aussi : `command` désigne alors l'exécutable et `args` la liste de ses
arguments, sans shell, donc sans développement de `$HOME` ni de `~`.

Sauvegarder le fichier avant de le modifier. Quand un hook fait partie d'un outil plus large,
préférer sa version empaquetée en plugin : elle s'installe et se retire proprement.

Pour savoir si vos skills se déclenchent d'eux-mêmes, le hook `skill-usage-log` les journalise ;
[mesure-usage-skills.md](mesure-usage-skills.md) le compare à `/skill-doctor` et à la télémétrie
OpenTelemetry, et décrit l'installation de cette dernière.

---

## Instructions et règles

Un gabarit de projet se copie à la racine du dépôt cible et se remplit :

```bash
cp instructions/<nom>/CLAUDE.md /chemin/du/projet/CLAUDE.md
```

Versionner `CLAUDE.md` pour le partager avec l'équipe ; garder `CLAUDE.local.md` hors de git.

Les règles (`rules/*.md`) se copient dans `<projet>/.claude/rules/` pour un dépôt, ou dans
`~/.claude/rules/` pour tous vos projets. Un MCP ou un hook peut aussi livrer une règle qui
explique à Claude comment s'en servir ; elle s'installe de la même façon :

```bash
mkdir -p ~/.claude/rules
cp instructions/user-global-rules/rules/*.md ~/.claude/rules/
```

`/memory`, dans une nouvelle session, liste les fichiers chargés.

---

## Serveurs MCP

| Portée | Emplacement |
|--------|-------------|
| Projet | `<projet>/.mcp.json`, versionné |
| Utilisateur | configuration Claude Code de l'utilisateur |
| Plugin | champ `mcpServers` du `plugin.json` |

Fusionner l'extrait `.mcp.json` de l'artefact, renseigner les secrets **par variables
d'environnement**, puis vérifier dans une nouvelle session que les outils `mcp__<serveur>__*`
apparaissent. En portée utilisateur : `claude mcp add-json --scope user <serveur> '<objet JSON>'`,
puis `claude mcp list` pour l'état de connexion.

Claude Code développe `${VAR}` dans `command`, `args`, `env` et `url`. Claude Desktop
(`claude_desktop_config.json`) ne le fait pas : y écrire les valeurs résolues.

---

## Outils tiers

Certains artefacts s'appuient sur un outil qui n'est pas dans ce dépôt. Il s'installe chez son
éditeur ; le `requires` de l'artefact dit s'il est obligatoire ou facultatif.

| Outil | Utilisé par | Installation |
|-------|-------------|--------------|
| Archgate CLI | `adr-audit`, `adr-check`, `adr-author`, `adr-policy`, `arc42-architecture`, `setup-app-documentation` — facultatif | voir [cli.archgate.dev](https://cli.archgate.dev) ; `archgate --version` pour vérifier |
| Plugin Claude Code Archgate | aucun artefact du registre n'en dépend | `claude plugin marketplace add https://plugins.archgate.dev/archgate.git`, puis `claude plugin install archgate@archgate` |
| RTK | `rtk` (hook) — obligatoire | voir le README du hook |

Les skills ADR utilisent le **CLI** Archgate, pas son plugin : le plugin est un produit distinct
(compte requis), dont `adr-policy/resources/archgate.md` documente les effets de bord.

---

## Styles de sortie

```bash
cp output-styles/<nom>.md ~/.claude/output-styles/
```

Puis sélectionner le style dans la session avec `/output-style`.

---

## Vérifier qu'une installation a pris

| Type | Vérification |
|------|--------------|
| Plugin | `claude plugin list`, puis `claude plugin details <nom>` |
| Skill | demander à Claude ce qu'il sait faire sur le sujet de la skill |
| Sous-agent | `@<nom>` doit être proposé à la complétion |
| Commande | `/<nom>` doit apparaître dans la liste des commandes |
| Hook | déclencher son événement et observer son effet, ou ses traces |
| Serveur MCP | les outils `mcp__<serveur>__*` sont disponibles dans la session |
| Style de sortie | `/output-style` doit le lister |

---

## Désinstaller

Un plugin : `claude plugin uninstall <nom>@ai-toolkit-registry`.

Tout le reste a été copié à la main : supprimer le fichier ou le dossier à son emplacement
d'installation. Pour un hook, retirer en plus son handler du `settings.json`.
