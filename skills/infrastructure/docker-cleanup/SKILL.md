---
kind: skill
name: docker-cleanup
displayName: Docker Cleanup
description: >-
  Récupère l'espace disque de Docker Desktop sous Windows (backend WSL 2) — rapport en lecture
  seule, suppression des seuls volumes orphelins à risque faible après accord, puis compactage du
  VHDX (docker_data.vhdx). À utiliser dès qu'il est question de Docker qui prend trop de place, d'un
  disque C plein à cause de Docker, d'un fichier vhdx qui grossit sans jamais rétrécir, de volumes
  orphelins ou dangling, de docker system prune, ou de libérer de l'espace Docker, même sans les
  mots VHDX ou compactage. Ne supprime jamais un volume à risque moyen ou élevé sans demande
  nominative.
version: 0.1.0
status: experimental
category: infrastructure
tags:
  - docker
  - docker-desktop
  - wsl2
  - vhdx
  - disk-space
  - volumes
  - windows
compatibility:
  - claude-code
requires:
  - Windows 10/11
  - Docker Desktop (backend WSL 2)
  - PowerShell 5.1+
  - droits administrateur (élévation UAC) pour le compactage
authors:
  - Fabrice Turleque
license: MIT
---

# Objectif

Rendre à Windows l'espace que Docker Desktop occupe sans en avoir besoin, sans jamais perdre une
donnée que l'utilisateur voulait garder. Deux leviers, dans cet ordre :

1. **Libérer de l'espace dans Docker** : supprimer les volumes orphelins dont la perte ne coûte rien.
2. **Rendre cet espace à Windows** : compacter le VHDX, qui grossit tout seul mais ne rétrécit jamais.

L'ordre compte : compacter avant de libérer ne rend presque rien, car le VHDX est déjà rempli de
données vivantes.

# Pourquoi c'est délicat

- Un volume « orphelin » (dangling) n'est référencé par aucun conteneur, même arrêté. Cela ne veut
  pas dire qu'il est inutile : `docker compose down` laisse les volumes nommés en place exprès, pour
  que la base de données survive au prochain `up`. Supprimer un volume Postgres orphelin, c'est
  souvent supprimer la seule copie d'une base.
- Docker Desktop range tout dans un disque virtuel, `docker_data.vhdx` (ou `ext4.vhdx` pour les
  installations anciennes). Le disque de données est monté **sans `discard`** dans la distribution
  `docker-desktop` : sans `fstrim` préalable, les blocs libérés ne sont pas rendus au VHDX et le
  compactage ne gagne presque rien. Le script le fait.
- Le compactage impose d'arrêter Docker Desktop **et toute la VM WSL** (`wsl --shutdown`) : tous les
  conteneurs s'arrêtent, toutes les distributions WSL aussi (Ubuntu comprise).

# Outil

