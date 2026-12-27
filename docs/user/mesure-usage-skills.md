# Mesurer l'usage réel des skills

Savoir si vos skills se déclenchent d'eux-mêmes, ou seulement quand vous tapez `/nom`. Ce guide
compare les moyens de le mesurer et décrit pas à pas l'installation du moyen le plus complet :
la télémétrie OpenTelemetry de Claude Code, reçue par un collecteur local.

La procédure a été exécutée et vérifiée sous **Windows**, avec Claude Code dans l'application de
bureau (onglet Code). Les commandes de planification (étape 6) sont celles de PowerShell ; sous
Linux ou macOS, le principe est le même, la planification relève de `systemd` ou de `launchd`, et
cette variante n'a pas été essayée.

---

## Quel moyen choisir

| Moyen | Appels du modèle | `/nom` tapés | Journal permanent | Mise en place |
|-------|------------------|--------------|-------------------|---------------|
| `/skill-doctor` (Claude Code 2.1.252 ou plus) | non distingués | non distingués | non | aucune |
| Hook [`skill-usage-log`](../../hooks/skill-usage-log/README.md) | oui | non | oui | un hook |
| OpenTelemetry | oui (`claude-proactive`) | oui (`user-slash`) | selon le récepteur | un collecteur, et des données plus larges |

`/skill-doctor` donne le coût de chaque skill dans le contexte, son usage sur sept jours et une
alerte « jamais invoqué ». La documentation de Claude Code ne dit pas s'il distingue un appel du
modèle d'une frappe manuelle.

Le hook ne voit que les appels du modèle : un `/nom` tapé ne passe pas par `PreToolUse`. Pour
compter aussi les `/nom`, il faut OpenTelemetry. Les deux se cumulent sans conflit.

---

## OpenTelemetry : ce que Claude Code exporte

