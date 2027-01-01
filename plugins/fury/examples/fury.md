# Fiche FURY

Ce que les agents d’une campagne doivent savoir de ce dépôt et que ses consignes ne disent pas déjà.
Une page au plus : renvoyer vers la règle ou le skill, sans le recopier.

## Contrôles par zone

| Zone | Contrôle ciblé, lancé par l’agent | Durée |
|---|---|---|
| `serveur/**` | `./mvnw -pl serveur test` | 4 min |
| `docs/**` | `python scripts/check_docs.py` | 10 s |

Suite complète, lancée par le pilote : `./mvnw verify`, 25 min.
Seulement dans la CI : parcours E2E, analyse SonarCloud.

## Relecteurs par zone

Chercher le relecteur de chaque fichier touché : la première ligne qui correspond l’emporte. Réunir les
noms obtenus. Au-delà de deux, garder ceux des lignes les plus hautes.

| Fichiers touchés | Relecteur |
|---|---|
| `**/db/migration/**` | `relecteur-donnees` |
| `serveur/**/securite/**` | `relecteur-securite` et `relecteur-serveur` |
| `serveur/**` | `relecteur-serveur` |
| autres | `fury:reviewer` |

## Ressources Docker

| Besoin | Démarrer | Arrêter et tout retirer |
|---|---|---|
| Base de test | `scripts/base-test.sh` | `scripts/base-test.sh --stop`, volume compris |

Si la ressource existe déjà, ne pas lancer le script : il peut détruire celle d’une autre session.

## Sécurité

Relecteur des changes sensibles : `relecteur-securite`. Sans ligne, `fury:security`.
Frontières de confiance : les entrées HTTP et les fichiers importés.

## Release

| Étape | Commande |
|---|---|
| Construire | `scripts/paquet.ps1`, sortie dans `target/dist/` |
| Essayer dans le Bac à sable | `scripts/essai-release.ps1`, réseau coupé |
| Publier | workflow `release.yml` sur `main`, après accord |

## Skills du projet

| Travail | Skill |
|---|---|
| Migration de base | `migration-flyway` |

## Commandes qui demandent une confirmation

| Règle ou hook | Commandes à éviter | Pour lire |
|---|---|---|
| `Bash(git tag*)` | `git tag`, même pour lister | `git for-each-ref refs/tags` |

## Pièges connus

- Un seul build Maven à la fois : deux builds simultanés dépassent la mémoire du poste.
