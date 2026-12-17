# Journal des appels de skills

Un hook `PreToolUse` qui note, à chaque appel de l'outil `Skill` par le modèle, le nom du skill dans
un journal JSONL local. Il répond à une question simple : mes skills se déclenchent-ils d'eux-mêmes,
ou seulement quand je tape `/nom` ?

## Événement et déclenchement

| Événement | Quand il se produit | Peut bloquer |
|-----------|---------------------|--------------|
| `PreToolUse`, outil `Skill` | le modèle décide d'invoquer un skill | oui en général, **pas ce hook** |

Un `/nom` tapé par l'utilisateur ne passe pas par `PreToolUse` : il n'est pas journalisé. Le journal
mesure donc le déclenchement automatique, pas l'usage manuel. Les skills invoqués par un sous-agent
sont journalisés comme les autres.

## Effets de bord

| | |
|---|---|
| Lit | le JSON de l'événement sur l'entrée standard |
| Écrit | une ligne par appel dans `~/.claude/skill-usage/skill-usage.jsonl`, ou dans le fichier nommé par la variable d'environnement `SKILL_USAGE_LOG` |
| Contenu d'une ligne | `ts` (UTC), `skill`, `session`, `cwd` ; **jamais** les arguments du skill |
| Bloque | rien ; sort toujours en 0 |
| Réseau | aucun |

Le `cwd` permet de distinguer les projets quand le hook est installé globalement. Il dévoile des
noms de dossiers : le journal reste sur le poste et n'est jamais envoyé.

## Installation

1. Copier le dossier du hook :

   ```bash
   cp -r hooks/skill-usage-log ~/.claude/hooks/
   ```

2. Fusionner `settings.hooks.json` dans `~/.claude/settings.json` (tous les projets) ou
   `<projet>/.claude/settings.json` (un projet), en conservant les handlers déjà présents sur
   `PreToolUse`.
3. Relancer Claude Code : les hooks sont lus au démarrage de la session.

Retrait : retirer le handler du `settings.json`, puis supprimer `~/.claude/hooks/skill-usage-log/`
et, si on n'en veut plus la trace, `~/.claude/skill-usage/`.

## Lecture du journal

```bash
python ~/.claude/hooks/skill-usage-log/log_skill_usage.py --summary
```

Le compte par skill vient sur la sortie standard ; les lignes illisibles du journal, ignorées,
sont signalées sur stderr. Un skill installé qui n'apparaît jamais après plusieurs semaines d'usage
a probablement une `description` qui ne déclenche pas : reprendre son cas d'usage principal en
tête de phrase, ou le tester avec `claude plugin eval`.

## Garde-fous

- `timeout` de 10 s dans l'extrait ; le script rend la main en quelques millisecondes.
- Pas de boucle ni de récursion : il ne lance ni Claude ni aucun autre outil.
- Un échec de lecture ou d'écriture (JSON illisible, disque plein) est tracé sur stderr, le code de
  sortie reste 0 : un incident de journalisation ne gêne jamais un appel de skill.
- `python log_skill_usage.py --self-test` vérifie le script sur des cas construits, sans toucher au
  vrai journal.

## Limites

- Claude Code uniquement : les hooks n'existent pas ailleurs.
- Ne voit pas les `/nom` tapés, ni les skills lus autrement que par l'outil `Skill`.
- Le journal grossit sans borne (une ligne d'environ 150 octets par appel) : le purger à la main.
- Vérifié sous Windows, dans l'application de bureau de Claude Code, avec le hook déclaré en forme
  `command` dans le `settings.json` du projet : un appel de skill par le modèle a produit la ligne
  attendue. La forme `args` avec `~` de `settings.hooks.json` (celle du gabarit des hooks) n'a pas
  été essayée : si `~` n'est pas développé chez vous, passer à la forme `command` avec un chemin
  complet.
- Un journal vide prouve que rien ne s'est déclenché pendant la période, pas qu'une description est
  mauvaise : aucune tâche n'a peut-être correspondu au skill.