Claude Code émet un événement `claude_code.skill_activated` chaque fois qu'un skill est invoqué,
que ce soit par l'outil `Skill` ou par une commande `/`. D'après la page
[Monitoring usage](https://code.claude.com/docs/en/monitoring-usage) :

| Attribut | Valeurs | Remarque |
|----------|---------|----------|
| `skill.name` | nom du skill | vaut `custom_skill` pour un skill de l'utilisateur ou d'un plugin tiers tant que `OTEL_LOG_TOOL_DETAILS` n'est pas à `1` |
| `invocation_trigger` | `user-slash`, `claude-proactive`, `nested-skill` | distingue frappe manuelle et appel du modèle |
| `skill.source` | `bundled`, `userSettings`, `projectSettings`, `plugin`… | origine du skill |
| `session.id` | identifiant de session | présent sur tous les événements |
| `app.entrypoint` | `cli`, `claude-desktop`, `claude-vscode`… | **absent par défaut** : voir `OTEL_METRICS_INCLUDE_ENTRYPOINT` |
| `vcs.repository.name` | nom du dépôt | **absent par défaut** : voir `OTEL_METRICS_INCLUDE_REPOSITORY` ; déduit du remote `origin` |

---

## Installation

Les chemins ci-dessous utilisent le paramètre `<dossier-otelcol>` : un dossier d'outils de votre
poste, hors de tout dépôt (le fichier d'événements contient des commandes et des noms de dossiers).

### 1. Télécharger le collecteur

Il faut l'édition **contrib** du collecteur OpenTelemetry : elle contient l'exportateur de fichiers
que l'édition de base n'a pas. Version vérifiée : 0.167.0.

```powershell
gh release download v0.167.0 --repo open-telemetry/opentelemetry-collector-releases --pattern "otelcol-contrib_0.167.0_windows_amd64.tar.gz*" --dir <dossier-otelcol>
```

Vérifier l'empreinte, puis extraire :

```powershell
$archive = "<dossier-otelcol>\otelcol-contrib_0.167.0_windows_amd64.tar.gz"
$attendu = (Get-Content "$archive.sha256" -Raw).Trim().Split(' ')[0].ToLower()
$obtenu  = (Get-FileHash $archive -Algorithm SHA256).Hash.ToLower()
if ($attendu -eq $obtenu) { 'EMPREINTE OK' } else { 'EMPREINTE DIFFERENTE : ne pas continuer' }
tar -xzf $archive -C <dossier-otelcol>
```

Les versions publiées sont sur
[opentelemetry-collector-releases](https://github.com/open-telemetry/opentelemetry-collector-releases/releases).

### 2. Écrire la configuration

Créer `<dossier-otelcol>/config.yaml`, en remplaçant `<dossier-otelcol>` par le chemin réel, écrit
avec des `/` :

```yaml
receivers:
  otlp:
    protocols:
      http:
        endpoint: 127.0.0.1:4318
exporters:
  file:
    path: <dossier-otelcol>/claude-events.jsonl
    rotation:
      max_megabytes: 10
      max_backups: 3
service:
  telemetry:
    metrics:
      level: none
  pipelines:
    logs:
      receivers: [otlp]
      exporters: [file]
```

- Le récepteur n'écoute que sur `127.0.0.1` : rien n'est exposé sur le réseau.
- La rotation borne le fichier à 10 Mo par fichier, trois sauvegardes.
- `service.telemetry.metrics.level: none` désactive les métriques internes du collecteur. Sans cela,
  il écoute par défaut sur le port 8888 : sur le poste de test ce port était déjà pris et le
  collecteur s'arrêtait au démarrage.

### 3. Brancher Claude Code

Ajouter un bloc `env` dans `~/.claude/settings.json`, sans toucher au reste du fichier :

```json
"env": {
  "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
  "OTEL_METRICS_EXPORTER": "none",
  "OTEL_LOGS_EXPORTER": "otlp",
  "OTEL_EXPORTER_OTLP_ENDPOINT": "http://127.0.0.1:4318",
  "OTEL_LOG_TOOL_DETAILS": "1",
  "OTEL_METRICS_INCLUDE_REPOSITORY": "1",
  "OTEL_METRICS_INCLUDE_ENTRYPOINT": "1"
}
```

| Variable | Rôle |
|----------|------|
| `CLAUDE_CODE_ENABLE_TELEMETRY` | active la télémétrie |
| `OTEL_METRICS_EXPORTER` | `none` : seuls les événements (logs) sont exportés |
| `OTEL_LOGS_EXPORTER` et `OTEL_EXPORTER_OTLP_ENDPOINT` | envoient les événements au collecteur local |
| `OTEL_LOG_TOOL_DETAILS` | à `1`, les noms de vos skills apparaissent en clair |
| `OTEL_METRICS_INCLUDE_REPOSITORY` | ajoute `vcs.repository.*` pour ventiler par projet (Claude Code 2.1.269 ou plus) |
| `OTEL_METRICS_INCLUDE_ENTRYPOINT` | ajoute `app.entrypoint` : `claude-desktop`, `cli`… |

Un bloc dans `~/.claude/settings.json` s'applique à tous les projets, y compris aux sessions de
l'onglet Code de l'application de bureau. Dans le `settings.json` d'un projet, il ne s'applique qu'à
ce projet et serait partagé avec quiconque clone le dépôt : à éviter pour la télémétrie.

Sauvegarder le fichier avant de le modifier. Les variables ne sont lues qu'au démarrage d'une
session : relancer Claude Code.

### 4. Lancer le collecteur

```powershell
<dossier-otelcol>\otelcol-contrib.exe --config <dossier-otelcol>\config.yaml
```

Le collecteur doit tourner **avant** vos sessions. Sans lui, Claude Code fonctionne normalement
mais les événements de la période sont perdus.

### 5. Vérifier

Ouvrir une nouvelle session, faire invoquer un skill, puis chercher l'événement :

```powershell
Select-String -Path <dossier-otelcol>\claude-events.jsonl -Pattern skill_activated
```

Le fichier contient du JSON OTLP imbriqué : un script est nécessaire pour en tirer un tableau. Sur
le poste de test, une session de l'application de bureau a produit un événement `skill_activated`
avec `invocation_trigger = claude-proactive`, `skill.source = bundled`, `app.entrypoint =
claude-desktop` et `vcs.repository.name` au nom du dépôt. Si le fichier reste vide, lancer
`claude --debug-file <chemin>` et chercher `[3P telemetry]` dans la sortie.

### 6. Démarrer le collecteur à l'ouverture de session Windows

Une tâche planifiée, sans droits administrateur :

```powershell
$ps = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
$action = New-ScheduledTaskAction -Execute $ps -Argument '-NoProfile -WindowStyle Hidden -Command "& ''<dossier-otelcol>\otelcol-contrib.exe'' --config ''<dossier-otelcol>\config.yaml''"' -WorkingDirectory '<dossier-otelcol>'
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName 'OtelCollector-Claude' -Action $action -Trigger $trigger -Settings $settings -Description 'Collecteur OpenTelemetry local pour Claude Code'
```

- Le chemin complet de `powershell.exe` est nécessaire : avec `powershell.exe` seul, le Planificateur
  ne le trouve pas (code `0x80070002`).
- `-ExecutionTimeLimit` à zéro retire la limite par défaut de trois jours.
- Si un collecteur tourne déjà dans une fenêtre, la tâche échouera sur le port 4318 occupé : fermer
  d'abord la fenêtre.
- Sur le poste de test, la tâche a disparu une fois sans cause identifiée ; elle a été recréée à
  l'identique. Vérifier sa présence si le fichier d'événements cesse de grossir.

Gérer la tâche :

```powershell
Start-ScheduledTask -TaskName 'OtelCollector-Claude'
```

```powershell
Stop-ScheduledTask -TaskName 'OtelCollector-Claude'
```

```powershell
Unregister-ScheduledTask -TaskName 'OtelCollector-Claude' -Confirm:$false
```

---

## Données collectées et confidentialité

- Avec `OTEL_LOG_TOOL_DETAILS=1`, les événements d'outils incluent aussi les commandes Bash et les
  paramètres des outils, bien au-delà du nom des skills. D'après la page Monitoring usage, des
  attributs de compte comme l'adresse e-mail peuvent aussi y figurer.
- Le fichier reste sur le poste : ne jamais le placer dans un dépôt.
- Le bloc `env` ne contient aucun secret.

## Retrait

1. Supprimer la tâche : `Unregister-ScheduledTask -TaskName 'OtelCollector-Claude' -Confirm:$false`.
2. Arrêter le collecteur s'il tourne encore : `Stop-Process -Name otelcol-contrib`.
3. Retirer le bloc `env` de `~/.claude/settings.json`.
4. Supprimer `<dossier-otelcol>`.

## Sources

- [Monitoring usage](https://code.claude.com/docs/en/monitoring-usage) : variables `OTEL_*`,
  événements et attributs.
- [Exportateur de fichiers du collecteur](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/exporter/fileexporter/README.md) :
  options `path` et `rotation`.
