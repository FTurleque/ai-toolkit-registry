# Commandes de PR Autopilot

Commandes de référence pour chaque étape du skill, avec la GitHub CLI (`gh`) et git. `<owner>/<repo>`
se lit par `gh repo view --json nameWithOwner -q .nameWithOwner`, `<n>` est le numéro de la PR,
`<defaut>` la branche par défaut (`gh repo view --json defaultBranchRef -q .defaultBranchRef.name`).

## Sommaire

1. [Préconditions](#préconditions)
2. [Ouvrir la PR](#ouvrir-la-pr) et [attendre la CI en terminal](#attendre-la-ci-en-terminal)
3. [Lire un échec de CI](#lire-un-échec-de-ci)
4. [Relancer un job en panne passagère](#relancer-un-job-en-panne-passagère)
5. [Mettre la branche à jour](#mettre-la-branche-à-jour)
6. [Méthode de fusion du dépôt](#méthode-de-fusion-du-dépôt)
7. [Contrôles obligatoires et fusion automatique](#contrôles-obligatoires-et-fusion-automatique)
8. [Fusionner](#fusionner)
9. [PR dans l'ordre](#pr-dans-lordre)
10. [Ménage après la fusion](#ménage-après-la-fusion)

## Préconditions

```bash
gh auth status
git remote get-url origin          # doit viser github.com
gh pr list --head "$(git branch --show-current)" --state open --json number,url
```

## Ouvrir la PR

```bash
git push -u origin HEAD
gh pr create --base <defaut> --title "<titre>" --body-file <fichier-du-corps>
gh pr create --base <defaut> --draft ...          # PR suivante d'une série ordonnée, toujours vers <defaut>
```

## Attendre la CI en terminal

```bash
gh pr checks <n> --watch --fail-fast   # une seule fois, en arrière-plan : rend la main au premier échec ou au vert
```

Pas dans l'application de bureau Claude, qui interdit cette attente et prévient elle-même des
échecs.

Écrire le corps dans un fichier temporaire évite les problèmes de guillemets et de retours à la
ligne du shell.

## Lire un échec de CI

```bash
gh pr checks <n>                                   # contrôles et liens des jobs
gh run view <run-id> --log-failed                  # exécution terminée
gh api repos/<owner>/<repo>/actions/jobs/<job-id>/logs   # job fini, exécution encore en cours
gh run view <run-id> --json jobs -q '.jobs[] | "\(.name) | \(.conclusion) | " + ([.steps[] | select(.conclusion=="failure") | .name] | join(","))'
```

L'identifiant du job est le dernier segment de son lien (`.../job/<job-id>`). Cherche dans le
journal les lignes `##[error]`, `ERROR`, `FAIL`, `✘`, puis remonte jusqu'à la première cause : la
dernière erreur n'est souvent qu'une conséquence (exemple : un `HTTP 429` au téléchargement d'un
BOM Maven produit des dizaines d'erreurs « version is missing »).

## Relancer un job en panne passagère

```bash
gh run view <run-id> --json status -q .status      # doit valoir completed
gh run rerun <run-id> --failed
```

GitHub refuse la relance tant que l'exécution n'est pas terminée. Si une relance est déjà en cours
(« This workflow is already running »), quelqu'un l'a lancée : ne la doublonne pas.

## Mettre la branche à jour

```bash
gh pr view <n> --json mergeStateStatus -q .mergeStateStatus   # BEHIND : en retard sur la base
git fetch origin && git merge origin/<defaut>                 # ou : gh pr update-branch <n>
```

La fusion locale permet de rejouer les contrôles avant de pousser ; `gh pr update-branch` fait la
même fusion côté GitHub. La fusion automatique déjà activée reste active après la mise à jour.

## Méthode de fusion du dépôt

```bash
gh api repos/<owner>/<repo> -q '{allow_merge_commit,allow_squash_merge,allow_rebase_merge}'
gh pr list --state merged --limit 5 --json number,mergeCommit -q '.[].mergeCommit.oid'
gh api repos/<owner>/<repo>/commits/<oid> -q '.parents | length'   # 2 : commit de fusion
```

Un commit de fusion a deux parents. Un seul parent et un message qui reprend le titre de la PR
suivi de `(#<n>)` : squash. Un seul parent et le message d'origine du dernier commit : rebase.

## Contrôles obligatoires et fusion automatique

```bash
# Contrôles exigés sur la branche par défaut (règles de dépôt et protection classique confondues)
gh api repos/<owner>/<repo>/rules/branches/<defaut> -q '[.[] | .type]'
gh api repos/<owner>/<repo>/branches/<defaut>/protection/required_status_checks -q '.contexts'

# Réglages du dépôt
gh api repos/<owner>/<repo> -q '{allow_auto_merge,delete_branch_on_merge}'
```

La branche exige la CI si la première commande contient `required_status_checks`, ou si la seconde
renvoie une liste non vide (une erreur 404 signifie : aucune protection classique).

Activation, seulement après l'accord explicite de l'utilisateur (réglage du dépôt, droits
d'administration requis) :

```bash
gh api -X PATCH repos/<owner>/<repo> -F allow_auto_merge=true -F delete_branch_on_merge=true
```

Exiger les contrôles de la CI sur la branche par défaut, après accord explicite : créer une règle de
dépôt (Settings → Rules → Rulesets → New branch ruleset, cible la branche par défaut, règle
« Require status checks to pass » avec les noms des jobs de la CI tels qu'ils apparaissent dans
`gh pr checks`). Le faire dans l'interface de GitHub montre à l'utilisateur ce qu'il active.

## Fusionner

```bash
gh pr view <n> --json state,isDraft,reviewDecision,mergeStateStatus,headRefOid
gh pr merge <n> --auto --merge      # ou --squash, --rebase : méthode du dépôt
gh pr merge <n> --merge --match-head-commit <headRefOid>   # fusion directe, CI constatée verte
```

`--auto` sur un dépôt sans contrôle obligatoire fusionne immédiatement : vérifier les contrôles
obligatoires avant. Ne jamais ajouter `--admin`, qui contourne la protection de la branche.

Dans l'application de bureau Claude, l'outil `mcp__ccd_pr__set_auto_merge` (paramètres `url`,
`enabled: true`, `merge_method`) remplace `gh pr merge --auto` ; il échoue avec « Auto merge is not
allowed for this repository » tant que `allow_auto_merge` est à faux.

## PR dans l'ordre

```bash
gh pr edit <n> --base <defaut>      # re-cibler une PR qui visait la branche précédente
gh pr ready <n>                     # sortir du brouillon quand vient son tour
gh pr list --base <branche> --state open --json number   # PR qui prennent cette branche pour base
```

## Ménage après la fusion

```bash
gh pr view <n> --json state,headRefName,headRefOid,mergeCommit
git fetch --prune origin
git status --porcelain --untracked-files=no            # vide : aucun fichier suivi modifié
git status --porcelain                                  # les « ?? » restants bloquent git worktree remove
git rev-parse <branche>                                 # doit égaler headRefOid de la PR
git ls-remote --heads origin <branche>                  # vide : déjà supprimée par GitHub
git push origin --delete <branche>                      # sinon
git switch <defaut> && git merge --ff-only origin/<defaut>
git fetch origin <defaut>:<defaut>                      # depuis un worktree où <defaut> n'est pas extraite
git worktree list                                       # repérer le worktree de la branche
git worktree remove <chemin-du-worktree>                # refuse s'il reste des modifications
git branch -D <branche>                                 # seulement après la vérification des têtes
```

`git branch -d` refuse une branche fusionnée par squash ou rebase : `-D` est correct une fois la
tête locale vérifiée égale au dernier commit de la PR, et seulement dans ce cas.
