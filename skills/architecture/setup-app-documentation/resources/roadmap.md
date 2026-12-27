# Feuille de route d'une application

Une seule par application, toujours au même endroit : `docs/project/governance/ROADMAP.md`. Le
`README.md` racine et `docs/README.md` y mènent par un lien. Le lecteur y trouve où en est le projet,
ce qui marche, ce qui reste, qui doit agir et ce qui bloque, sans ouvrir un autre fichier.

Gabarit : `templates/roadmap.md`.

## Les dix parties

| Partie | Ce qu'on y lit |
|---|---|
| En bref | le but, où on en est, la prochaine étape, ce qui bloque |
| Vue d'ensemble | toutes les étapes, leur état, leur avancement, et le schéma de leurs dépendances |
| Prochaines actions | les actions dans l'ordre, avec qui agit |
| Étapes en détail | pour chaque étape : pourquoi, ce qui est fait, ce qui reste, quand elle est terminée |
| Décisions attendues | ce que seul le propriétaire peut débloquer, et ce qui se passe sans réponse |
| Risques | ce qui peut mal tourner, l'effet possible, ce qui est prévu |
| Hors périmètre | ce que l'application ne fera pas |
| Livré | les résultats datés, du plus récent au plus ancien |
| Améliorations envisagées | ce qui marche déjà et pourrait marcher mieux, avec sa condition de départ |
| Idées de fonctionnalités | ce que l'application ne fait pas encore, avec sa condition de départ |

Les dix parties sont toujours présentes, dans cet ordre. Une partie sans contenu le dit en une phrase
(« Aucune décision attendue. »).

## Le détail d'une étape

Un détail par étape de la vue d'ensemble, même livrée :

- une étape **ouverte** est une sous-partie `###`, toujours visible ;
- une étape **livrée** est un bloc `<details>`, replié par défaut, dont le `<summary>` porte le titre. Une
  ligne vide suit `</summary>` et précède `</details>`, sinon le Markdown du bloc n'est pas rendu.

Une étape qui passe à « Livré » se replie dans le même changement.

| Élément | Étape livrée | Étape ouverte |
|---|---|---|
| Pourquoi : le besoin, en une ou deux phrases | oui | oui |
| Ce qui est fait, en capacités pour l'utilisateur | oui | oui, s'il y en a |
| Ce qui reste, en cases à cocher | non | oui |
| Limite connue, ou point non prouvé | s'il y en a | s'il y en a |
| Terminée quand : un résultat constatable | non | oui |
| Dépend de : décision, accès, autre étape | non | oui |
| Détail : liens vers fiches, changements, preuves | oui | oui |

Une étape qui contient plusieurs chantiers donne une sous-partie `####` à chacun, avec son état.

## Règles d'écriture

- **Une étape porte un nom en langage courant**, qui dit ce qu'elle apporte à l'utilisateur. Un code
  du projet (M2, H-13) peut suivre entre parenthèses, jamais seul.
- **Six états** : Livré, En cours, À faire, Bloqué, À décider, Abandonné. Un travail bloqué dit par quoi.
- **Un avancement se compte** : tâches cochées d'un changement OpenSpec, tâches closes d'un backlog. La
  source du compte est écrite. Sans source, la case reste vide : jamais de pourcentage estimé.
- **Le reste à faire se regroupe** : quelques cases qui disent un résultat, pas la copie du `tasks.md`.
- **Rien d'inventé** : un risque ou une exclusion vient d'une source du dépôt. Aucune date promise que le
  propriétaire n'a pas donnée.
- **Une amélioration ou une idée dit son origine** : « Projet », avec un lien vers le document qui la porte,
  ou « Proposition » quand l'assistant la suggère. Une proposition ne contredit ni un ADR accepté ni le hors
  périmètre. Une idée retenue devient une étape et quitte la liste ; une idée refusée passe au hors périmètre.
- **Pas de SHA, de compteur de tests, de seuil ni de réglage de CI** : `STATUS.md` ou une preuve les porte.
- **300 lignes au plus.** Au-delà, le plan d'une étape va dans `docs/project/roadmap/`, derrière un lien.
- **Mise à jour dans la même pull request** que le travail décrit, avec la date en tête.

## Écrire la première version

1. Relever les sources : roadmaps et backlogs existants, `openspec/changes/` (actifs et archivés),
   fiches fonctionnelles, leurs exclusions et leurs questions ouvertes, registre des risques, périmètre d'arc42 §1,
   dernier audit et ses sprints, `STATUS.md`, étiquettes de version, ADR proposés.
2. Regrouper le travail en étapes : dix au plus. Si le projet n'a pas de jalons, le découpage est une
   proposition : le dire à l'utilisateur et le lui faire valider.
3. Compter l'avancement depuis les sources, puis remplir le gabarit. Lire chaque changement ouvert en
   entier : c'est lui qui donne le « reste » et le « terminée quand ».
4. Chercher ce qui lit l'ancien fichier (tests, scripts, workflows, hooks) : adapter le contrôle dans le
   même changement, sans l'affaiblir. Une valeur qu'il vérifie se déplace vers `STATUS.md`, et le
   contrôle la suit.
5. Fondre les autres roadmaps dans celle-ci. Un relevé daté va dans `docs/project/history/`, le plan
   détaillé d'une étape dans `docs/project/roadmap/`.
6. Contrôler : `check_docs.py --root .` ne signale plus rien sur la feuille de route. Regarder aussi le
   schéma rendu : un libellé Mermaid qui commence par « 1. » est lu comme une liste.

`STATUS.md` reste facultatif. S'il existe, il porte les preuves et les mesures ; la feuille de route y
renvoie et ne les recopie pas.

## Une page pour toutes les applications

`roadmap-page/build_page.py` réunit les feuilles de route de plusieurs dépôts dans un seul fichier HTML :
un onglet par application, l'avancement en ligne de métro, le schéma, et les étapes livrées repliées. Elle
sert là où le Markdown ne replie pas les blocs `<details>`. Les fichiers `ROADMAP.md` restent la
référence : la page se régénère après chaque changement, elle ne se modifie pas à la main.

```bash
pip install markdown
npm install mermaid playwright
python build_page.py --diagrams minos=../minos jarvis=../jarvis@develop
```

- `nom=chemin[@branche]` : le nom sert d'ancre, l'ordre est celui des onglets. Les liens mènent au dépôt
  GitHub, sur la branche donnée (`main` par défaut). Un fichier absent de cette branche devient un simple
  texte : faire `git fetch` avant de générer.
- La page est écrite dans `feuilles-de-route.html`, dans le répertoire de travail.
- Les schémas demandent Node.js, Playwright avec son Chromium et Mermaid, installés dans le répertoire de
  travail. Sans `--diagrams`, la page se fait sans eux.
- Une étape sans état ou une vue d'ensemble mal formée arrête la génération, avec le nom de l'application.
- La page charge la police Figtree depuis Google Fonts, et reste lisible sans réseau.
- Publier la page dans un artefact privé. Garder le même artefact d'une génération à l'autre.

Tests : `python -m unittest discover -s roadmap-page`.
