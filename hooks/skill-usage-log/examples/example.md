# Exemple

## Entrée reçue

Ce que Claude Code envoie sur l'entrée standard quand le modèle appelle un skill (champs utiles) :

```json
{
  "session_id": "49efbe8c-b6fa-4c28-95fc-264c9b7da4ee",
  "cwd": "<dossier du projet>",
  "hook_event_name": "PreToolUse",
  "tool_name": "Skill",
  "tool_input": { "skill": "adr-audit", "args": "tous les ADR" }
}
```

## Sortie produite

Rien sur la sortie standard. Une ligne est ajoutée au journal, sans les arguments du skill :

```json
{"ts": "2026-12-17T19:27:55+00:00", "skill": "adr-audit", "session": "49efbe8c-b6fa-4c28-95fc-264c9b7da4ee", "cwd": "<dossier du projet>"}
```

`python log_skill_usage.py --summary` compte ensuite les appels :

```text
adr-audit  1

Total : 1 appel(s)
```

## Ce qui s'est passé

Le skill s'exécute normalement : le hook ne bloque et ne modifie rien. Un skill qui n'apparaît
jamais dans le journal après plusieurs semaines d'usage est un candidat à une description plus
précise, ou à la suppression.
