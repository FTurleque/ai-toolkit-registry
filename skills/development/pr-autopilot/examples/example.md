# Exemple : livrer un lot de travail sur un dépôt protégé

Cas réel d'un dépôt applicatif (serveur, IHM, client desktop) dont `main` exige sept contrôles de
CI par une règle de dépôt, avec la fusion automatique de GitHub désactivée.

## Demande

> Réalise le sprint 2 de l'audit. Livre en un ou plusieurs lots : pousse la branche et ouvre la PR
> une fois vérifiée.

## Déroulé attendu avec le skill

1. **Livraison.** Les contrôles locaux de la CI passent (tests du client, de l'IHM, scripts,
   contrôle documentaire, suite serveur) ; quatre commits sur la branche du worktree ; la PR est
   ouverte avec ce qui a été vérifié et ce qui reste à l'utilisateur.
2. **Correction.**
   - SonarCloud signale quatre nouveaux problèmes : trois proviennent de types trop larges sur une
     frontière, un d'une variable inutilisée. Ils sont corrigés, poussés, et le rapport suivant n'en
     compte plus aucun.
   - Le job E2E échoue : le journal montre `HTTP Status: 429` de Maven Central au téléchargement d'un
     BOM, cause de toutes les erreurs suivantes. Panne passagère : le code ne change pas, le job est
     relancé une fois l'exécution terminée.
   - La branche par défaut avance pendant la CI (`BEHIND`) : `main` est fusionnée dans la branche,
     les contrôles locaux touchés sont rejoués, la CI repart.
3. **Fusion.** `allow_auto_merge` est à faux : le skill demande une fois l'accord d'activer la
   fusion automatique et la suppression des branches fusionnées. Méthode retenue : commit de fusion,
   celle des dernières PR. GitHub fusionne dès que les sept contrôles sont verts. Une tentative de
   fusion directe pendant que la CI tournait aurait été refusée par la règle de `main`, et `--admin`
   n'est pas une option.
4. **Ménage.** PR à l'état `MERGED`, tête locale égale au dernier commit de la PR, aucune
   modification en cours : branche distante supprimée par GitHub, branche par défaut locale avancée,
   commandes de suppression du worktree de la session données à l'utilisateur, session laissée
   ouverte.
5. **Compte rendu.** Lien de la PR, commit de fusion, corrections faites, et reste à faire de
   l'utilisateur (réglages de publication, première étiquette de version).

## Ce que le skill évite

- Fusionner en contournant la protection pendant que la CI tourne.
- Ajouter une exclusion SonarCloud pour faire disparaître un signalement.
- Modifier le code pour « corriger » une erreur 429 d'un registre de paquets.
- Supprimer une branche qui porte encore un commit non fusionné.
