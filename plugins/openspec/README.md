# OpenSpec

Les skills du flux [OpenSpec](https://github.com/Fission-AI/OpenSpec) installés **une fois pour
tous les projets** du poste, au lieu d'une copie dans le `.claude/` de chaque dépôt.

Version des skills livrés : **OpenSpec 2.2.0**.

---

## Ce que c'est, exactement

Un plugin qui ne livre que des skills. Rien ne s'exécute sans être appelé : pas de hook, pas de
serveur MCP.

| Fichier | Ce que c'est | Qui le déclenche |
|---|---|---|
| `skills/openspec/` | le point d'entrée : aiguille vers le bon skill, dit où en est un changement | vous, ou Claude quand on parle d'OpenSpec sans nommer d'étape |
| `skills/openspec-*/` | un skill par étape du flux : `explore`, `propose`, `new-change`, `continue-change`, `ff-change`, `update-change`, `apply-change`, `verify-change`, `sync-specs`, `archive-change`, `bulk-archive-change`, `onboard` | vous, avec `/openspec:<skill>`, ou Claude quand la demande s'y prête |
| `resources/sync-skills.mjs` | régénère `skills/` depuis la CLI OpenSpec installée | le mainteneur, à chaque nouvelle version d'OpenSpec |
| `LICENSE-OpenSpec` | licence MIT du texte des skills, propriété de Fission AI | — |

Le texte des skills n'est pas écrit ici : il est produit par la CLI OpenSpec, exactement comme le
fait `openspec init --scope global`. Le plugin n'en est que le moyen de distribution.

---

## Pourquoi un plugin plutôt que des skills par dépôt

`openspec init` copie par défaut les skills et les commandes `/opsx:*` dans chaque dépôt. Avec
plusieurs dépôts sur un même poste, cela donne :

- des copies à des versions différentes d'un dépôt à l'autre, chacune à remettre à jour ;
- des doublons dans la liste des skills dès qu'une copie globale existe aussi ;
- des centaines de lignes versionnées dans chaque dépôt sans rapport avec son code.

Le plugin donne une seule copie, mise à jour par `claude plugin update`.

---

## Installation

Prérequis : la CLI OpenSpec, que les skills appellent (`openspec status`, `openspec instructions`…).

```bash
npm install -g @fission-ai/openspec@latest
openspec --version        # 2.2.0 ou plus

claude plugin marketplace add FTurleque/ai-toolkit-registry
claude plugin install openspec@ai-toolkit-registry
claude plugin list
```

Puis, dans chaque dépôt qui portait ses propres copies, les retirer pour éviter les doublons :

```bash
git rm -r .claude/skills/openspec-* .claude/commands/opsx
```

Le dossier `openspec/` du dépôt (specs, changements, `config.yaml`, schémas) reste en place : il
appartient au projet. Seuls les skills et commandes générés partent.

### Cohabitation avec la CLI

- **Ne pas lancer `openspec init --scope global`** : la CLI écrirait une seconde copie des mêmes
  skills dans `~/.agents/skills` et `~/.claude/skills`, en doublon du plugin.
- **`openspec update` dans un dépôt sans copies** demande, en mode interactif, s'il faut installer
  les skills pour le poste : répondre **non**, le plugin les fournit déjà.
- Un dépôt qui veut garder ses copies (`skillsScope: project` dans `openspec/config.yaml`) le peut :
  ses skills s'ajoutent alors à ceux du plugin, sous des noms différents.

---

## Usage

Les skills d'un plugin sont préfixés par le nom du plugin :

```text
/openspec:openspec                 point d'entrée, « où en est ce changement ? »
/openspec:openspec-propose <nom>   proposition complète (proposal, specs, design, tasks)
/openspec:openspec-apply-change    implémenter les tâches
/openspec:openspec-archive-change  archiver un changement terminé
```

Sans commande, il suffit de le demander : « propose un changement OpenSpec pour… », « archive ce
changement ».

Les commandes `/opsx:*` ne sont pas livrées : depuis OpenSpec 2.0, une installation globale
n'installe que les skills, invocables directement.

---

## Mettre à jour vers une nouvelle version d'OpenSpec

```bash
npm install -g @fission-ai/openspec@latest
node plugins/openspec/resources/sync-skills.mjs          # réécrit skills/
node plugins/openspec/resources/sync-skills.mjs --check  # sortie 1 si skills/ n'est pas à jour
```

Le script lit le texte des skills dans le paquet npm installé, cherché dans les dossiers globaux de npm sans lancer de programme (`OPENSPEC_PACKAGE_DIR` le désigne explicitement), sans accès réseau, ajoute les
nouveaux, réécrit les modifiés et supprime ceux que la version ne livre plus. Relancé deux fois, il
ne change rien. Ensuite : mettre à jour la version d'OpenSpec citée en tête de ce README, la
version du plugin dans `plugin.json` et `metadata.yaml`, et le `CHANGELOG.md`.

---

## Garde-fous

- Aucun hook : le plugin n'agit que lorsqu'un skill est appelé.
- Les skills déclarent `allowed-tools: Bash(openspec:*)` : ils lancent la CLI OpenSpec sans
  demander d'autorisation à chaque appel, et rien d'autre.
- Le skill `openspec-propose` s'arrête après les artefacts de planification et n'écrit pas de code
  dans la même réponse ; l'implémentation passe par `openspec-apply-change`.

---

## Limites

- **Dépend d'une API interne d'OpenSpec.** `sync-skills.mjs` importe `dist/core/skill-installer.js`
  du paquet npm, qui n'est pas une API publique : une version future peut la déplacer. Le script
  échoue alors bruyamment ; il faudra l'adapter.
- **Une seule version pour tous les projets.** Un dépôt resté sur une ancienne CLI reçoit des skills
  plus récents que sa CLI ; mettre la CLI à jour en même temps que le plugin.
- **Noms préfixés.** `/openspec-propose` devient `/openspec:openspec-propose`. Les skills se citent
  entre eux par leur nom court ; Claude fait le lien, mais un renvoi écrit « lancez
  `/openspec-apply-change` » ne correspond pas mot pour mot au nom affiché.
- **Workflows non filtrés.** Le plugin livre les douze workflows et le point d'entrée, quel que soit
  le profil choisi par `openspec config profile` : ce profil ne s'applique qu'aux copies écrites
  par la CLI.

---

## Vérifications effectuées

| Vérification | Résultat |
|---|---|
| `sync-skills.mjs` contre la CLI 2.2.0 | 13 skills écrits, `--check` passe, une seconde exécution ne change rien |
| `claude plugin validate --strict` | passe, marketplace comprise |
| Chargement avec `claude -p --plugin-dir` | les 13 skills apparaissent sous `openspec:*` |
| Surfaces | Claude Code seulement : les plugins n'existent que là |
