# Feuille de route d'une application

Une seule par application, toujours au même endroit : `docs/project/governance/ROADMAP.md`. Le
`README.md` racine et `docs/README.md` y mènent par un lien. Elle répond, en une lecture, à quatre
questions : où en est-on, que fait-on ensuite, qu'est-ce qui bloque, qui doit décider quoi.

Gabarit : `templates/roadmap.md`.

## Les six parties

| Partie | Ce qu'on y lit |
|---|---|
| En bref | le but, où on en est, la prochaine étape, ce qui bloque |
| Vue d'ensemble | toutes les étapes, ce que chacune apporte, son état, son avancement |
| En cours | les travaux ouverts, ce qui reste, ce qu'ils attendent |
| Ensuite | les travaux prévus, leur raison, leur condition de départ |
| Décisions attendues | ce que seul le propriétaire peut débloquer |
| Livré | les résultats, du plus récent au plus ancien |

Les six parties sont toujours présentes, dans cet ordre. Une partie sans contenu le dit en une phrase
(« Aucune décision attendue. »).

## Règles d'écriture

- **Une étape porte un nom en langage courant**, qui dit ce qu'elle apporte à l'utilisateur. Un code
  du projet (M2, H-13) peut suivre entre parenthèses, jamais seul.
- **Six états** : Livré, En cours, À faire, Bloqué, À décider, Abandonné. Un travail bloqué dit par quoi.
- **Un avancement se compte** : tâches cochées d'un changement OpenSpec, tâches closes d'un backlog. La
  source du compte est écrite. Sans source, la case reste vide : jamais de pourcentage estimé.
- **Pas de SHA, de compteur de tests, de seuil ni de réglage de CI** : `STATUS.md` ou une preuve les porte.
- **120 lignes au plus.** Le détail se lit derrière un lien.
- **Mise à jour dans la même pull request** que le travail décrit, avec la date en tête.

## Écrire la première version

1. Relever les sources : roadmaps et backlogs existants, `openspec/changes/` (actifs et archivés),
   dernier audit et ses sprints, `STATUS.md`, étiquettes de version, ADR proposés.
2. Regrouper le travail en étapes : dix au plus. Si le projet n'a pas de jalons, le découpage est une
   proposition : le dire à l'utilisateur et le lui faire valider.
3. Compter l'avancement depuis les sources, puis remplir le gabarit.
4. Chercher ce qui lit l'ancien fichier (tests, scripts, workflows, hooks) : adapter le contrôle dans le
   même changement, sans l'affaiblir. Une valeur qu'il vérifie se déplace vers `STATUS.md`, et le
   contrôle la suit.
5. Fondre les autres roadmaps dans celle-ci. Un relevé daté va dans `docs/project/history/`, le plan
   détaillé d'une étape dans `docs/project/roadmap/`.
6. Contrôler : `check_docs.py --root .` ne signale plus rien sur la feuille de route.

`STATUS.md` reste facultatif. S'il existe, il porte le détail et les preuves ; la feuille de route y
renvoie et ne le recopie pas.
