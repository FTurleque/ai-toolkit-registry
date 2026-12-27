# Architecture — norme arc42

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Imposer que toute décision et toute évolution d'architecture soient tracées en ADR et reflétées dans la documentation arc42 du dépôt, dans le même changement.

La documentation d'architecture suit **arc42**, avec **C4** pour les vues, des **ADR** pour les
décisions et **Mermaid** pour tous les diagrammes.

**Source de vérité** : `docs/architecture/` · **Skill de référence** : `arc42-architecture`

## 1. Ce qui déclenche une mise à jour

Dès qu'un changement entre dans une de ces catégories, la documentation est mise à jour dans le même
commit ou la même pull request, pas plus tard.

| Changement | À mettre à jour |
| --- | --- |
| Nouveau type d'artefact, nouveau bloc du dépôt, nouvel outil dans `tools/` | `05-vue-blocs.md`, `04-strategie-solution.md` + ADR |
| Changement de la règle de rangement, du schéma ou des surfaces | `04`, `08`, `docs/user/surfaces.md` + ADR |
| Nouvelle intégration externe (marketplace, CI, outil tiers) | `03-contexte-perimetre.md`, `05`, `07-vue-deploiement.md` |
| Changement du workflow CI | `08-concepts-transverses.md` (§8.13), `07` |
| Nouvelle exigence qualité | `01`, `10-exigences-qualite.md`, `quality/scenarios.md` |
| Contournement assumé, dette acceptée | `11-risques-dette.md`, `risks/register.md` |
| Décision annulant une décision antérieure | Nouvel ADR, ancien passé à `Remplacée`, index `09-decisions.md` |
| Suppression d'un bloc ou d'un dossier | Toutes les sections et diagrammes qui le citent |

Un diagramme se met à jour avec le texte : un diagramme périmé nuit plus qu'un diagramme absent.

## 2. Quand un ADR est obligatoire

Un ADR est requis dès qu'un choix remplit au moins un de ces critères : coûteux à inverser ; modifie
une frontière ou une dépendance majeure ; engage une technologie structurante ; répond à un objectif
qualité critique ; introduit un risque important ; a demandé de comparer plusieurs options.

Emplacement : `docs/architecture/adr/<PRÉFIXE>-<NNN>-<slug>.md`, au format Archgate (front matter
`id`, `title`, `domain`, `rules`, `files` ; statut en tête de la section `Decision`). Ce dossier est
le registre Archgate (`paths.adrs` dans `.archgate/config.json`) : il ne contient que des ADR et leurs
fichiers `.rules.ts`.

> **Un ADR accepté ne se supprime ni ne se réécrit.** Changer d'avis produit un nouvel ADR ;
> l'ancien passe à `Remplacée`. Un ADR rejeté reste dans le dépôt. **Seul le mainteneur** accepte ou
> remplace un ADR : un ADR rédigé reste « Proposée ».

La politique de pertinence est dans `skills/architecture/adr-policy/resources/policy.md`.

## 3. Règles de diagrammes

| Vue | Type Mermaid |
| --- | --- |
| §3 contexte | `C4Context` |
| §5 conteneurs, composants | `C4Container`, `C4Component` |
| §6 exécution | `sequenceDiagram` |
| §7 déploiement | `C4Deployment` |

- Interdits : diagramme ASCII ; image binaire comme source ; C4 refait à la main en `flowchart` ;
  plusieurs niveaux C4 sur un même diagramme.
- Obligatoires : type de diagramme en première ligne, puis `title` ; type et portée annoncés au-dessus
  du bloc ; nom et responsabilité pour chaque élément ; relations libellées par un verbe ; mêmes noms
  dans les sections 3, 5, 6, 7 et dans les ADR.

## 4. Règles de vérité

- Ne jamais présenter une hypothèse comme un fait : `Hypothèse à valider`, avec la preuve nécessaire.
- Information absente : `Non déterminé`. Aucune valeur plausible inventée.
- N'inventer ni composant, ni protocole, ni objectif qualité, ni justification historique.
- Chaque élément documenté cite son fichier source.
- L'exactitude passe avant l'exhaustivité.

## 5. Rédaction

La documentation décrit l'état présent. Pas de récit du changement : ni « auparavant », ni « déplacé
depuis », ni « ne… plus ». Le commit, le diff et `CHANGELOG.md` portent l'historique.

## 6. Contrat de sortie

Pour un changement d'architecture, annoncer : les sections arc42 impactées ; les ADR à créer ou à
remplacer ; les diagrammes à mettre à jour ; les hypothèses et questions ouvertes ; les incohérences
entre code et documentation. Si la mise à jour n'est pas faite dans le même changement, le dire.

## Checklist avant commit

- [ ] Sections arc42 impactées mises à jour, en-tête `Version / LastUpdate / But` à jour
- [ ] Diagrammes Mermaid valides, noms identiques entre sections
- [ ] ADR créé si un critère est rempli ; ancien ADR passé à `Remplacée`, jamais supprimé
- [ ] Index `09-decisions.md` cohérent avec le contenu de `adr/`
- [ ] Aucun lien mort, aucun secret, aucun chemin absolu local
- [ ] `python tools/validate.py` et `python tools/generate_index.py --check` passent
