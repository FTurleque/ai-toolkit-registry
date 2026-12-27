# PR Autopilot

> Une implémentation terminée va jusqu'à `main` sans qu'on le demande : pull request ouverte, CI
> corrigée, fusion automatique quand tout est vert, branches supprimées.

## Ce que c'est

Un skill qui prend le relais à la fin d'une implémentation dans un dépôt GitHub. Il enchaîne :

- **la livraison** : branche, contrôles locaux de la CI, commit, push, pull request décrite (pourquoi,
  quoi, vérifications, reste à faire) ;
- **la correction** : à chaque échec de CI ou commentaire de revue, lecture du journal, distinction
  entre défaut du code (corrigé à la source) et panne passagère (job relancé), sans jamais affaiblir
  un test ni contourner un contrôle ;
- **la fusion** : méthode du dépôt (commit de fusion, squash ou rebase), fusion automatique de
  GitHub une fois les contrôles obligatoires passés, une PR à la fois quand plusieurs dépendent
  l'une de l'autre ;
- **le ménage** : branche distante, worktree et branche locale supprimés, seulement quand la
  branche ne porte plus rien de non fusionné.

Les commandes de chaque étape sont dans [resources/commandes.md](resources/commandes.md).

## Ce que ça change

Sans le skill, chaque étape attend une phrase : « pousse », « ouvre la PR », « corrige la CI »,
« fusionne quand c'est vert », « supprime la branche ». Avec le skill, une implémentation déclarée
finie suit tout le chemin ; l'utilisateur n'est sollicité que pour ce qui lui revient : activer une
fois par dépôt la fusion automatique ou l'exigence de la CI, une revue humaine obligatoire, un
échec que trois tentatives n'ont pas résolu.

Garde-fou important : sur un dépôt dont la branche par défaut n'exige aucun contrôle, la fusion
automatique de GitHub fusionne immédiatement, CI verte ou non. Le skill le vérifie et propose
d'exiger la CI avant de s'en remettre à GitHub.

## Installation

```bash
python tools/install_skill.py install pr-autopilot
python tools/install_skill.py check pr-autopilot
```

La copie va dans `~/.claude/skills/pr-autopilot/` et sert à tous les projets ouverts avec Claude
Code, y compris depuis l'onglet Code de l'application de bureau. Voir
[docs/user/install.md](../../../docs/user/install.md) pour les autres surfaces.

## Usage

Le déclenchement est automatique à la fin d'une implémentation (« c'est fini », « livre »,
« pousse », « ouvre la PR », « merge quand c'est vert »), ou sur une CI rouge d'une PR ouverte.
Exemple réel : [examples/example.md](examples/example.md).

Dans l'application de bureau Claude, le skill s'appuie sur le suivi des PR de l'application
(Auto-fix) pour être prévenu des échecs, et sur son outil de fusion automatique.

## Limites

- **GitHub seulement**, avec la GitHub CLI authentifiée ; ni GitLab, ni Bitbucket.
- **Réglages du dépôt** : activer la fusion automatique, la suppression des branches fusionnées ou
  l'exigence de la CI demande l'accord de l'utilisateur et des droits d'administration. Sans eux, le
  skill fusionne lui-même au moment où il constate la CI verte, ce qui suppose d'être relancé à ce
  moment si l'environnement ne le prévient pas des réussites.
- **Pas de surveillance en boucle** : le skill ne sonde pas la CI à intervalles ; il compte sur les
  événements de l'environnement ou sur la fusion automatique de GitHub.
- **Revue humaine obligatoire** : le skill ne fusionne pas à la place d'un relecteur exigé.
- **Worktree de la session en cours** : il ne le supprime pas ; la commande est donnée à
  l'utilisateur, à lancer quand le travail est clos.
- **Sessions** : le skill n'en archive aucune et coupe l'archivage automatique à la fermeture d'une
  PR.
- **Statut `experimental`** : enchaînement exercé sur un dépôt réel (voir l'exemple) avant d'être
  écrit en skill ; le skill lui-même n'a pas encore livré une PR de bout en bout.
