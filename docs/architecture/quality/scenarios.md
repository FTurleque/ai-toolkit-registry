# Scénarios qualité

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Détailler chaque scénario qualité avec ses sept attributs et son propriétaire.

Les seuils reprennent les codes de sortie documentés dans [tools/README.md](../../../tools/README.md).
Aucune mesure de durée n'est consignée : un seuil de durée serait inventé.

## QS-01

| Attribut | Valeur |
| --- | --- |
| **Titre** | Un artefact mal rangé est refusé |
| **Type** | Usage |
| **Qualité** | Cohérence vérifiable |
| **Stimulus** | Une pull request contient un artefact dont `kind` ne correspond pas au dossier de premier niveau, ou dont `name` diffère du nom du dossier |
| **Environnement** | Job `validate` de la CI, ou `python tools/validate.py` en local |
| **Réponse attendue** | Le validateur signale l'artefact et le champ en cause |
| **Mesure** | Code de sortie du validateur |
| **Seuil** | 1 |
| **Méthode de vérification** | `python tools/validate.py` ; `python tools/validate.py --self-test` éprouve le validateur sur des cas construits |
| **Propriétaire** | Mainteneur |
| **État** | Non vérifié pour ce cas précis : la règle est documentée, ce cas n'a pas été rejoué pour cette documentation |
| **Liens** | [§6.2](../arc42/06-vue-execution.md), [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) |

## QS-02

| Attribut | Valeur |
| --- | --- |
| **Titre** | Ajouter un type d'artefact |
| **Type** | Changement |
| **Qualité** | Cohérence vérifiable |
| **Stimulus** | Claude Code introduit un mécanisme de plus |
| **Environnement** | Dépôt validé, sans erreur |
| **Réponse attendue** | Le type est ajouté en suivant les six étapes de la section 4.6, sans toucher au reste |
| **Mesure** | Étapes accomplies : énumération `kind`, `KINDS`, `KIND_LABEL` et `KIND_ORDER`, dossier et gabarit, tableaux de documentation, contrôles |
| **Seuil** | Six étapes sur six |
| **Méthode de vérification** | `python tools/validate.py --self-test` puis `python tools/validate.py` ; relecture de PR |
| **Propriétaire** | Mainteneur |
| **État** | Non vérifié : la procédure n'a pas été rejouée pour cette documentation |
| **Liens** | [§4.6](../arc42/04-strategie-solution.md), [ARCH-001](../adr/ARCH-001-storage-by-mechanism.md) |

## QS-03

| Attribut | Valeur |
| --- | --- |
| **Titre** | Le journal d'un hook est inaccessible |
| **Type** | Défaillance |
| **Qualité** | Sûreté des artefacts exécutants |
| **Stimulus** | Le hook `skill-usage-log` est invoqué avec une entrée qui n'est pas du JSON, ou son fichier journal ne peut pas être lu ou écrit |
| **Environnement** | Session Claude Code avec le hook branché sur `PreToolUse` pour l'outil `Skill` |
| **Réponse attendue** | Une trace sur stderr ; rien sur stdout ; le skill s'exécute |
| **Mesure** | Code de sortie du hook |
| **Seuil** | 0 |
| **Méthode de vérification** | `python hooks/skill-usage-log/log_skill_usage.py --self-test` ; essai avec une entrée qui n'est pas du JSON |
| **Propriétaire** | Mainteneur |
| **État** | Vérifié pour l'auto-test et l'entrée non JSON. Non vérifié pour un fichier journal non inscriptible |
| **Liens** | [§8.6](../arc42/08-concepts-transverses.md), [README du hook](../../../hooks/skill-usage-log/README.md) |

## QS-04

| Attribut | Valeur |
| --- | --- |
| **Titre** | Un chemin absolu local est commité |
| **Type** | Usage |
| **Qualité** | Portabilité et hygiène |
| **Stimulus** | Un fichier texte contient un chemin de poste (`C:\Users\<nom>\`, `/home/<nom>/`, `/Users/<nom>/`) |
| **Environnement** | Job `validate` de la CI, ou validation locale |
| **Réponse attendue** | Une **erreur** de validation, pas un avertissement |
| **Mesure** | Code de sortie du validateur |
| **Seuil** | 1 |
| **Méthode de vérification** | `python tools/validate.py` |
| **Propriétaire** | Mainteneur |
| **État** | Non vérifié pour ce cas précis |
| **Liens** | [§8.2](../arc42/08-concepts-transverses.md), [docs/developer/conventions.md](../../developer/conventions.md) |

## QS-05

| Attribut | Valeur |
| --- | --- |
| **Titre** | Renommer un artefact publié |
| **Type** | Changement |
| **Qualité** | Fidélité des promesses |
| **Stimulus** | Le mainteneur renomme un artefact déjà publié |
| **Environnement** | Artefact installé chez des consommateurs |
| **Réponse attendue** | Dossier et `name` renommés ; ancien identifiant dans `replaces` ; entrée de changelog ; version majeure si l'installation casse |
| **Mesure** | Éléments présents dans la pull request |
| **Seuil** | Quatre éléments sur quatre |
| **Méthode de vérification** | Relecture de PR ; le validateur ne contrôle que l'égalité entre `name` et dossier |
| **Propriétaire** | Mainteneur |
| **État** | Non vérifiable automatiquement |
| **Liens** | [docs/developer/conventions.md](../../developer/conventions.md), section « Identifiants stables » |

## QS-06

| Attribut | Valeur |
| --- | --- |
| **Titre** | Une coche de surface est fausse |
| **Type** | Défaillance |
| **Qualité** | Fidélité des promesses |
| **Stimulus** | Un artefact est coché pour une surface sur laquelle il ne fonctionne pas, par exemple une skill qui appelle un script déclarée `claude-ai` |
| **Environnement** | Matrice de [docs/user/surfaces.md](../../user/surfaces.md) |
| **Réponse attendue** | Détection à la relecture de PR |
| **Mesure** | Aucune : aucun outil ne vérifie qu'une surface a été essayée |
| **Seuil** | À définir |
| **Méthode de vérification** | Relecture de PR |
| **Propriétaire** | Mainteneur |
| **État** | Non vérifiable automatiquement |
| **Liens** | [GEN-001](../adr/GEN-001-claude-only-declared-surfaces.md), [R-01](../risks/register.md) |
