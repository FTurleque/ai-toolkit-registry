---
name: security
description: Auditer la sécurité d’une application entière, sans rien modifier, et en tirer un rapport local et des actions.
argument-hint: "[zones ou chemins]"
disable-model-invocation: true
---

# Audit de sécurité

Lecture seule : l’audit constate, il ne corrige pas.

1. **Délimiter.** Préparer d’abord le fichier des actions comme le dit `${CLAUDE_PLUGIN_ROOT}/skills/pilot/SKILL.md`, « Actions de l’utilisateur ». Lire les consignes, l’architecture et la politique de sécurité du dépôt. Découper
   l’application en zones selon ses frontières de confiance, par exemple entrées réseau, processus,
   stockage, installeur, CI et dépendances. Avec un argument, auditer seulement ce qu’il nomme.
2. **Auditer.** Un agent `fury:security` par zone, trois en même temps au plus, avec la consigne
   « auditer » et la zone.
3. **Vérifier.** Relire dans le code chaque constat Critique, Élevé et Moyen avant de le retenir. Noter
   les fausses alertes et leur raison. Réunir les doublons.
4. **Ranger.** Écrire le rapport dans `docs/rapport-securite/<AAAAMMJJ-HHMMSS>.md` du dossier principal.
   Créer au besoin ce dossier avec un fichier `.gitignore` contenant `*` : un constat de sécurité ne va
   ni dans Git, ni dans une issue, ni dans une pull request, le dépôt pouvant être public. Vérifier avec
   `git check-ignore` avant d’écrire.
5. **Rendre.** Donner le tableau des constats par gravité, le lien vers le rapport et ce qui n’a pas été
   audité. Ajouter à `docs/project/actions.md` une action « lire le rapport et choisir les corrections »,
   sans détail exploitable, selon `${CLAUDE_PLUGIN_ROOT}/examples/actions.md`.

Les corrections que l’utilisateur demande passent par une campagne ou une correction à part. Leur commit
et leur pull request décrivent le comportement corrigé, sans mode d’emploi de l’attaque.
