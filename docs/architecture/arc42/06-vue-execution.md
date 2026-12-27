# 6. Vue d'exécution

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-27  
> **But** : Montrer comment les blocs collaborent dans le temps : ajout d'un artefact, rejet par la validation, installation d'une skill.

> Les noms d'éléments sont identiques à ceux de la [section 5](05-vue-blocs.md). Le registre n'a pas
> de processus qui tourne : les scénarios décrivent des chaînes de travail.

## 6.1 Scénario nominal — ajouter un artefact

**Déclencheur** : le mainteneur veut ajouter un artefact.  
**Préconditions** : le type est choisi avec la règle de rangement ([section 4.1](04-strategie-solution.md)).  
**Résultat attendu** : un artefact validé, indexé, versionné dans `CHANGELOG.md`, proposé en pull request.

```mermaid
sequenceDiagram
    autonumber
    actor mainteneur as «Person» Mainteneur
    participant gabarits as «Container» Gabarits
    participant artefacts as «Container» Artefacts
    participant outillage as «Container» Outillage
    participant index as «Container» Index
    participant ci as «Container» Pipeline CI

    mainteneur->>gabarits: Copie le gabarit du type choisi
    mainteneur->>artefacts: Place la copie dans le dossier du type, renseigne métadonnées et README
    mainteneur->>outillage: python tools/validate.py
    outillage-->>mainteneur: Aucun problème, ou liste d'erreurs et d'avertissements
    mainteneur->>outillage: python tools/generate_index.py
    outillage->>index: Réécrit INDEX.md
    mainteneur->>artefacts: Met à jour CHANGELOG.md et la matrice docs/user/surfaces.md
    mainteneur->>ci: Ouvre une pull request
    ci->>outillage: Rejoue les contrôles
    outillage-->>ci: Code de sortie
    ci-->>mainteneur: Statut du job validate
```

Source : [README.md](../../../README.md), section « Ajouter un artefact », et
[docs/developer/contributing.md](../../developer/contributing.md).

## 6.2 Scénario d'erreur — un artefact ne respecte pas le schéma ou le rangement

**Déclencheur de l'erreur** : le champ `name` diffère du nom du dossier, ou `kind` ne correspond
pas au dossier de premier niveau, ou un champ inconnu apparaît.  
**Détection** : `tools/validate.py`, en local ou en CI.  
**Propagation** : le code de sortie vaut 1 ; le job `validate` de la CI échoue.  
**Effet visible** : message par artefact, avec le champ en cause. Que l'échec bloque la fusion dépend
de la protection de branche : **Non déterminé**.  
**Journalisation** : la sortie du validateur, ou `--json` pour une sortie machine.  
**Reprise possible** : corriger la cause. Ne jamais modifier le validateur pour faire passer
l'artefact ([.claude/CLAUDE.md](../../../.claude/CLAUDE.md)).

```mermaid
sequenceDiagram
    autonumber
    actor mainteneur as «Person» Mainteneur
    participant artefacts as «Container» Artefacts
    participant outillage as «Container» Outillage
    participant ci as «Container» Pipeline CI

    mainteneur->>ci: Pousse un artefact dont le name diffère du dossier
    ci->>outillage: python tools/validate.py
    outillage->>artefacts: Lit les métadonnées
    artefacts-->>outillage: name différent du nom du dossier
    outillage-->>ci: Erreur, code de sortie 1
    ci-->>mainteneur: Job validate en échec, champ en cause indiqué
    mainteneur->>artefacts: Corrige le name ou le nom du dossier
    mainteneur->>ci: Pousse la correction
```

## 6.3 Scénario d'exploitation — installer une skill

**Contexte** : un consommateur veut une skill du registre dans `~/.claude/skills/`.  
**Séquence** : copie avec `tools/install_skill.py install`, puis contrôle avec `check`.  
**Point de non-retour** : aucun ; `uninstall` retire la copie.  
**Vérification de bonne fin** : `check` sort avec le code 1 si la copie diffère du dépôt.

```mermaid
sequenceDiagram
    autonumber
    actor consommateur as «Person» Consommateur
    participant outillage as «Container» Outillage
    participant artefacts as «Container» Artefacts

    consommateur->>outillage: python tools/install_skill.py install <nom>
    outillage->>artefacts: Lit le dossier de la skill
    outillage-->>consommateur: Copie dans ~/.claude/skills/<nom>
    consommateur->>outillage: python tools/install_skill.py check <nom>
    outillage-->>consommateur: Code 0 si la copie est identique, code 1 sinon
```

Après une modification de la skill dans le dépôt, la même commande `install` met la copie à jour
([tools/README.md](../../../tools/README.md)).

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| 6.1 | [README.md](../../../README.md), [docs/developer/contributing.md](../../developer/contributing.md) | — | — | — |
| 6.2 | [tools/README.md](../../../tools/README.md), [validate.yml](../../../.github/workflows/validate.yml) | — | La protection de branche impose-t-elle le job `validate` ? | [R-07](../risks/register.md) |
| 6.3 | [tools/README.md](../../../tools/README.md) | — | — | — |
