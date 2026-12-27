# 8. Concepts transverses

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Documenter les mécanismes qui traversent tous les blocs et qu'aucune section structurelle ne porte seule.

Chaque concept suit le même format : **Décision** · **Implémentation** · **Limite connue** · **ADR**.
Un concept non applicable est marqué `Non applicable` avec sa justification.

## 8.1 Identité et accès

Non applicable : le registre n'authentifie personne et n'expose aucun service. L'accès au dépôt est
celui de GitHub.

## 8.2 Sécurité

- **Décision** : un artefact ne porte ni secret, ni chemin de poste, ni code dont l'effet n'est pas
  documenté ; aucun artefact ne neutralise un contrôle de qualité ou de sécurité.
- **Implémentation** : `tools/validate.py` refuse les chemins absolus locaux (erreur) et les
  secrets au format reconnaissable (clés AWS, jetons GitHub et Slack, JWT, clés privées) ; la CI
  s'exécute avec `permissions: contents: read` et ses actions sont épinglées par empreinte de commit
  ([validate.yml](../../../.github/workflows/validate.yml)) ; un hook décrit ses effets de bord et ses
  garde-fous dans son `README.md`.
- **Limite connue** : la détection ne couvre que les formats connus ; un mot de passe quelconque dans
  une chaîne de connexion passe les motifs ([docs/developer/conventions.md](../../developer/conventions.md)).
- **ADR** : aucun.

## 8.3 Données

- **Décision** : un jeu de métadonnées commun à tous les types, fermé, avec une seule source par
  artefact ; l'index est dérivé.
- **Implémentation** : `schemas/artifact.schema.json` ; `metadata.yaml` ou front matter ; `INDEX.md`
  généré par `tools/generate_index.py`.
- **Limite connue** : une skill porte les mêmes valeurs dans `SKILL.md` et `metadata.yaml`
  (redondance assumée) ; le validateur ne compare que les champs communs.
- **ADR** : [ARCH-002](../adr/ARCH-002-single-metadata-schema.md).

## 8.4 Interfaces et versionnement

- **Décision** : chaque artefact porte sa version SemVer ; le dépôt est versionné dans
  `CHANGELOG.md` (Keep a Changelog). Un renommage publié renseigne `replaces`, passe au changelog
  et, s'il casse l'installation, passe en version majeure.
- **Implémentation** : champ `version` du schéma ; [CHANGELOG.md](../../../CHANGELOG.md) ;
  statut `draft`, `experimental`, `stable` ou `deprecated` : une promesse faite au lecteur.
- **Limite connue** : « toute modification d'un artefact publié incrémente sa version » n'est pas
  vérifié automatiquement.
- **ADR** : aucun.

## 8.5 Erreurs

- **Décision** : le validateur distingue erreur (code de sortie 1) et avertissement ; `--strict`
  transforme les avertissements en erreurs.
- **Implémentation** : `tools/validate.py` (`--json` pour la CI).
- **Limite connue** : un avertissement connu subsiste : `mcp/jetbrains-ide` est en statut `draft`
  ([D-01](../risks/register.md)).
- **ADR** : aucun.

## 8.6 Résilience

- **Décision** : un hook de mesure ne bloque jamais la session.
- **Implémentation** : `hooks/skill-usage-log/log_skill_usage.py` attrape les erreurs de lecture et
  d'écriture, laisse une trace sur stderr et sort avec le code 0.
- **Limite connue** : cette garantie est documentée pour ce hook ; les autres hooks du registre la
  décrivent chacun dans leur `README.md`. Non déterminé pour un hook non relu.
- **ADR** : aucun.

## 8.7 Configuration

- **Décision** : `.claude/` ne contient que la configuration versionnée de Claude Code pour ce
  dépôt (`CLAUDE.md`, `settings.json`, `supervisor.config.json`, `rules/`) ; rien de généré n'y
  atterrit. Les rapports du superviseur vont dans `docs/project/rapport-supervisor/`, ignoré par Git.
- **Implémentation** : [.claude/CLAUDE.md](../../../.claude/CLAUDE.md), [.gitignore](../../../.gitignore).
- **Limite connue** : les rapports du superviseur dépendent du répertoire de travail des commandes.
- **ADR** : [GEN-002](../adr/GEN-002-transversal-artifacts-only.md) délimite ce qui est la
  configuration « de ce dépôt ».

## 8.8 Observabilité

- **Décision** : l'usage réel des skills se mesure hors du registre, par le hook `skill-usage-log` ou
  par la télémétrie OpenTelemetry de Claude Code.
- **Implémentation** : [hooks/skill-usage-log](../../../hooks/skill-usage-log/README.md) ;
  [guide de mesure](../../user/mesure-usage-skills.md).
- **Limite connue** : le hook ne voit que les appels du modèle, pas les `/nom` tapés. La télémétrie
  OpenTelemetry les distingue, au prix de données plus larges.
- **ADR** : aucun.

## 8.9 Persistance

Git est l'unique stockage. Aucune base de données, aucun cache. Les copies installées dans
`~/.claude/` sont des dérivés : `tools/install_skill.py check` les compare au dépôt.

## 8.10 Messaging

Non applicable : aucun échange asynchrone.

## 8.11 Performance

Non déterminé : aucune mesure de durée de la validation ou de la CI n'est consignée.

## 8.12 Concurrence

Non applicable : l'outillage est séquentiel et sans état partagé. Les modifications concurrentes
se résolvent par Git.

## 8.13 Tests

- **Décision** : la CI rejoue les contrôles du dépôt à chaque pull request et à chaque push sur
  `main` et `develop`.
- **Implémentation** : [validate.yml](../../../.github/workflows/validate.yml) exécute, dans l'ordre :
  l'auto-test du validateur ; la validation du registre ; le contrôle de `INDEX.md` ; l'auto-test de
  l'installateur de skills ; les tests des skills de sous-modules (dépôts temporaires) ; l'auto-test
  du contrôle Mermaid de `generate-uml-diagrams` ; les tests de caractérisation du superviseur de
  code ; l'auto-test de chaque moteur `supervisor.py` livré.
- **Limite connue** : la commande `claude plugin validate . --strict`, citée dans
  [.claude/CLAUDE.md](../../../.claude/CLAUDE.md), ne figure pas dans ce workflow. **Aucun ADR n'a de
  règle Archgate exécutable** : `archgate check` vert (`total: 0`) ne prouve rien ici
  ([R-05](../risks/register.md)).
- **ADR** : aucun.

## 8.14 Déploiement et rollback

Voir [section 7.5](07-vue-deploiement.md).

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| 8.2, 8.3, 8.5 | [tools/README.md](../../../tools/README.md), [docs/developer/conventions.md](../../developer/conventions.md) | — | — | [R-03](../risks/register.md) |
| 8.6 | [hooks/skill-usage-log](../../../hooks/skill-usage-log/README.md), scénario [QS-03](../quality/scenarios.md#qs-03) | — | Les autres hooks tiennent-ils la même garantie ? | — |
| 8.11 | — | — | Durée de la CI : Non déterminé | — |
| 8.13 | [validate.yml](../../../.github/workflows/validate.yml) | — | Faut-il ajouter `claude plugin validate` à la CI ? | [R-05](../risks/register.md) |