Tout passe par [`resources/docker-cleanup.ps1`](resources/docker-cleanup.ps1), placé dans le
dossier de ce skill. Le lancer avec Windows PowerShell 5.1 par son chemin complet (il n'est pas
toujours dans le `PATH` d'une session `pwsh`) :

```powershell
$ps = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
& $ps -NoProfile -ExecutionPolicy Bypass -File <skill-dir>/resources/docker-cleanup.ps1 -Action Report -Json
```

| Action | Effet | Modifie quelque chose |
|--------|-------|-----------------------|
| `Report` (`-Json` pour une sortie exploitable) | taille du VHDX, occupation Docker (`docker system df`), volumes orphelins classés par risque avec la raison | non |
| `RemoveVolumes -Volumes "a,b"` | pour chaque nom : revérifie qu'aucun conteneur ne l'utilise et recalcule son risque, puis `docker volume rm` sans `--force` ; un volume MOYEN ou ÉLEVÉ est conservé sauf avec `-AllowNonLowRisk` | oui, seulement les noms passés |
| `Compact` | `fstrim`, arrêt de Docker Desktop, `wsl --shutdown`, compactage (`Optimize-VHD` si le module Hyper-V existe, sinon `diskpart`) sous élévation UAC, mesure avant/après, redémarrage de Docker | oui |

Le classement lit le contenu de chaque volume en lecture seule depuis la distribution
`docker-desktop` (taille réelle, fichiers marqueurs de bases de données). Si cette lecture échoue,
le risque est relevé d'un cran au lieu d'être deviné.

# Grille de risque

Le script applique ces règles dans l'ordre ; la première qui s'applique l'emporte.

| Ordre | Condition | Risque | Pourquoi |
|------:|-----------|--------|----------|
| 1 | contenu illisible | MOYEN (anonyme) / ÉLEVÉ (nommé) | on ne supprime pas ce qu'on n'a pas pu regarder |
| 2 | volume vide | FAIBLE | rien à perdre |
| 3 | marqueur de base trouvé (`PG_VERSION`, `ibdata1`, `WiredTiger`, `dump.rdb`, `raft_state.json`, `.minio.sys`, `*.sqlite`, `*.db`) | ÉLEVÉ | données probablement uniques |
| 4 | volume nommé dont le nom contient `prod`, `backup`, `bak`, `secret`, `cert`, `key` | ÉLEVÉ | le nom annonce de la valeur |
| 5 | volume nommé au nom de base (`postgres`, `pg`, `mysql`, `mongo`, `redis`, `qdrant`, `db`…) sans marqueur | ÉLEVÉ | disposition inconnue, prudence |
| 6 | anonyme créé il y a moins de 24 h | MOYEN | peut appartenir à un conteneur sur le point d'être recréé |
| 7 | anonyme, sans marqueur | FAIBLE | créé par un `VOLUME` d'image, typiquement du cache |
| 8 | nom comportant le segment `cache`, `tmp` ou `temp` | FAIBLE | régénérable |
| 9 | modèles (dossier `manifests`, type Ollama) | MOYEN | re-téléchargeables, mais lourds et longs à récupérer |
| 10 | tout autre volume nommé | MOYEN | données applicatives possibles |

Un volume anonyme qui contient une base (règle 3) reste ÉLEVÉ : c'est ce qui arrive quand on lance
`docker run postgres` sans volume nommé, ou avec des tests d'intégration. Ces volumes sont souvent
jetables, mais seul l'utilisateur le sait. Signale le motif (« 14 volumes anonymes Postgres créés
le même jour, probablement des exécutions de tests ») sans les ajouter à la suppression.

# Processus

## 1. Vérifier le terrain

Windows, Docker Desktop démarré, backend WSL 2 (`docker info` répond, la distribution
`docker-desktop` existe dans `wsl -l -v`). Hors de ce cadre (Linux natif, macOS, backend Hyper-V,
conteneurs Windows), dis-le et arrête-toi : le script ne s'y applique pas.

## 2. Faire le rapport

Lance `-Action Report -Json`, puis présente :

- la taille du VHDX, l'occupation Docker et l'estimation de gain d'un compactage immédiat ;
- le tableau `docker system df` (colonne `Reclaimable`) ;
- les volumes orphelins regroupés par risque, avec taille et raison.

Lis le rapport avant de conclure : une estimation de gain faible veut dire que le VHDX est plein de
données vivantes, et qu'il faut d'abord libérer de l'espace pour que le compactage serve à quelque
chose.

## 3. Supprimer les volumes à risque faible

Propose la liste FAIBLE et demande une confirmation explicite (outil de question si disponible).
Sur accord, lance `-Action RemoveVolumes` avec **les noms exacts** de cette liste, jamais un motif ni
`docker volume prune`, qui supprimerait d'autres volumes que ceux validés.

- **MOYEN** : montre-les à part avec leur raison. Ne les supprime que si l'utilisateur les désigne,
  par leur nom ou par un choix explicite dans une liste ; ajoute alors `-AllowNonLowRisk`, sans quoi
  le script les conserve.
- **ÉLEVÉ** : ne les propose pas. Si l'utilisateur en demande la suppression nommément, propose
  d'abord une sauvegarde, puis supprime avec `-AllowNonLowRisk` :

  ```powershell
  docker run --rm -v <volume>:/v:ro -v "${PWD}:/backup" busybox tar czf /backup/<volume>.tgz -C /v .
  ```

## 4. Signaler les autres leviers

