# Exemple : poste avec 40 volumes orphelins

Rapport réel, Docker Desktop 4.99 sur WSL 2, Windows 10 Pro (module Hyper-V absent : le compactage
passera par `diskpart`).

## Demande

```text
Docker me prend plus de 100 Go. Récupère de la place : compacte le vhdx et supprime les volumes
orphelins qui ne risquent rien.
```

## Rapport (`-Action Report`)

```text
VHDX           : %LOCALAPPDATA%\Docker\wsl\disk\docker_data.vhdx
Taille VHDX    : 108,35 Go   occupé par Docker : 107,79 Go   gain du compactage (estimation) : 2,54 Go

Type          Size    Reclaimable
Images        76.32GB 44.24GB (57%)
Containers    51.61MB 50.16MB (97%)
Local Volumes 26.5GB  15.48GB (58%)
Build Cache   4.923GB 3.953GB

Risk   Count Size
FAIBLE     2 8 Ko
MOYEN      7 10,42 Go
ELEVE     31 3,83 Go
```

Extrait des volumes :

| Risque | Taille | Volume | Raison |
|--------|-------:|--------|--------|
| FAIBLE | 4 Ko | `search-app_searxng-cache` | vide |
| FAIBLE | 4 Ko | `chat-app_app-data` | vide |
| MOYEN | 4,62 Go | `assistant-app_ollama_data` | modèles re-téléchargeables mais volumineux |
| MOYEN | 376 Mo | `crawler-data` | volume nommé : données applicatives possibles |
| ÉLEVÉ | 2,40 Go | `35127221…` (anonyme) | base de données détectée : postgres |
| ÉLEVÉ | 73 Mo | `assistant-app_postgres-data` | base de données détectée : postgres |
| ÉLEVÉ | 20 Ko | `assistant-app_qdrant_data` | base de données détectée : qdrant |

## Ce que Claude en tire

- **Volumes FAIBLE** : deux volumes vides, 8 Ko. Ils sont supprimés sur accord, mais le gain est
  nul : ce poste ne se libère pas par les volumes sans risque.
- **Volumes MOYEN** : deux volumes Ollama de 4,6 et 4,3 Go issus de deux versions du même projet
  (`ollama_data` et `ollama-data`). Claude les signale comme doublon probable et laisse
  l'utilisateur choisir.
- **Volumes ÉLEVÉ** : quatorze volumes anonymes Postgres créés en série le même jour, signe
  d'exécutions de tests. Claude le dit, sans les ajouter à la suppression.
- **Compactage** : l'estimation (2,5 Go) montre que le VHDX est plein de données vivantes. Le vrai
  levier est ailleurs : 44 Go d'images sans conteneur et 4 Go de cache de build. Claude propose
  `docker builder prune` (FAIBLE) et `docker image prune -a` (MOYEN) avant de compacter, sans les
  lancer d'office.

## Suppression (`-Action RemoveVolumes`)

Vérifiée avec des volumes de test : un volume libre est supprimé, un volume attaché à un conteneur
arrêté est conservé, un nom inexistant est signalé.

```text
Name                      Status
cleanup-test-free   supprime
cleanup-test-used   conserve : utilise par 1 conteneur(s)
cleanup-test-absent absent
```
