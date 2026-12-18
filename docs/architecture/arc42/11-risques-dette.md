# 11. Risques et dette technique

> **Version** : 1.0.0  
> **LastUpdate** : 2026-12-18  
> **But** : Recenser et prioriser les risques d'architecture et la dette technique assumée.

Registre détaillé : [`risks/register.md`](../risks/register.md).

> Les cotes de probabilité et d'impact sont des **hypothèses du rédacteur**, à valider par le
> mainteneur. L'exposition sert au tri.

## 11.1 Risques

| ID | Risque | Probabilité | Impact | Exposition | Mitigation | Propriétaire | Date cible |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R-01 | Une coche de surface déclarée est fausse ; aucun outil ne la vérifie | Moyenne | Élevé | Élevée | Relecture de PR ; dire dans le README de l'artefact ce qui a été vérifié | Mainteneur | Non déterminé |
| R-02 | `SKILL.md` et `metadata.yaml` divergent sur un champ que le validateur ne compare pas | Faible | Moyen | Faible | Le validateur compare six champs ; relecture pour le reste | Mainteneur | Non déterminé |
| R-03 | Un secret hors des formats reconnus est commité | Faible | Élevé | Moyenne | Relecture ; secrets lus depuis l'environnement | Mainteneur | Non déterminé |
| R-04 | L'ordre des objectifs qualité n'est pas celui du mainteneur | Moyenne | Faible | Faible | Le mainteneur arbitre la section 1.4 | Mainteneur | Non déterminé |
| R-05 | Aucune règle Archgate : les ADR ne sont pas appliqués par un outil ; un `archgate check` vert ne prouve rien | Élevée | Moyen | Élevée | Contrôles de `tools/validate.py` ; `adr-check` et `adr-audit` ; décider d'ajouter des règles | Mainteneur | Non déterminé |
| R-06 | GEN-002 et GEN-003 restent « Proposée » : le périmètre du registre et son registre d'ADR ne sont pas arbitrés | Moyenne | Moyen | Moyenne | Acceptation ou remplacement par le mainteneur | Mainteneur | Non déterminé |
| R-07 | Un seul mainteneur, sans relecture croisée ; la CI n'est peut-être pas bloquante | Moyenne | Moyen | Moyenne | Vérifier la protection de branche ; documenter le résultat | Mainteneur | Non déterminé |
| R-08 | La forme `args` avec `~` de `hooks/skill-usage-log/settings.hooks.json` n'a pas été essayée | Moyenne | Faible | Faible | La forme `command` est vérifiée ; le README dit quoi faire si `~` n'est pas développé | Mainteneur | Non déterminé |
| R-09 | La sortie condensée du hook `rtk` masque un détail utile ; 15 tests de filtres échouent sous Windows avec RTK 1.4.0 | Moyenne | Faible | Faible | `rtk proxy <cmd>` pour une sortie brute ; échecs limités aux fins de ligne | Mainteneur | Non déterminé |
| R-10 | Les diagrammes `C4*` de Mermaid sont expérimentaux : leur rendu n'est pas constaté dans GitHub | Moyenne | Faible | Faible | Constater le rendu au premier affichage | Mainteneur | Non déterminé |

## 11.2 Dette technique

| ID | Dette | Origine | Coût de portage | Coût de remboursement | Propriétaire | Date cible |
| --- | --- | --- | --- | --- | --- | --- |
| D-01 | `mcp/jetbrains-ide` est en statut `draft` : avertissement permanent du validateur | Statut assumé de l'artefact | Un avertissement à chaque validation | Faire passer l'artefact à `experimental` ou le retirer | Mainteneur | Non déterminé |
| D-02 | `hooks/rtk/examples/example.md` est un relevé fait avec RTK 0.49.0 ; le README est vérifié avec la 1.4.0 | Mise à jour de RTK | Exemple potentiellement différent de la sortie actuelle | Rejouer la commande et recopier la sortie | Mainteneur | Non déterminé |
| D-03 | ARCH-001, ARCH-002 et GEN-001 ne consignent pas les alternatives étudiées | Règles reprises telles quelles en ADR | Question ouverte dans chaque ADR | Interroger le mainteneur et compléter, ou accepter l'absence | Mainteneur | Non déterminé |

> **Exposition** = probabilité × impact. Un risque sans propriétaire n'est pas géré ; ici le
> propriétaire est le mainteneur unique.

### Traçabilité

| Élément | Preuve | Hypothèse | Question ouverte | Risque |
| --- | --- | --- | --- | --- |
| R-01 à R-03 | Sections « Risks » et « Manual Enforcement » des ADR, [tools/README.md](../../../tools/README.md) | Cotes du rédacteur | — | — |
| R-08, R-09 | [hooks/skill-usage-log](../../../hooks/skill-usage-log/README.md), [hooks/rtk](../../../hooks/rtk/README.md) | — | — | — |
| D-01 | Avertissement de `python tools/validate.py` | — | — | — |
