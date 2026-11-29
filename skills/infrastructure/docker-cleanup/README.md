# Docker Cleanup

> Récupère l'espace disque de Docker Desktop sous Windows : volumes orphelins sans valeur supprimés
> après accord, puis VHDX compacté.

## Ce que c'est

Un skill qui guide Claude pour libérer l'espace que Docker Desktop (backend WSL 2) garde sur le
disque Windows. Il s'appuie sur un script PowerShell,
[`resources/docker-cleanup.ps1`](resources/docker-cleanup.ps1), qui fait trois choses :

- **un rapport en lecture seule** : taille du VHDX, occupation Docker, et chaque volume orphelin
  classé FAIBLE, MOYEN ou ÉLEVÉ, avec la raison (volume vide, base Postgres détectée, cache…) ;
- **la suppression de volumes désignés par leur nom**, après revérification qu'aucun conteneur ne
  les utilise ; un volume MOYEN ou ÉLEVÉ est conservé sauf avec `-AllowNonLowRisk` ;
- **le compactage du VHDX** : `fstrim`, arrêt de Docker et de WSL, `Optimize-VHD` ou `diskpart` sous
  élévation UAC, redémarrage de Docker, mesure avant/après.

## Ce que ça change

Sans le skill, la réponse habituelle est `docker system prune -a --volumes`, qui supprime aussi les
bases de données de projets Compose arrêtés, puis un compactage qui ne gagne rien faute de `fstrim`.
Avec le skill, Claude montre d'abord ce qui est en jeu, ne propose que les volumes sans risque, et
n'arrête Docker qu'avec votre accord.

## Installation

```bash
python tools/install_skill.py install docker-cleanup
```

Le skill est copié dans `~/.claude/skills/docker-cleanup/`. Il se déclenche sur des
demandes comme « Docker prend 100 Go sur mon disque C », « compacte le vhdx de Docker » ou
« supprime les volumes orphelins sans risque ».

Prérequis : Windows 10/11, Docker Desktop avec le backend WSL 2, Windows PowerShell 5.1, et les
droits administrateur pour le compactage (une fenêtre UAC s'ouvre).

Utilisation directe du script, sans Claude :

```powershell
./resources/docker-cleanup.ps1 -Action Report
./resources/docker-cleanup.ps1 -Action RemoveVolumes -Volumes "vol-a,vol-b"
./resources/docker-cleanup.ps1 -Action Compact
```

## Limites

- Windows et Docker Desktop WSL 2 seulement : ni Linux natif, ni macOS, ni backend Hyper-V.
- Le compactage arrête tous les conteneurs et toutes les distributions WSL.
- Le classement des volumes est une heuristique (fichiers marqueurs, nom, âge). Il penche vers la
  prudence : un volume illisible ou au nom de base de données n'est jamais FAIBLE.
- Le contenu des volumes est lu à un emplacement interne de Docker Desktop ; s'il change, tous les
  volumes non vides passent en MOYEN ou ÉLEVÉ.
- Statut `experimental` : rapport et suppression vérifiés sur un poste réel ; le compactage n'a pas
  encore été exécuté de bout en bout avec ce script.

## Contenu

| Fichier | Rôle |
|---------|------|
| `SKILL.md` | processus, grille de risque, contraintes |
| `resources/docker-cleanup.ps1` | rapport, suppression, compactage |
| `examples/example.md` | rapport réel commenté |