Les volumes ne sont souvent qu'une petite part de l'espace récupérable. Si la colonne `Reclaimable`
le justifie, propose — sans les lancer d'office — et explique le risque de chacun :

| Commande | Risque | Ce qu'on perd |
|----------|--------|---------------|
| `docker builder prune` | FAIBLE | le cache de build, reconstruit au prochain build |
| `docker image prune` | FAIBLE | les images sans tag (`<none>`) |
| `docker image prune -a` | MOYEN | toutes les images sans conteneur : il faudra les re-télécharger |

N'utilise pas `docker system prune --volumes`, ni « Clean / Purge data » de Docker Desktop : ils
suppriment sans distinction de risque.

## 5. Compacter le VHDX

Avant de lancer, annonce les effets et obtiens un accord explicite :

- tous les conteneurs en cours s'arrêtent, et toutes les distributions WSL avec eux ;
- une fenêtre UAC demande les droits administrateur ;
- l'opération dure de quelques secondes à plusieurs minutes selon la taille du disque.

Lance `-Action Compact` en arrière-plan (elle dépasse souvent deux minutes), puis lis le journal,
dont le chemin est `$env:TEMP\docker-cleanup-compact.log` par défaut. Si l'UAC est refusée ou que le
VHDX reste verrouillé, le disque n'a pas été modifié et le script redémarre Docker (code de sortie non nul) : rapporte-le
tel quel.

## 6. Rendre compte

Termine par le format ci-dessous, avec les chiffres mesurés et non estimés.

# Format de sortie

```markdown
## Espace Docker récupéré

| Étape | Avant | Après | Gain |
|-------|------:|------:|-----:|
| Volumes supprimés (n) | … | … | … |
| Compactage du VHDX | … | … | … |

**Volumes supprimés** : liste.
**Volumes conservés** : n MOYEN, n ÉLEVÉ — les plus lourds, avec la raison.
**Leviers restants** : ce qui reste récupérable et à quel risque.
**Non fait** : ce qui a été refusé, ou a échoué, et pourquoi.
```

# Contraintes

- Rien n'est supprimé ni arrêté sans accord explicite donné dans la conversation, pour cette
  exécution. Un accord pour les volumes ne vaut pas accord pour le compactage, et inversement.
- Supprime par nom exact, jamais par filtre. Pas de `--force`. N'ajoute `-AllowNonLowRisk` que pour
  des volumes que l'utilisateur a lui-même désignés.
- Ne touche jamais aux fichiers du VHDX autrement que par le script : ni copie, ni déplacement, ni
  redimensionnement.
- Ne relance pas le compactage en boucle s'il ne gagne rien : explique pourquoi (données vivantes,
  `fstrim` impossible) et propose les leviers de l'étape 4.

# Critères de validation

- [ ] Le rapport a été produit et présenté avant toute action.
- [ ] Chaque suppression correspond à un nom validé par l'utilisateur.
- [ ] Aucun volume ÉLEVÉ supprimé sans demande nominative et sans proposition de sauvegarde.
- [ ] Le compactage n'a été lancé qu'après annonce de ses effets et accord.
- [ ] Le compte rendu donne des tailles mesurées avant et après.

# Exemples

Voir [`examples/example.md`](examples/example.md) : rapport réel d'un poste avec 40 volumes orphelins.

# Limites

- Windows et Docker Desktop avec backend WSL 2 uniquement.
- La lecture du contenu des volumes repose sur l'emplacement interne
  `/mnt/docker-desktop-disk/data/docker/volumes` de Docker Desktop ; s'il change, le classement
  devient conservateur (MOYEN ou ÉLEVÉ) au lieu de faux.
- Les marqueurs de bases de données sont une heuristique : une application qui stocke ses données
  dans des fichiers ordinaires sera classée MOYEN, pas ÉLEVÉ.
- L'estimation de gain du rapport compare la taille du VHDX à `docker system df`, qui ne compte pas
  tout (métadonnées, journaux) : elle donne un ordre de grandeur.
- `docker desktop stop` / `start` existent depuis Docker Desktop 4.37 ; avant, le script ferme le
  processus de Docker Desktop sans arrêt gracieux, et le relance par son exécutable.
