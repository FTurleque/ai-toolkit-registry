# Changelog

Toutes les modifications notables de ce dépôt sont documentées dans ce fichier.

Le format est basé sur [Keep a Changelog](https://keepachangelog.com/fr/1.0.0/),
et ce projet respecte le [Versionnement Sémantique](https://semver.org/lang/fr/).

---

## [Non publié]

### Modifié — `docs/` rangé par lecteur

La documentation du registre suit l'arborescence du skill `setup-app-documentation` : `docs/user/` (installation, surfaces, sous-modules, mesure d'usage), `docs/developer/` (contribution, conventions), `docs/architecture/`, `docs/project/` (feuille de route, études). `docs/README.md` oriente, et `docs/project/README.md` donne la correspondance des anciens chemins.

La règle `.claude/rules/documentation.md` garde ce rangement. Le superviseur écrit ses rapports dans `docs/project/rapport-supervisor/`, ignoré par Git. `tools/validate.py` lit la matrice des surfaces dans `docs/user/surfaces.md`.

### Modifié — `setup-app-documentation` 1.1.0, une feuille de route au même format partout

Le skill fixe l'emplacement et le format de la feuille de route : `docs/project/governance/ROADMAP.md`, dix parties, dont les améliorations envisagées et les idées de fonctionnalités à la fin, un détail par étape (pourquoi, fait, reste, terminée quand), replié quand l'étape est livrée, six états. Les règles sont dans `resources/roadmap.md`, le gabarit dans `resources/templates/roadmap.md`.

`resources/roadmap-page/` réunit les feuilles de route de plusieurs applications dans une page HTML : un onglet par application, étapes livrées repliées, schéma des dépendances.

Le registre a sa propre feuille de route : `docs/project/governance/ROADMAP.md`.

L'arborescence cible admet `project/sprints/`, `project/history/`, `developer/specifications/` et un `README.md` d'index dans `docs/architecture/adr/`.

`check_docs.py` avertit d'une feuille de route absente, en double ou hors format. Un `README.md` dans le registre d'ADR n'est plus une erreur.

### Corrigé — FURY 0.8.1, message d'entrée invalide du Bac à sable

`sandbox.ps1` écrit ses messages d'entrée invalide dans le flux de sortie, ce que demande l'analyse SonarCloud.

### Ajouté — FURY 0.8.0, documentation, sécurité, releases et actions de l'utilisateur

Deux agents : `fury:documenter` met la documentation au niveau de chaque change avant sa relecture, puis vérifie toute la campagne ; `fury:security` relit les changes sensibles et le diff entier avant le push. Trois commandes : `/fury:actions` fait faire à l'utilisateur, une par une, ce qui reste à sa charge ; `/fury:release` essaie le paquet dans le Bac à sable Windows avant de le publier, puis le paquet publié ; `/fury:security` audite l'application.

Le ménage suit chaque pull request fusionnée. En fin de campagne, le cache de build inutilisé est purgé et le disque Docker compacté quand rien d'autre ne tourne. Une campagne se relance seule après une limite d'usage.

Moteur : `plan` refuse, sur un plan non approuvé, plus de douze changes ou un change de plus de quinze tâches ouvertes sans `indivisible`. Une campagne approuvée se reprend sans modification.

### Corrigé — FURY 0.7.1, ressources Docker libérées

Chaque agent retire les conteneurs, volumes, réseaux et images d'essai qu'il a créés, même après un échec. Celles dont l'agent choisit le nom portent le préfixe `fury-<dépôt>-<campagne>-` : le pilote le cherche après chaque change et en fin de campagne. L'accord sur le plan couvre ce retrait. La préparation inscrit dans la fiche du dépôt comment arrêter chaque ressource sans rien laisser.

Aucun `prune`. Une ressource déjà présente, ou dont l'origine n'est pas prouvée, est signalée et reste en place. Une campagne approuvée avec une version antérieure garde les limites de son accord.

### Modifié — FURY 0.7.0, relecture obligatoire et fiche par dépôt

Chaque change est relu par un agent autre que son auteur avant son intégration : le relecteur du projet qui connaît les fichiers touchés, sinon `fury:reviewer`. `fury:reviewer` lit les diffs, vérifie la preuve de chaque scénario et classe ses constats par gravité. `fury:developer` charge les skills du projet, relit son propre diff et rend un rapport au format fixe.

Une fiche `docs/project/fury.md`, créée par la préparation dans chaque dépôt, donne aux agents les contrôles et les relecteurs par zone, les commandes qui demandent une confirmation et les pièges connus.

La préparation relève toutes les règles `ask` et `deny` qui arrêteraient une commande, lecture comprise, et les ADR qui en citent un autre modifié par la campagne. Une réponse aux questions du compte rendu vaut accord pour l'appliquer et la livrer.

Moteur : `accept` exige `--reviewer <agent>`, et le tableau de suivi gagne une colonne « Relecteur ». Une campagne commencée avec la 0.6 se reprend sans modifier son manifeste.

### Modifié — FURY 0.6.1, accord écrit avant l'application des ADR

La préparation écrit l'accord dans le manifeste, avec la liste `authorized_files` des ADR qu'il permet de modifier, puis applique ces ADR. Un hook de dépôt peut lire cette liste et ne demander qu'une confirmation, celle de l'accord. Le README décrit les conditions que ce hook doit vérifier. À la reprise d'une campagne, le pilote applique d'abord les ADR acceptés qui manquent sur la branche.

Moteur : `plan` contrôle et affiche `authorized_files`, champ facultatif. Une campagne commencée avec la 0.6.0 se reprend sans modification.

### Modifié — FURY 0.6.0, une seule pull request par campagne

Une campagne tient sur une branche locale, reçoit un commit par change, archivage OpenSpec compris, puis finit par un push et une pull request, quel que soit le nombre de sprints. La CI tourne une fois, plus une fois par série de corrections. Les changes de sprints différents se développent en même temps dès que leurs dépendances et leurs verrous le permettent.

La préparation mesure les hypothèses chiffrées des changes, relève les consignes périmées et les confirmations que les hooks demanderont. Le pilote ne pose plus de question en cours de campagne, dit ce qui tourne avant chaque attente, cherche les secrets apparents avant chaque commit et réserve la suite complète de contrôles aux fins de sprint et à la livraison.

Moteur : `deliver <manifeste>` porte sur la campagne entière, `resume` rend le nom de worktree de chaque change prêt, un change déjà proposé garde sa place et ses verrous, et un tableau inchangé n'est pas réécrit. `parallel_sprints` et le champ `sprints` de `resume` disparaissent. Un change intégré puis annulé se retire avec `--suspend`. Un manifeste de la 0.5 est refusé : ses changes restants se reprennent dans une nouvelle campagne.

### Modifié — FURY 0.5.0, une pull request par sprint et préalables à la préparation

Un sprint donne un push et une seule pull request, et une seule pull request de la campagne est ouverte à la fois : les sprints indépendants se développent toujours en même temps, en commits locaux, mais chacun passe la CI une fois, sur la branche par défaut à jour. Les corrections hors plan (défauts constatés, documentation devenue inexacte) partent dans la pull request du sprint ; les campagnes de suites (`follow_up_of`) et les pull requests de clôture disparaissent.

La préparation confronte chaque change aux ADR acceptés et rédige les ADR nécessaires. Leur acceptation, les entrées à ajouter dans `.env` et les commandes réservées à l'utilisateur font partie du bloc de questions, et sont soldées avant le départ.

Le pilote active l'auto-correction et la fusion automatique sur chaque pull request de sa session, met à jour la branche par défaut locale après chaque fusion, supprime aussi les branches distantes et archive à la fin les sessions liées terminées, jamais la sienne.

Moteur : `--suspend` écarte un change pour toute la campagne, avec ceux qui en dépendent (`left_out`, état « Écarté » dans le tableau), et son sprint se livre sans lui. Une campagne commencée avec la 0.4 se reprend sans modification.

### Corrigé — FURY 0.4.1, commandes reconnues par les règles de permission

FURY lance ses commandes Git depuis le worktree au lieu d'utiliser `git -C`, que les règles `git push *` ne reconnaissent ni pour autoriser ni pour interdire. La fusion automatique porte toujours sur un commit précis (`--match-head-commit`), un worktree se supprime sans `rm -rf` et les agents évitent le code en ligne de commande, que certains hooks soumettent à confirmation.

### Modifié — FURY 0.4.0, lots de sprints et suites

`/fury:prepare tous` prend tous les sprints non terminés du dernier audit. Les sprints sans verrou ni dépendance commune se déroulent en même temps, chacun avec son worktree et sa pull request (`parallel_sprints`, 1 par défaut). Un sprint suspendu ne bloque que ceux qui en dépendent.

Les défauts et la documentation inexacte découverts en route sont traités dans un unique sprint de suites, sous l'accord d'origine (`follow_ups`). La fin de campagne met aussi à jour le dossier principal et y retire les copies identiques à la version fusionnée.

Le résultat du moteur change : `to_deliver` est une liste et `sprints` donne le dossier de chaque sprint ouvert. Une campagne commencée avec la 0.3.0 se reprend sans modification.

### Modifié — FURY 0.3.0, auto-correction et fusion automatique

Le pilote active l'auto-correction et la fusion automatique dès l'ouverture de la pull request. La fusion automatique suppose des contrôles obligatoires et `allow_auto_merge` ; sinon, le pilote fusionne quand la CI est verte. `/fury:prepare` relève les règles de permission et les réglages qui arrêteraient la campagne.

### Modifié — FURY 0.2.0, livraison autonome

L'accord donné dans `/fury:prepare` lance la campagne et couvre le développement, les commits, le push, une pull request par sprint, la fusion sur CI verte, l'archivage et le ménage. L'agent `fury:developer` réalise un change dans son worktree. `/fury:pilot` reprend une campagne interrompue.

Le champ `delivery` du manifeste porte cette autorisation. Un manifeste sans ce champ reste limité au travail local : une campagne approuvée avec la 0.1.0 se livre après une nouvelle préparation, sous un nouvel identifiant.

Le manifeste et les tableaux de suivi sont versionnés dans `docs/project/sprints/`. Ni `campaign.json` à la racine ni `docs/sprints/` ne sont lus.

Le moteur gagne l'action `deliver`, retrouve les changes archivés et partage son journal entre les worktrees d'un dépôt. Un suivi commencé dans un worktree avec la 0.1.0 repart d'un journal vide.

### Modifié — FURY, lisibilité

`render` délègue le contrôle du marqueur et l'écriture atomique à `has_marker` et `write_atomically`. Deux variables reçoivent un nom qui dit leur contenu. Le comportement et les tests sont inchangés.

### Ajouté — FURY 0.1.0 expérimental

Planification locale par vagues, préparation groupée, revue en lecture seule et tableau de suivi régénéré depuis SQLite. Aucun accès GitHub ou Docker dans le moteur.

### Ajouté — étude FURY

[Étude d’architecture v0.1](docs/project/research/fury/) et [exemple de suivi de sprint](docs/project/research/fury/SUIVI-exemple.md).
Aucun changement des plugins installables.

### Ajouté — modèles de décision

`adr-policy` 1.2.0 fournit trois modèles gradués et un exemple. `adr-author` 1.1.0 choisit le niveau après le filtre de pertinence. Les registres existants gardent leur format. L'exemple porte l'identifiant fictif `EX-001`, et le README d'`adr-policy` liste les trois modèles.

### Ajouté — documentation d'architecture arc42

`docs/architecture/` : point d'entrée, douze sections arc42 (diagrammes C4 et de séquence en
Mermaid), scénarios qualité, registre des risques et règle `.claude/rules/arc42-architecture.md`. Le
registre d'ADR passe de `.archgate/adrs/` à `docs/architecture/adr/` (`paths.adrs` dans
`.archgate/config.json`) ; l'ADR **GEN-003** (proposée, à accepter par le mainteneur) en consigne la
décision. `docs/architecture.md` est fondu dans les sections 4 et 5 d'arc42 et supprimé ; les liens
qui le citaient pointent sur ces sections.

### Ajouté — guide de mesure d'usage des skills

`docs/mesure-usage-skills.md` : comparaison de `/skill-doctor`, du hook `skill-usage-log` et de la
télémétrie OpenTelemetry, et installation pas à pas d'un collecteur local (téléchargement et
vérification de l'empreinte, configuration, bloc `env`, tâche planifiée Windows, vérification,
confidentialité, retrait).

### Modifié — hook `rtk` 1.0.1 : vérifié avec RTK 1.4.0

Le README rend compte de la vérification sous Windows avec RTK 1.4.0 : la commande du hook
(`rtk hook claude`) est inchangée, et `rtk verify` y signale 15 échecs de filtres liés aux fins de
ligne, sans effet sur le hook. Aucun changement de comportement ; l'exemple reste un relevé de
RTK 0.49.0.

### Ajouté — hook `skill-usage-log` 1.0.0 (expérimental)

Hook `PreToolUse` sur l'outil `Skill` : chaque appel d'un skill par le modèle ajoute une ligne à
`~/.claude/skill-usage/skill-usage.jsonl` (ou au fichier de `SKILL_USAGE_LOG`), sans les arguments
du skill. `python log_skill_usage.py --summary` compte les appels par skill. Un `/nom` tapé n'est
pas journalisé : le journal mesure le déclenchement automatique. Branché aussi dans
`.claude/settings.json` de ce dépôt.

### Retiré — plugin `openspec`

- La CLI OpenSpec installe elle-même ses skills pour tout le poste (`openspec init --scope global`) et les met à jour avec elle (`openspec update`). Le plugin en livrait une seconde copie, à régénérer à la main et restée à la version 2.2.0.
- À faire sur chaque poste : `claude plugin uninstall openspec@ai-toolkit-registry`, puis `openspec init --tools claude --scope global` si les skills n'y sont pas encore.
- Les commandes `/openspec:<id>` n'existent plus : `/openspec-propose`, `/openspec-apply-change`… les remplacent.
- Le skill `code-to-openspec` n'est pas concerné.

### Corrigé — `code-supervisor` 1.5.10 : un long commentaire sur une ligne ralentissait l'extraction des fonctions

- Un commentaire de plusieurs dizaines de milliers de caractères sur une même ligne (en-tête d'un fichier minifié, par exemple), une fois neutralisé, faisait durer un temps quadratique la reconnaissance des classes et des signatures de cette ligne. Mesuré sous Windows : l'extraction de deux bundles minifiés de Vue (175 et 180 Ko) demandait une quarantaine à une soixantaine de secondes, elle en demande 0,02.
- Les fonctions et leurs paramètres sont lus comme en 1.5.9.
- La suite de tests `duration` borne aussi la durée de ces extractions.

### Corrigé — `code-supervisor` 1.5.9 : génériques espacés, annotations SAL et rappels perdus

- Après un nom en `PascalCase` ou qualifié par `::`, un générique écrit avec des blancs (`Map < string, number >`, `std :: map < int, int >`) ou ouvrant sur un nombre négatif (`Range<-1, 1>`) compte de nouveau pour un seul paramètre.
- C et C++ : les annotations SAL `_Xxx_(…)` sont ignorées à la lecture des fonctions. Elles ne sont plus des fonctions qui recouvrent le corps suivant, et une fonction annotée sur la ligne de sa signature est lue sous son nom.
- Un rappel précédé d'une expression régulière à parenthèse échappée (`retry(/\)$/, async () => {`) est de nouveau vu.
- Les constats attribués aux annotations disparaissent ou passent à la fonction réelle ; des constats peuvent apparaître sur les rappels enfin vus.

### Corrigé — `code-supervisor` 1.5.8 : la lecture des paramètres pouvait durer un temps quadratique

- Derrière un `<` écrit sans blancs et resté sans `>` (`i<n`), chaque flèche suivante faisait relire le texte précédent : un appel de 87 Ko portant 8 000 flèches demandait une trentaine de secondes. Il demande désormais quelques centièmes de seconde.
- De nombreux `<` restés sans `>` puis abandonnés (`a<b,` répété avant une `}` ou une `)`) faisaient recopier leurs virgules à chaque niveau : chaque virgule n'est plus déplacée qu'une fois.
- Les fonctions et leurs paramètres sont lus comme en 1.5.7.
- Nouvelle suite de tests `duration`, qui borne la durée de ces lectures.

### Corrigé — `code-supervisor` 1.5.7 : des paramètres étaient tronqués, fusionnés ou perdus

- Le `>` d'une flèche (`=>`, `->`) ne ferme plus rien : dans `a: (x: number) => void, b: number`, les deux paramètres sont lus, en TypeScript, JavaScript, Kotlin, Swift et Rust, fonctions génériques comprises.
- `<-` (canal Go), `<<`, `<=` et une comparaison écrite entre deux blancs n'ouvrent plus de paire. Une fonction Go à paramètre `<-chan` ou `chan<-`, ou Python à valeur par défaut `1 << 20`, n'était pas vue ou perdait tous ses paramètres.
- Rust : l'apostrophe d'une durée de vie (`&'a str`) n'est plus prise pour l'ouverture d'un caractère, qui masquait le code jusqu'à l'apostrophe suivante.
- Un rappel à flèche reste mesuré sous le nom de l'appelé, lu jusqu'à sa flèche. Une comparaison dans un appel (`assertTrue(a >= 0 && b > c,`) n'en fait plus une fonction.
- Des constats nouveaux peuvent apparaître sur du code inchangé dès qu'il est modifié (fonctions et paramètres enfin lus), d'autres disparaissent avec les fonctions inexistantes. En Go et en Rust, un appel contenant `<`, `<=`, `<<` ou `<-` devant une `{` (`if dansBornes(i < n) {`) est désormais lu comme une fonction, comme tout appel de ce genre (voir les limites connues). En Kotlin, une fonction à paramètre fonction dont le corps-expression court sur plusieurs lignes est comptée sur sa seule première ligne, comme tout corps-expression.

### Corrigé — `code-supervisor` 1.5.6 : constantes fléchées, annotations Java, extensions Kotlin et noms réservés

- JavaScript et TypeScript : les fonctions fléchées affectées à une constante ou à une variable (`const doubler = (valeur) => {`), génériques, `async`, curryfiées ou à type annoté comprises. Un type fonction, une parenthèse ou un appel affectés ne sont pas des fonctions.
- Java : une méthode annotée sur la ligne de sa déclaration (`@Override public String toString() {`), lue seulement avec son corps.
- Kotlin : les fonctions d'extension (`fun String.nom(`). Un récepteur de type fonction (`fun ((Int) -> String).nom(`) ne produit plus une fonction nommée `fun`.
- Les fonctions nommées `match`, `and`, `or`, `assert` ou `lambda` sont lues quand leur ligne les déclare ; l'emploi du mot-clé, de l'opérateur ou de l'appel de même nom reste ignoré.
- Ces fonctions sont désormais contrôlées : des constats nouveaux peuvent apparaître sur du code inchangé dès qu'il est modifié.

### Corrigé — `code-supervisor` 1.5.5 : des fonctions réelles n'étaient pas vues

- Go et Swift : les fonctions génériques (`func Plus[T any](`, `func plus<T>(`), `init<S>`, `subscript<I>`, ainsi que les initialiseurs `init?` et `init!`.
- TypeScript : les fonctions et méthodes génériques, dont celles au type de retour conditionnel sur plusieurs lignes ou au type objet.
- Kotlin : une fonction dont l'annotation est sur la ligne de `fun` (`@Test fun f()`).
- Ces fonctions ne sont lues qu'avec leur corps : une signature d'interface, de protocole ou de `.d.ts` reste ignorée.
- Ces fonctions sont désormais contrôlées : des constats nouveaux peuvent apparaître sur du code inchangé dès qu'il est modifié.

### Corrigé — `code-supervisor` 1.5.4 : ni appel ni signature sans corps ne sont des fonctions

- En Go, Kotlin et Swift, un appel que ne suit aucun corps (`return sum(i) / len(i)`) ne devient plus une fonction qui s'étend jusqu'à l'accolade suivante, pas plus qu'un bloc `var (` ou `const (` ou une méthode d'interface en Go. Une déclaration `fun`, `func`, `init` ou `subscript` reste lue quelle que soit la place de son accolade, comme un accesseur à corps-expression (`get() = valeur`).
- En TypeScript, une signature sans corps ni `;` à type de retour (`fermer(): void` dans une interface, surcharge, fichier `.d.ts`) n'est plus lue comme une fonction. Un type de retour écrit sur plusieurs lignes reste suivi de son corps.
- En JavaScript et TypeScript, l'appel qui précède le `:` d'un ternaire en fin de ligne n'est plus une fonction.
- Des constats auparavant attribués à ces fonctions disparaissent.

### Corrigé — `code-supervisor` 1.5.3 : un appel n'est plus pris pour une fonction en JavaScript et TypeScript

- Un appel que ne suit aucun corps (`return sum(items) / items.length`) ne devient plus une fonction qui s'étend sur les instructions suivantes : les mesures de longueur et de complexité et les règles par fonction ne portent plus sur ces fonctions inexistantes.
- Un rappel ouvert entre les parenthèses de l'appel ou dans la même instruction (`useEffect(() => {`, `liste(a).map((b) => {`) reste mesuré sous le nom de l'appelé.
- Des constats auparavant attribués à ces fonctions disparaissent.

### Corrigé — `code-supervisor` 1.5.2 : une expression régulière n'est pas une division

- En JavaScript et TypeScript, `BUG.DIV_ZERO` ne lit une barre comme une division que si elle suit un opérande : `/total/` après `(`, `,`, `=`, `:`, `!` ou `return`, et la balise `</total>`, ne déclenchent plus la règle.

### Corrigé — `code-supervisor` 1.5.1 : deux faux positifs sur JavaScript et TypeScript

- En JavaScript et TypeScript, un guillemet sans fermante sur sa ligne (`/href="([^"]*)"/g`, apostrophe d'un texte JSX) n'ouvre plus de chaîne, et `\/`, `\"`, `\'` hors chaîne n'ouvrent ni commentaire ni chaîne : les fonctions qui suivent sont de nouveau vues, avec leurs vraies bornes. Une valeur d'attribut JSX peut courir sur plusieurs lignes. Une chaîne continuée d'une ligne à l'autre garde ses numéros de ligne.
- La duplication écarte les interfaces et les types objet TypeScript, qui ne portent aucune logique.
- Les fonctions auparavant masquées sont désormais contrôlées : des constats nouveaux peuvent apparaître sur du code inchangé dès qu'il est modifié.

### Sécurité — `code-supervisor` 1.5.0 : le dépôt relu n'est pas une source de confiance

Mise à jour recommandée sans attendre.

- **Périmètre** : le hook ne supervise que le dépôt du projet (`CLAUDE_PROJECT_DIR`) et ses worktrees. Depuis tout autre dépôt, c'est le projet qui est supervisé ; sans `CLAUDE_PROJECT_DIR`, rien ne l'est. Un sous-module ou un dépôt imbriqué n'est plus supervisé comme dépôt à part.
- **Relecteur** : `claude -p` est lancé d'un dossier à part et ne charge du dépôt relu ni réglages, ni hooks, ni permissions, ni serveurs MCP, ni skills, ni `CLAUDE.md`. Il n'a que `Read`, `Grep` et `Glob`, et ne lit que le dépôt relu et son propre dossier, sauf règle `permissions.allow` de l'utilisateur.
- **git** : hooks, `core.fsmonitor`, `diff.external`, pilotes `diff` et `textconv` coupés à chaque appel ; les dépôts imbriqués ne sont pas ouverts. Le commit mémorisé dans le fichier d'état est comparé à l'historique, jamais passé à git.
- **Programmes** : `git` et `claude` sont cherchés dans les seules entrées absolues du `PATH`, jamais dans le dossier courant. Sous Windows, un outil de `external_tools` nommé sans chemin n'est plus pris dans le dépôt relu : écrire `.\outil` pour un script du dépôt.
- **Configuration de projet** : `enabled` et `llm.enabled` coupés par l'utilisateur le restent ; `llm.convention_files` est confiné à la racine supervisée, hors `.git` ; `llm.model` n'accepte qu'un nom de modèle.
- **Liens** : un lien du dépôt qui sort de la racine n'est pas relu, et un lien déposé dans le dossier de rapport n'est pas suivi à l'écriture.
- Tests : suite `security` (rejouée en CI) et suite `isolation` sur option, avec le vrai CLI et sans appel au modèle.

### Modifié — skill `pr-autopilot` 0.2.0 : les sessions restent ouvertes

- Le skill n'archive aucune session sans demande et coupe l'archivage automatique à la fermeture d'une PR quand il le trouve actif : une PR fusionnée ne clôt pas le travail.
- Le compte rendu commence par « Terminé » ou « Pas terminé », avec ce qui reste.
- Le worktree de la session en cours reste en place ; les commandes de suppression sont données à l'utilisateur.

### Ajouté — `openspec` 1.1.0 : les commandes courtes

- Le plugin livre aussi les 12 commandes OpenSpec, enregistrées sous `/openspec:propose`, `/openspec:apply`, `/openspec:archive`…, équivalents des `/opsx:*` qu'écrit `openspec init` dans un projet. Leurs renvois `/opsx:<id>` sont réécrits en `/openspec:<id>`.
- `resources/sync-skills.mjs` devient `resources/sync-openspec.mjs` et régénère `skills/` et `commands/` ; `--check` couvre les deux, et un fichier périmé de l'un ou l'autre est signalé puis supprimé.
- Chargement vérifié avec `claude -p --plugin-dir` : 12 commandes sous `openspec:<id>`, 13 skills sous `openspec:openspec*`.

### Ajouté — plugin `openspec` 1.0.0 (`experimental`)

- Livre les 13 skills du flux OpenSpec 2.2.0 (point d'entrée `openspec` et douze workflows) une fois pour tout le poste, à la place des copies `.claude/skills/openspec-*` et `.claude/commands/opsx/` de chaque dépôt.
- Le texte des skills est produit par la CLI OpenSpec installée : `resources/sync-skills.mjs` le régénère, supprime ce que la version ne livre plus, et `--check` signale tout écart.
- Chargement vérifié avec `claude -p --plugin-dir` ; `claude plugin validate --strict` passe.

### Retiré — copies des skills et commandes OpenSpec du dépôt

- `.claude/skills/openspec-*` et `.claude/commands/opsx/` (six de chaque, d'une version antérieure) : le plugin `openspec` les fournit.

### Ajouté — skill `pr-autopilot` 0.1.0 (`experimental`)

- Mène une implémentation terminée jusqu'à la branche par défaut : pull request décrite, correction de la CI et des remontées de revue (défaut du code corrigé à la source, panne passagère relancée, trois tentatives au plus sur un même échec), fusion automatique quand les contrôles obligatoires passent, ménage de la branche distante, du worktree et de la branche locale.
- Méthode de fusion reprise du dépôt ; PR dépendantes fusionnées une à la fois, les suivantes en brouillon.
- Vérifie que la branche par défaut exige la CI avant d'activer la fusion automatique de GitHub, qui fusionne sinon immédiatement ; activer un réglage du dépôt demande l'accord de l'utilisateur.
- Enchaînement exercé sur un dépôt réel avant d'être écrit ; le skill n'a pas encore livré une PR de bout en bout.

### Corrigé — `code-supervisor` 1.4.1 : échantillon de référence de la duplication déterministe

- La recherche de doublons dans le reste du dépôt parcourt les dossiers et les fichiers dans l'ordre alphabétique. `os.walk` les rend dans l'ordre du système de fichiers (alphabétique sous NTFS, arbitraire sous ext4) : sous la limite `duplication_corpus_files`, l'échantillon retenu, donc les doublons signalés, variait d'une machine à l'autre, et la suite `rules` échouait par intermittence en CI Linux.

### Ajouté — skill `docker-cleanup` 0.1.0 (`experimental`)

- Récupère l'espace disque de Docker Desktop sous Windows (WSL 2) : rapport en lecture seule, suppression des volumes orphelins désignés par leur nom, compactage du VHDX (`fstrim`, `wsl --shutdown`, `Optimize-VHD` ou `diskpart` sous UAC).
- Grille de risque FAIBLE / MOYEN / ÉLEVÉ fondée sur le contenu réel des volumes (marqueurs de bases de données), leur nom et leur âge ; seuls les volumes FAIBLE sont proposés à la suppression.
- Nouvelle catégorie de skills `infrastructure/`, ajoutée à `docs/architecture.md`.
- Rapport et suppression vérifiés sur un poste réel ; compactage pas encore exécuté de bout en bout.

### Ajouté — `code-supervisor` 1.4.0 : accepter un faux positif, avec sa raison

- **`accepted_findings`** : une configuration de projet écarte un constat précis (règle, chemin ou motif, symbole facultatif) en écrivant pourquoi il est faux. Une entrée sans raison n'écarte rien et est signalée sur stderr. Le message du hook et le rapport disent combien de constats sont acceptés, le rapport avec leur raison. Une entrée qui n'écarte plus rien dans un fichier relu devient un constat MINOR `SUP.STALE_ACCEPTANCE` ; une entrée pour un fichier non relu n'est pas jugée. Le seul autre levier, `exclude`, retire un fichier entier de la relecture.

### Ajouté — outillage global du poste : quatre MCP, des règles personnelles, le hook RTK

Repris de la configuration globale du mainteneur (`~/.claude`, `~/.claude.json`, Claude Desktop),
sans chemin local ni secret : les emplacements passent par des variables d'environnement.

- **`mcp/mcp-search-net` 1.0.0** : recherche Web, lecture de pages et catalogue documentaire en
  lecture seule ; livré avec `rules/mcp-search-net.md`, la consigne d'usage jusque-là recopiée dans
  le `CLAUDE.md` global. `claude-code` et `claude-desktop`.
- **`mcp/minos` 1.0.0** et **`mcp/nexus` 1.0.0** : branchement des moteurs d'intelligence de code
  et de contexte. `claude-code` et `claude-desktop`.
- **`mcp/jetbrains-ide` 1.0.0** (`draft`) : serveur MCP intégré à IntelliJ IDEA 2025.2+, transport
  HTTP stream ; connexion à revérifier IDE ouvert. `claude-code`.
- **`instructions/user-global-rules` 1.0.0** : `rules/language.md` et `rules/files-outside-repo.md`,
  à poser dans `~/.claude/rules/`.
- **`hooks/rtk` 1.0.0** : hook `PreToolUse` sur Bash vers RTK (outil tiers) et sa règle
  `rules/rtk.md` ; exemple tiré d'une exécution réelle.
- **Règles** : `instructions/README.md` documente `.claude/rules/` et `~/.claude/rules/` (même
  mécanisme qu'un `CLAUDE.md`, donc rangées dans `instructions/`, ARCH-001) ; un MCP ou un hook peut
  livrer sa propre règle (`rules/`), ajouté aux formes attendues de `mcp/` et `hooks/`.
- **`docs/install.md`** : installation des règles, développement des `${VAR}` (Claude Code oui,
  Claude Desktop non), section « Outils tiers » (Archgate CLI facultatif pour les skills ADR ; le
  plugin Archgate n'est requis par aucun artefact ; RTK).

### Modifié — `code-supervisor` 1.3.0 : CRITICAL fiables, coût de la revue par modèle réglable

- **Hook documenté tel qu'il est déclaré** : forme shell (`command`), lancée par `sh`, Git Bash ou PowerShell ;
  `docs/install.md` corrige son exemple de hook. La suite `manifest` vérifie que `hooks.json`, le README,
  l'installeur et les délais du moteur restent cohérents.
- **Faux positifs CRITICAL corrigés**, relevés sur 526 passes réelles : modification de collection hors du corps
  de la boucle, catch écrit sur une ligne lu comme vide, chaîne de connexion de test, mot-clé de secret dans un
  littéral. `BUG.CONCURRENT_MODIFICATION` examine chaque for-each, y compris en `final` et sur
  `entrySet()`, `keySet()` ou `values()`, reconnaît `addAll` et `putAll`, et ignore un retrait suivi de `break`
  ou de `return`, qui ne relance pas l'itérateur. La variante « assemblée » de `SEC.SQL_CONCAT` et le catch vide au commentaire trop court passent en
  MAJOR. Un cas de corpus par motif ; la suite `precision` exige zéro CRITICAL sur du code propre.
- **Revue par modèle** : un délai dépassé est annoncé comme tel. Trois clés évitent la revue aux passes qui ne la
  justifient pas : `llm.min_changed_lines`, `llm.code_files_only`, `llm.on_subagent_stop` ; leurs défauts
  gardent une revue à chaque passe. Le README donne le coût mesuré d'une passe.
- **Tests** : suite `llm` sur option (`SUPERVISOR_LLM_IT=1`) avec le vrai CLI ; six scénarios `hook` pour les
  nouveaux réglages.
- **Compatibilité** : `claude-desktop` retiré ; les hooks ne s'exécutent que dans Claude Code. Statut
  `experimental` maintenu jusqu'à l'installation en plugin.
- README : section « Limites connues ».

### Ajouté — skill `setup-app-documentation` 1.0.0

Met en place la documentation d'une application dans `docs/`, rangée par lecteur (`user/`, `developer/`,
`architecture/`, `project/`), avec aiguillage, index par dossier et migration par `git mv` (citations mises à
jour, table de correspondance des anciens chemins). Installe la règle `.claude/rules/documentation.md`.
Délègue `docs/architecture/` à `arc42-architecture`. Audit et plan d'abord ; écriture après validation.

- **Archgate** : détecté par `archgate --version` ; installé, il est pointé sur `docs/architecture/adr/`
  (`paths.adrs`, `.archgate/lint/`, `.gitignore`) sans `archgate init`. Absent : signalé, rien n'est écrit.
- **Superviseur de code** : `code-supervisor` détecté (plugin ou hook `supervisor.py`) ; installé,
  `.claude/supervisor.config.json` fixe `log_subdir: docs/project/rapport-supervisor` et tait les relevés
  datés. Absent : signalé, rien n'est écrit.
- `resources/check_docs.py` (bibliothèque standard, `--self-test`) contrôle la structure de `docs/`, les
  liens relatifs, les index, le registre d'ADR et les pages utilisateur trop techniques.

### Ajouté — skill `arc42-architecture` 3.0.0

Audite la conformité arc42 d'une application, puis crée ou complète `docs/architecture/` (12 sections,
vues C4 et séquences en Mermaid, ADR) et installe dans l'application la règle
`.claude/rules/arc42-architecture.md`. Trois modes : audit (lecture seule), intégration après validation,
maintenance. Statut `experimental`, surface `claude-code`. Grille et gabarits dans `resources/`, exemple de
rapport d'audit dans `examples/`.

- **Un seul registre d'ADR : `docs/architecture/adr/`, au format Archgate.** Fichiers
  `<PRÉFIXE>-<NNN>-<slug>.md` avec front matter `id`, `title`, `domain`, `rules`, `files`, intitulés de
  section d'Archgate, statut en tête de `Decision`. Archgate y est pointé par
  `"paths": { "adrs": "docs/architecture/adr" }` dans `.archgate/config.json` (vérifié avec Archgate 0.60.0 :
  `adr list`, `adr show`, `check` et règles `.rules.ts`).
- **Le dossier `adr/` ne contient que des ADR** : Archgate y lit chaque `.md`, et un `README.md` ou un
  `template.md` fait échouer `check --strict`. L'index est la section 9 ; le gabarit reste dans le skill.
- Rupture avec la version 2.0.0 diffusée hors du registre : nommage `ADR-NNNN-*.md`, `adr/README.md` et
  `adr/template.md` abandonnés.

### Modifié — skills `adr-policy` 1.1.0 et `adr-audit` 1.0.1 : registre Archgate déclaré

Le registre Archgate est celui que désigne `paths.adrs` dans `.archgate/config.json`, à défaut
`.archgate/adrs/` ; dans un projet arc42, `docs/architecture/adr/`. `archgate.md` documente ce qui a été
constaté avec Archgate 0.60.0 (détection du projet par `.archgate/lint/`, `.md` non-ADR signalés dans
`unparsedAdrs`, second `rules.d.ts` à ignorer) et la procédure de déplacement d'un registre. La découverte
du contexte et l'audit cherchent ce registre déclaré.

### Corrigé — `code-supervisor` 1.2.1 : rapports et état à la racine Git, sous-dossier réglable

- **Racine du projet résolue une seule fois.** Le hook part de la racine Git du dossier courant de la session
  (à défaut, celle de `CLAUDE_PROJECT_DIR`, puis ce dossier) pour la configuration de projet, le dossier de
  rapport, l'état de session et le diff. Une session dont le dossier courant était un sous-dossier du dépôt
  créait `<sous-dossier>/docs/rapport-supervisor/` avec un nouvel `state-<session>.json` : l'état des passes
  était perdu et tout était relu. Le mode `--check` suit la même règle.
- **Sous-dossier de rapport réglable par le projet** : clé `log_subdir` (défaut `docs/rapport-supervisor`),
  admise dans `<projet>/.claude/supervisor.config.json`. Elle est confinée sous la racine Git : un chemin
  absolu, avec lecteur ou `:`, `..`, `.git` ou caractère de motif, ou qui sort de la racine par un lien
  symbolique, est refusé avec un avertissement sur la sortie d'erreur, et le défaut s'applique. `log_dir`
  reste interdit à un projet. Le motif d'exclusion des rapports suit le sous-dossier configuré. Si le dossier
  par défaut sort lui-même de la racine par un lien symbolique, les rapports et l'état vont dans un dossier
  temporaire propre au projet (`<temp>/code-supervisor/<empreinte de la racine>`).
- **Conventions lues par le relecteur** : `.claude/CLAUDE.md` s'ajoute aux fichiers de conventions par défaut
  (`llm.convention_files`).
- **Tests** : dix scénarios de bout en bout ajoutés à la suite `hook` (sous-dossier courant, état retrouvé à la
  passe suivante, `log_subdir` du projet et valeurs refusées) ; l'auto-test vérifie le confinement, lien
  symbolique compris. Les entrées existantes des références sont inchangées.

### Ajouté — ADR GEN-002 (proposée) : périmètre du registre

Le registre reste un **toolkit** : il ne contient que des artefacts transverses. La configuration IA
d'une application vit dans son propre dépôt, et une éventuelle gouvernance IA dans un dépôt distinct.
Le README le dit dans sa section « Portée », et `docs/architecture.md` indexe l'ADR.

### Corrigé — skill `publish-git-submodule` 1.0.1

Bac à sable des tests (`tests/sandbox.py`, partagé avec les tests d'`install-git-submodule`) : le nettoyage
ne peut plus échouer sur un objet git supprimé en même temps.

- **Aucune maintenance automatique** dans les dépôts temporaires : la configuration globale du bac à sable
  désactive `maintenance.auto`, `gc.auto` et `receive.autoGC`, et interdit le détachement. Après un commit,
  un fetch ou un push, git lançait `git maintenance run --auto --detach`, y compris dans le `receive-pack`
  du remote bare ; ce processus d'arrière-plan modifiait `.git/objects` pendant `shutil.rmtree`. Les réglages
  sont dans le fichier `GIT_CONFIG_GLOBAL`, que git transmet au `receive-pack` d'un remote local, ce qu'il
  ne fait pas pour `GIT_CONFIG_COUNT`.
- **Suppression tolérante** : un chemin déjà disparu pendant le nettoyage est ignoré ; toute autre erreur
  reste levée.
- **Test de non-régression** `SandboxIsolation` : trace2 ne doit voir démarrer aucune maintenance après
  commit, push et fetch.

### Corrigé — skill `generate-uml-diagrams` 1.0.1

`resources/check_mermaid.py` compte juste les nœuds d'un `flowchart`, donc n'avertit plus à tort sur la taille :

- le texte d'une flèche libellée (`A -- texte --> B`, `A == texte ==> B`, `A -- texte --- B`) n'est plus pris
  pour un nœud ;
- un identifiant qui finit par `o` ou `x` juste avant une flèche (`Box-->X`) reste entier ; le `o` ou le `x`
  d'une flèche double (`o--o`, `x--x`) ne compte que séparé de l'identifiant.

L'auto-test couvre ces cas, dont un libellé à tiret isolé (`re-essai`) et une flèche épaisse libellée.

### Corrigé — `tools/install_skill.py` : sauvegardes rapprochées

Deux sauvegardes du même skill dans la même seconde ne visent plus le même dossier : la seconde prend un suffixe
(`<nom>-<horodatage>-2`) au lieu d'échouer sur `FileExistsError` avant tout remplacement. L'auto-test fige
l'horodatage pour forcer la collision.

### Ajouté — skill `generate-uml-diagrams` 1.0.0 (expérimental)

Génère, à partir du code, le jeu de diagrammes UML utile pour un module, un sous-module ou une
application entière, en Mermaid, un fichier par diagramme dans `docs/diagrams/<module>/<type>-<sujet>.md`.

- **Déclenchement sans le mot « diagramme »** : documenter, expliquer, reprendre ou concevoir un module
  suffit ; une demande explicite (« un diagramme d'états de la facture ») produit ce diagramme seul.
- **Choix des types par les signaux du code** parmi les 14 types UML et le modèle entité-association
  (`resources/diagram-catalog.md` : correspondance Mermaid, signaux, seuils de lisibilité, squelettes
  validés au rendu, pièges de syntaxe) ; un diagramme trop chargé est scindé en plusieurs fichiers.
- **Application** : vue d'ensemble globale dans `docs/diagrams/application/` (modules, déploiement,
  acteurs, parcours transverses, jamais de classe) ; « l'application en détail » ajoute le détail
  de chaque module, traité un par un.
- **Traçabilité** : chaque fichier porte la question à laquelle il répond, une section « Lecture » et
  la liste des fichiers sources lus. Noms de fichiers en anglais, contenu dans la langue de la
  documentation du projet.
- **`resources/check_mermaid.py`** : contrôle statique sans dépendance (nommage, structure, blocs non
  fermés, `end` comme nœud, libellés non protégés, `subgraph` vide, directives refusées par GitHub,
  seuils), avec `--self-test`. Il ne fait aucun rendu.

Surface déclarée : `claude-code`. Essayé sur un projet Maven de test à trois modules ; le
déclenchement automatique depuis la copie installée n'a pas encore été observé.

### Modifié — `tools/install_skill.py` ignore ce que Git ignore

`install` et `check` ne livrent et ne comparent que les fichiers du skill que Git ne masque pas (suivis, ou non
suivis et non ignorés, d'après `git ls-files --cached --others --exclude-standard`). Un rapport du superviseur
écrit dans `docs/rapport-supervisor/` du skill n'atterrit plus dans la copie installée et ne fait plus échouer
`check`. Hors d'un dépôt Git, tout le dossier reste livré, sans les caches Python. Un skill dont `SKILL.md` est
ignoré par Git est refusé. L'auto-test couvre ces cas.

### Modifié — skill `audit-application` 1.1.0

Report dans le registre de la version utilisée sur claude.ai, qui avait divergé.

- **Filtre Statut** dans le tableau de bord : par défaut « Tous (non fermés) » ; les constats fermés
  n'apparaissent que sélectionnés (« Fermés (tous) » ou un statut fermé précis).
- **Mise à jour d'un audit existant** : partir de la branche distante à jour, relire dans le code chaque
  constat déclaré fermé, implémenté ou partiel, porter `statut`, `changement` et `verification` dans
  `findings.json`, recalculer les notes sur les constats non fermés et republier l'artefact au même lien.

### Ajouté — skills `publish-git-submodule`, `install-git-submodule` et `git-submodule-common` 1.0.0 (expérimentaux)

Deux skills pour partager un dépôt entier ou un seul dossier (`.claude`, `docs`, une bibliothèque) entre
plusieurs dépôts par sous-module Git, puis le tenir à jour sans intervention. Invocation explicite seulement
(`disable-model-invocation: true`) ; les synchronisations ordinaires tournent en scripts Python et en GitHub
Actions, sans appel à un modèle. Vue d'ensemble : `docs/git-submodule-sync.md`.

- **`publish-git-submodule`**, côté source. Dépôt entier : aucune branche d'export. Dossier : contenu publié à
  la racine d'une branche d'export du même dépôt par `git subtree split`, en avance rapide, sans `push --force`
  par défaut ni commit quand rien n'a changé. Le contenu **et son historique** sont contrôlés avant tout push
  (réglages locaux, secrets, chemins personnels) ; `strategy=snapshot` publie sans historique et accepte des
  exclusions. Workflow généré, notification des consommateurs inscrits par `repository_dispatch` dans la même
  exécution.
- **`install-git-submodule`**, côté destinataire. Branche suivie inscrite dans `.gitmodules` ; un dossier cible
  existant est comparé, sauvegardé en entier, et toute divergence demande une décision. Mise à jour sur
  événement, sur planification et à la main : la tête de branche fait foi (pas le SHA annoncé), aucun retour en
  arrière, contrôles du dépôt lancés sans jeton, commit limité à la référence, rebase sur push rejeté, mode
  `pr` pour une branche protégée.
- **`git-submodule-common`** : le module Python que les deux skills importent, en un seul exemplaire, dans un
  dossier voisin à installer avec eux (même principe que `adr-policy`). Ni invocable ni déclenché.
- Quarante-deux tests sur dépôts temporaires et remotes bare locaux, rejoués par la CI sous Linux.
- **Non observé sur GitHub** : les workflows sont des gabarits validés statiquement. Permissions, secrets,
  déclencheurs réels et fusion automatique restent à vérifier sur de vrais dépôts ; l'invocation `/…` dans
  Claude Code n'a pas été exercée, seuls les scripts l'ont été, depuis `~/.claude/skills/`.

### Ajouté — `tools/install_skill.py`

Installe des skills du registre dans `~/.claude/skills/` par copie du dossier entier (`install`), vérifie
qu'une copie correspond au dépôt (`check`) et la retire (`uninstall`). Un manifeste dans la copie distingue une
copie en retard d'une copie retouchée à la main, sauvegardée avant tout remplacement. Un nom de skill est un
identifiant en kebab-case, jamais un chemin : tout ce qui sortirait du dossier cible est refusé. Remplace le
`cp -r` jusque-là documenté, qui reste valable.

### Ajouté — registre d'ADR du dépôt (`.archgate/adrs/`)

Archgate CLI initialisé dans le dépôt, sans plugin. Trois décisions reprises de règles déjà en vigueur dans
`docs/`, acceptées par le mainteneur le 2026-10-10 : `ARCH-001` (rangement par
mécanisme), `ARCH-002` (schéma de métadonnées unique et fermé), `GEN-001` (Claude seul, surfaces déclarées et
vérifiées). Index dans `docs/architecture.md`. Aucune règle Archgate : les contraintes restent vérifiées par
`tools/validate.py`, sans duplication. L'ADR d'exemple généré par `archgate init` n'a pas été conservé.

### Ajouté — skills `adr-audit`, `adr-author`, `adr-check` et `adr-policy` 1.0.0 (expérimentaux)

Trois skills pour gérer les décisions d'architecture d'un projet, et un dossier de ressources qu'ils
partagent. Nouvelle catégorie `skills/architecture/`.

- **`adr-audit`** : inventaire de tous les ADR, statut déclaré contre réalité observée, doublons,
  contradictions, références cassées, décisions non documentées proposées à confirmer, une recommandation
  par document. Lecture seule par défaut.
- **`adr-author`** : filtre de pertinence en trois questions avant toute rédaction ; cinq conclusions
  possibles, dont « Aucun nouvel ADR nécessaire » ; une décision acceptée n'est jamais réécrite en silence.
- **`adr-check`** : contrôle d'un changement ou audit global ; exécute les règles Archgate et les tests du
  projet ; sépare violation prouvée, suspicion et absence de contrôle ; liste ce qui n'a pas été exécuté.
- **`adr-policy`** : politique, découverte du contexte, articulation arc42 / OpenSpec, usage d'Archgate CLI,
  gabarits, et `adr_tool.py` (inventaire et contrôles de forme, 21 tests). Ni invocable ni déclenché : il
  est lu par les trois autres, qui doivent être installés à côté de lui.

Indépendants du projet : aucun chemin, module ni technologie codés ; ils découvrent le contexte à chaque
invocation et n'installent ni n'initialisent rien. Surface déclarée : `claude-code`.

- Comportement d'Archgate CLI 0.59.0 relevé par exécution : un fichier modifié sans rapport avec le
  périmètre d'un ADR suffit à ce que ses règles soient sautées (`pass: true`, `total: 0`, code 0), même si
  une violation existe déjà. Le skill de contrôle compte les règles exécutées et fait l'audit global avec un
  diff vide.
- **Essayés seulement sur un petit projet de test jetable et sur ce dépôt** (qui n'a pas d'ADR), dans des
  sessions Claude Code non interactives. Pas encore utilisés sur une application réelle ; ArchUnit et la
  conclusion « clarification » n'ont pas été exercés.

### Ajouté — skill `audit-application` 1.0.0 (expérimental)

Skill d'audit de code complet d'une application : six axes (architecture, qualité, sécurité, tests, performance,
dépendances et exploitation) audités en parallèle, un rapport versionné sous `docs/audit/<date>/`, un découpage
des corrections en sprints dont l'ordre est vérifié par script, et un artefact de synthèse (notes par axe,
diagramme d'architecture, feuille de route des sprints, tableau filtrable). Trois profils : complet, sécurité,
rapide. Ne modifie pas le code applicatif pendant l'audit ; n'utilise pas de serveur d'indexation de code tiers
sauf demande explicite. Surfaces déclarées : `claude-code` et `claude-desktop`.

### Corrigé — `code-supervisor` 1.2.0 : périmètre, revue par modèle muette et faux positifs

Constats faits en relisant les rapports d'une longue session : le même lot de constats revenait à chaque tour.

- **Périmètre.** Les fichiers lus dans le transcript (quatre mille dernières lignes) étaient relus en entier à
  chaque passe, même déjà commités et inchangés : le rapport portait sur toute la session, pas sur le tour.
  Dans un dépôt git, ils ne comptent plus ; la base est le commit de la dernière passe (ou, à la première, le
  dernier commit antérieur au début du transcript), et un fichier dont le contenu a déjà été relu sans blocage
  n'est pas relu. Un fichier qui portait un point bloquant l'est de nouveau (l'anti-boucle est inchangé).
- **Revue par modèle muette.** Quand `claude -p` répondait `is_error` (par exemple « OAuth session expired »),
  le verdict disait « sans résultat exploitable » et le message annonçait « aucun problème bloquant » comme si
  la relecture avait eu lieu. La cause est maintenant reprise telle quelle, et le verdict dit « analyse
  statique seule ».
- **`BUG.CATCH_SILENT_RETURN`.** N'est plus signalé pour un `catch` qui fait autre chose que sortir (il compte,
  enregistre ou lit la cause), qui porte un commentaire d'au moins 25 caractères, ou qui renvoie un texte.
- **`BUG.THREAD_SLEEP`.** Un `sleep` dans une boucle bornée par une échéance (`deadline`, `timeout`, `nanoTime`…)
  est le polling que la règle recommande : il n'est plus signalé.
- **`NAM.VAGUE_VARIABLE` et `NAM.VAGUE_PARAM`.** `temp` et `tmp` ne sont plus signalés quand ils nomment un
  `@TempDir`.
- **`DUP.BLOCK`.** Les déclarations de champs de même forme (`private final X y;`) ne comptent plus comme du code
  dupliqué.
- Tests : 6 scénarios de hook (périmètre, passes successives, revue en échec), 5 fichiers de corpus et 1 scénario de
  duplication ajoutés ; la référence passe de 24 à 30 entrées de hook et de 582 à 621 entrées de règles. Rejoués contre le moteur
  1.1.0, ils échouent (14 entrées de règles, 5 de hook) : ils exercent bien les changements.

### Ajouté — skill `code-to-openspec` 1.0.0 (expérimental)

Skill de rétro-ingénierie : analyse une application existante à partir de son code et prépare des changements
OpenSpec traçables (constat → changement → exigence → scénario → tâche → validation). Trois modes (audit global,
analyse ciblée, reprise), sept qualifications de preuve (comportement observé, exigence documentée ou proposée,
défaut confirmé, risque potentiel, amélioration proposée, décision à clarifier), par défaut aucune modification
du code de production. Conçu pour être distribué à d'autres projets : indépendant du langage, de l'IDE et de
l'OS, MCP d'IDE facultatif, aucune dépendance au dépôt qui l'héberge.

- Formats OpenSpec vérifiés avec le CLI 1.14.1 (schéma `spec-driven`), dont un changement d'exemple dont la
  structure passe `openspec validate --strict`. Le CLI reste la référence au moment de l'emploi.
- `resources/audit_tool.py` (Python 3.8+, facultatif) : `check`, `snapshot`, `drift`, `next-id`, contrôles
  déterministes des constats et de la traçabilité. 32 tests (`resources/tests/`) ; une mutation de la logique de contrôle
  a révélé un test dépendant de la plateforme (fins de ligne), corrigé.
- **Pas encore utilisé en conditions réelles.** Seulement joué par des agents Claude qui lisaient ses instructions
  sur quatre petits projets de test (sans OpenSpec, avec OpenSpec et bug ciblé, monorepo à build bloqué, reprise
  d'audit) ; leurs affirmations ont été recontrôlées de l'extérieur, mais ni le déclenchement par la description ni
  l'usage par une personne n'ont été observés. Ce qui reste à faire (grand dépôt réel, MCP d'IDE disponible,
  autres schémas OpenSpec) est listé dans `examples/validation-scenarios.md`.
- Surfaces déclarées : `claude-code` (essayée sous forme de lecture par des agents dans l'onglet Code de
  l'application de bureau) et `claude-desktop` (mode Cowork : non essayé).

### Modifié — `install.py` découpé, testé et corrigé (ticket #29)

`install.py` n'avait aucun test alors qu'il écrit dans le `settings.json` de l'utilisateur. Une suite de 22
scénarios (`tests/install_scenarios.py`, référence `golden/install_scenarios.json`) le couvre maintenant :
installation neuve, de projet, réinstallation, ancien hook, désinstallation, et réglages hostiles. Écrite
d'abord, référencée avec l'ancien installeur, elle a révélé des défauts réels :

- **Désinstallation incomplète** : quand notre hook partageait un groupe avec un autre hook, `remove_hooks` ne
  signalait aucun changement. Les fichiers étaient supprimés, mais `settings.json` gardait un hook vers un
  script qui n'existe plus. Le hook est maintenant retiré, et le groupe garde les autres.
- **Plantages sur des réglages mal formés** : un `settings.json` qui n'est pas un objet, un événement qui n'est
  pas une liste ou un groupe qui n'est pas un objet faisaient échouer l'installation ou la désinstallation avec
  un `AttributeError`. Les deux premiers sont refusés proprement (code 2, message), les groupes et handlers
  étrangers sont laissés tels quels.
- **« Rien n'a été modifié » était faux** : l'installeur copiait tous les fichiers avant de lire `settings.json`.
  Il le lit maintenant d'abord ; un fichier refusé ne laisse plus rien derrière lui.
- **Un groupe vide qui n'était pas à nous** était supprimé par la désinstallation : il est maintenant laissé.
- **Console** : l'auto-test s'affichait `OK ? toutes…` (le tiret long était remplacé par un « ? » même quand
  la console sait l'afficher). La sortie remplace désormais seulement ce qu'elle ne sait pas afficher.

Le découpage lui-même (`merge_hooks`, `remove_hooks`, `main` en fonctions courtes, un point de sortie `say`,
`HOOK_TIMEOUT_SECONDS`, des noms explicites) a été validé d'abord à référence identique, puis les corrections
ci-dessus dans un second temps, avec le diff de la référence relu : 17 scénarios sur 22 changent, tous
attendus. `install.py` passe de 27 constats du superviseur à 0.

Par mutation, 39 modifications de l'installeur sur 40 sont détectées ; la dernière (copier tous les fichiers du
moteur et non les seuls `.py`) ne change rien sur un arbre sans `__pycache__`. Les `except Exception` de
`run_git` et de `_relativize` sont restreints aux pannes attendues, avec un contrôle de l'auto-test.

Un incident à retenir : une première série de mutations a fait viser le vrai `~/.claude` à l'installeur (la
mutation ignorait `CLAUDE_CONFIG_DIR`) et les scénarios de désinstallation ont supprimé l'installation de la
personne qui lançait les tests. L'installeur tourne désormais avec un `HOME` et un `USERPROFILE` jetables.

### Modifié — `shell=True` des `external_tools` conservé, décision documentée et vérifiée (ticket #26)

Décision : **on garde le shell**. La commande est écrite par l'utilisateur dans sa propre configuration (même
confiance que le hook de `settings.json`), et une liste d'arguments n'apporterait rien là où le risque existe.
Mesuré sous Windows avec un script `.cmd` inoffensif : `npx` et `mvn`, les exemples du README, sont des scripts
`.cmd` que `cmd.exe` interprète même sans shell. Un nom de fichier `a&ver` y exécute `ver`, `%COMSPEC%` y est
développé, un guillemet dans le nom casse la ligne. Le rejet des noms dangereux de `quote_path` reste donc
nécessaire dans les deux cas, et passer en liste aurait supprimé `&&`, les redirections et les variables des
commandes déjà déclarées, sans rien gagner.

À la place d'un argument d'autorité, un contrôle exécutable : l'auto-test lance `run_external_tools` avec huit
noms de fichiers (espace, `&`, `$(…)`, accent grave, `;`, `$HOME`, apostrophe) vers un programme qui enregistre
ses arguments, et exige que les noms acceptés arrivent intacts, que les noms refusés ne soient pas lancés et
qu'aucune commande ne s'exécute. Sous Windows, sept noms arrivent intacts et `a&b.py` est refusé. Une
mutation qui cesse de citer les noms (`a&b.py` exécute `b.py`) est détectée par ce contrôle seul ; le contrôle
existant sur `quote_path` ne la voyait pas. Le constat « appel système avec `shell=True` » du superviseur reste
affiché : il est maintenant documenté dans `engine.run_external_tools`, dans le README et dans
`supervisor.config.json`. Aucun changement de comportement du moteur. Un moteur déjà installé doit être
réinstallé pour profiter du contrôle.

### Corrigé — extraction des fonctions Kotlin, Scala et Go, et `BUG.DIV_ZERO` (ticket #28)

- **Corps-expression** (`fun twice(x: Int) = x * 2` en Kotlin, `def inline(x: Int) = x + 1` en Scala) : la
  fonction adoptait l'accolade de la fonction suivante, donc des bornes, une complexité et une longueur
  fausses, et une fonction à corps-expression en fin de fichier n'était pas détectée du tout. Elle est
  maintenant comptée sur sa ligne, comme les fonctions à `=>`. `= {` (corps à bloc, Scala) et les déclarations
  C++ `= delete;`, `= default;`, `= 0;` ne changent pas.
- **Méthodes Go** (`func (s *Server) Name()`) : elles étaient lues comme une fonction nommée `func`. Elles
  prennent leur vrai nom, et le type du receveur (`Server`, `Stack` pour `*Stack[T]`) sert de propriétaire.
  Conséquence : les règles de nommage s'appliquent enfin à ces méthodes (`Server.Handle` reçoit
  `NAM.VAGUE_VERB`).
- **`BUG.DIV_ZERO`** signale maintenant `/ values.size()`, `/ items.length`, `/ text.length()` et
  `/ stats.summary.count`, pas seulement les diviseurs nus. Pour que l'élargissement ne bloque pas l'agent à
  tort, un test de valeur sur le diviseur lui-même vaut garde (`if count:`, `if (!items.length) return`,
  `a / n if n else 0`) : ce faux positif existait déjà pour les diviseurs nus (`if length:` avant `/ length`
  dans `difflib.py`) et disparaît aussi.

Méthode du ticket : cas de corpus d'abord (Kotlin, Scala, Go, C++, C#, Java, Python et JavaScript), référence
enregistrée avec l'ancien moteur, correction, puis diff de la référence relu : 20 entrées sur 8 fichiers, rien
d'autre. Les fixtures sont identiques. Sur 400 fichiers de la bibliothèque standard Python, l'élargissement
ne produit aucun nouveau constat et en retire un (le faux positif de `difflib.py`). Par mutation, 26
modifications du nouveau code sur 26 sont détectées ; deux ne l'étaient pas d'abord, faute de cas (`=>` suivi
d'une accolade sur plusieurs lignes en C#, et `;` sur une ligne ultérieure d'un fichier Kotlin) et ont leur cas
maintenant. Un moteur déjà installé doit être réinstallé.

### Modifié — parcours par ligne factorisé entre `rules_bugs` et `rules_security` (ticket #27)

Les deux `_line_findings` partageaient la même structure : filtre de langage, choix de la ligne brute ou
nettoyée, exception propre à la règle, construction du constat. Elle vit maintenant dans
`supervisor/line_rules.py` (`LineRules`, `line_findings`) ; chaque module ne déclare plus que sa catégorie,
sa gravité et ses exceptions. Une ligne voyage dans un objet `Line` (numéro, brut, nettoyé, épuré) plutôt que
dans quatre paramètres : sans lui, la factorisation ajoutait deux constats « 6 paramètres ». Le MAJOR « duplication » entre les deux fichiers disparaît, sans toucher au
seuil `duplication_lines`. **Aucun changement de comportement** : 24 scénarios du hook et 526 entrées de
règles identiques, analyse complète du corpus et des fixtures identique avant/après (396 et 38 constats).

Par mutation, 14 modifications du nouveau code sur 14 sont détectées. Une première série en avait laissé
passer une, **sans rapport avec le découpage** : `_is_false_match` lit la ligne brute (un mot de contexte ou
`safe_eval` dans un commentaire de fin de ligne compte), et aucun cas du corpus ne le distinguait de la ligne
nettoyée. Deux lignes de `py/security_filters.py` comblent le trou ; la référence, régénérée avec l'ancien
moteur, ne gagne que les constats correspondants (et le décalage de la ligne trop longue qui suit).
Un moteur déjà installé doit être réinstallé.

### Modifié — `code-supervisor` passe en 1.1.0 (clôture du ticket #11)

Version mineure : le comportement de `external_tools` change (la configuration d'un projet ne peut plus
déclarer de commande, de CLI de revue ni de dossier de journal, voir « Sécurité » plus bas). Elle regroupe
aussi les corrections d'encodage, de quoting et de règles, le découpage des fonctions complexes et les tests
de caractérisation. Un moteur déjà installé doit être réinstallé (`install.py`).

Restent ouverts à dessein : `shell=True` dans `engine.run_external_tools` (nécessaire pour `npx` ou `mvn`,
quoting sûr), la structure commune de `rules_bugs._line_findings` et `rules_security._line_findings`, le
faux positif documenté de `source.run_git`, les défauts d'extraction figés par les références (fonctions
Kotlin à corps d'expression, receveur de méthode Go), `/ liste.size()` non signalé par `BUG.DIV_ZERO`, et les
points MINOR de style.

### Modifié — `rules_duplication.check` et `_corpus_files` découpées (ticket #11)

`check` (complexité 22) devient `_target_files`, `_duplicated_pair`, `_duplicate_finding`, `_report` et un
`check` de quinze lignes ; `_corpus_files` (17) devient `_reference_path`, `_collect_candidates` et un
`_corpus_files` plus court. Le parcours de `os.walk` et l'ordre des vérifications de limite sont conservés à
l'identique. **Aucun changement de comportement** : référence produite par l'ancien moteur (526 entrées),
24 scénarios du hook, analyse complète du corpus et des fixtures (392 et 38 constats) identiques.

Même méthode, même constat : **5 mutations de l'ancien code sur 15 seulement étaient détectées**, et pour une
raison de fond. La référence appelait `check` en passant tout le corpus comme « modifié » : `_corpus_files`
n'avait alors rien à lire, et la recherche dans le reste du dépôt n'était jamais exercée. La suite compte
maintenant 16 scénarios de duplication (fichier seul, deux fichiers, même fichier, dossier exclu, motif exclu,
autre extension, autre dossier de premier niveau, fichier à la racine, test, YAML, limites du nombre de
fichiers de référence) sur quatre configurations, et le corpus gagne les fichiers correspondants. Sur le code
découpé : 14 mutations non équivalentes sur 14 détectées ; les quatre autres sont équivalentes (élagage des
dossiers exclus déjà couvert par `is_excluded`, comparaison d'un fichier à lui-même, emplacement « hors fichiers
modifiés », racine absente) ainsi que la normalisation des séparateurs, qui ne change rien sous Windows.

La duplication, comme l'extraction des fonctions, n'était donc couverte qu'en apparence. Un moteur déjà
installé doit être réinstallé.

### Modifié — `source._extract_c` découpée (ticket #11)

Complexité 23 → quatre fonctions courtes : `_extract_c` (parcours des lignes et pile des classes
englobantes), `_function_on_line` (signature reconnue sur une ligne), `_function_from_signature` (corps entre
accolades, ou expression après `=>`, ou déclaration sans corps) et `_line_offsets`. La fenêtre de recherche du
corps devient une constante (`_BODY_SEARCH_WINDOW`). **Aucun changement de comportement** : référence produite
par l'ancien moteur (324 entrées), 24 scénarios du hook, et analyse complète du corpus et des fixtures (380 et
38 constats) identiques.

Même méthode que pour `check_identifiers` et `rules_security.check`, avec le même constat : sur le corpus
précédent, **7 mutations de l'ancien code sur 16 seulement étaient détectées** (classe jamais dépilée,
fonction fléchée, repli quand l'accolade fermante manque, corps décalé, modificateurs perdus, profondeur
d'accolade…). Le corpus a reçu des fichiers Java (classes imbriquées, interfaces, record, `throws` long,
accolades ou parenthèses non refermées), C#, Kotlin, Go, Rust et JavaScript, et le résumé des fonctions
conserve maintenant aussi les modificateurs et l'empreinte du corps : 16 sur 16 sur l'ancien code, 18 sur 18
sur le code découpé.

Deux comportements douteux de l'extracteur sont figés par la référence, non corrigés ici : une fonction à
corps d'expression sans accolades adopte l'accolade de la fonction suivante, et le receveur d'une méthode Go
est lu comme une fonction nommée `func`. Un moteur déjà installé doit être réinstallé.

### Modifié — `rules_security.check` découpée (ticket #11)

Complexité 23 → quatre fonctions courtes : `check` (parcours des lignes), `_line_findings` (les motifs d'une
ligne), `_is_false_match` (exceptions propres à certaines règles : valeur factice, alea sans mot-clé,
`literal_eval`, URL en test) et `_severity` (abaissement en code de test). Les seuils en dur deviennent des
constantes nommées (`_MAX_LINE_CHARS`, `_EVIDENCE_WIDTH`, `_COMMENT_PREFIXES`, `_KEEP_SEVERITY_IN_TESTS`).
**Aucun changement de comportement** : référence produite par l'ancien moteur (261 entrées), analyse complète
du corpus et des fixtures (378 et 38 constats) et 24 scénarios du hook identiques.

Le filet a dû être renforcé d'abord : 17 mutations de l'ancien code, **4 seulement détectées**. Corpus
complété (troncature des lignes de plus de 2000 caractères, secrets cités dans des commentaires de chaque
style, filtres de langue, valeurs factices, `exec` passant par `literal_eval`, exemptions de sévérité en
test) : 17 sur 17 sur l'ancien code, 19 sur 19 sur le code découpé.

### Corrigé — la sélection « une ligne sur trois » des tests ne filtrait rien

`SourceFile.is_changed` accepte une marge de 2 lignes : avec une ligne modifiée sur trois, chaque ligne est à
moins de 2 lignes d'une ligne modifiée, donc toutes passaient et les entrées `un_tiers` étaient identiques aux
entrées `tout`. Depuis la suite introduite plus haut, le filtre « ligne modifiée » n'était donc jamais exercé.
La sélection devient « une ligne sur sept » (`un_sur_sept`) ; la référence a été régénérée avec l'ancien moteur.

### Modifié — `rules_naming.check_identifiers` découpée (ticket #11)

La fonction faisait 105 lignes pour une complexité de 49. Elle devient une dizaine de fonctions courtes :
`_check_variables` (une ligne, ses noms déclarés, `_check_variable`), `_check_function_name`,
`_check_function_contract` (booléen, getter), `_check_function_case` et `_check_parameters`, autour d'un
`_Collector` qui garde la déduplication par (règle, nom, symbole). **Aucun changement de comportement** :
l'ordre des constats est conservé, et un bloc conditionnel sans effet (le « setter fluide », qui se terminait
par `pass`) est supprimé.

Vérifié avec la référence des tests **produite par l'ancien moteur** : 226 entrées identiques, plus l'analyse
complète du corpus et des fixtures (371 et 38 constats) champ par champ. Huit mutations ciblant la découpe sur
dix sont détectées ; les deux autres sont équivalentes (l'arrêt après la première abréviation est masqué par
la déduplication ; la validité d'identifiant d'un paramètre ne change rien sauf pour un nom avec tiret).

Pour y arriver, la première série de mutations n'en détectait que deux sur dix : le corpus a été renforcé
(abréviation et nom numéroté sur une même variable, noms de fonction composés, getters de longueur 4, 5 et
6, compteur de boucle jamais vu ailleurs, noms de paquet `util` et `data`) et un groupe `partial` ajouté à
la suite des règles (sélection d'une ligne sur trois). Un moteur déjà installé doit être réinstallé.

### Corrigé — `BUG.DIV_ZERO` ne signalait jamais `/ size()`

La règle cherchait `size\(\)\b` : or une borne de mot ne peut pas suivre une parenthèse fermante, donc
l'alternative `size()` ne correspondait jamais. Le motif devient `size\(\)|(?:length|count|total|n)\b` :
`return 100 / size();` est maintenant signalé, comme `/ count` et `/ total` l'étaient déjà.

Seules les écritures `/ size()` changent. `/ liste.size()` n'a jamais été signalé et ne l'est toujours pas :
élargir la règle aux appels sur un objet changerait sa portée et ferait l'objet d'une décision à part.
Sur le corpus de tests et les fixtures, l'analyse complète gagne un seul constat (`Complex.divisionBySize`).
Un moteur déjà installé doit être réinstallé.

### Modifié — tests de caractérisation étendus à toutes les règles

La suite `rules` ne couvrait que `check_lines`, `check_blocks` et `check_file` (33 des 71 règles du
moteur). Elle couvre maintenant **toutes** les règles : sécurité, nommage, imports inutilisés, complexité et
bugs par fonction, extraction des fonctions, duplication. 182 entrées au lieu de 80 ; les 80 d'origine ne
changent pas.

- Corpus complété : `Security`, `Naming`, `Complex`, `DuplicateA` et `DuplicateB` (Java), `security.py`,
  `naming.py` et `tests/test_security.py` (Python), `security.js`.
- Les valeurs ressemblant à des secrets (clé AWS, clé privée, JWT, jeton Slack et GitHub) sont assemblées à
  l'exécution : le validateur du dépôt et la protection des secrets de GitHub les refusent en clair.
- La couverture est calculée à partir des règles que le moteur déclare : ajouter une règle sans cas de
  corpus fait échouer le test.
- Validé par dix mutations (au moins une par famille de règles) : toutes détectées. La mutation d'une garde
  de division a d'abord échappé au test : le corpus ne contenait aucune division protégée. Il en contient
  maintenant trois, plus une non protégée.
- Défaut de règle relevé à cette occasion, corrigé dans l'entrée ci-dessus : `BUG.DIV_ZERO` ne signalait
  jamais `/ size()`.

### Modifié — petits points du superviseur de code (suite du ticket #11)

Aucun changement de comportement : l'analyse complète (règles de sécurité, de nommage, de duplication, de
complexité) du corpus de tests et des fixtures donne exactement les mêmes 300 constats qu'avant, et les deux
suites de caractérisation passent.

- `source.load` : un fichier illisible n'est plus ignoré par un `except Exception: continue` muet ;
  `_read_text` ne capture que `OSError` et le signale sur la sortie d'erreur.
- Les empreintes de `Finding.key()` (déduplication et anti-boucle) et de la détection de duplication passent
  de SHA-1 à SHA-256 ; elles ne servent qu'à comparer. Les états de session existants sont ignorés une fois.
- Variables `ret` renommées `return_type` (`source.py`, `rules_naming.py`).
- Le constat « commande construite à partir de valeurs dynamiques » sur `run_git` est documenté comme faux
  positif : liste d'arguments, sans shell, chemins toujours placés après `--`.

### Corrigé — faux positif de `BUG.DISABLED_TEST` sur `exit(`

Dans un fichier de test, la règle « test désactivé » cherchait `xit(` sans borne de mot, en insensible à la
casse : elle reconnaissait donc le `xit(` de `sys.exit(`, de `SystemExit(`, de `exit(` et de `process.exit(`.
Un `sys.exit(main())` en fin de script de test valait un MAJOR « test désactivé ». Le motif porte maintenant
une borne de mot (`\bxit`, `\bxdescribe`) : les vrais `xit(` et `xdescribe(` restent signalés.

Deux fichiers du corpus de tests le couvrent (`py/tests/test_exit.py`, `js/exit.test.js`) ; aucune entrée
existante de la référence ne change. Un moteur déjà installé doit être réinstallé.

### Ajouté — tests de caractérisation du superviseur de code

`plugins/code-supervisor/tests/` : un filet de sécurité pour les refactorisations du moteur, rejoué par la
CI (`python plugins/code-supervisor/tests/run_tests.py`). Il compare la sortie du moteur à des références
versionnées (`golden/`), sans dépendance au-delà de Python et de `git`.

- **`hook`** : 24 scénarios de bout en bout du hook (tours de blocage et libération anti-boucle, sessions,
  entrées invalides, transcript, état corrompu, chemin accentué, `--check`, `--self-test`).
- **`rules`** : `check_lines`, `check_blocks` et `check_file` sur un corpus statique écrit à la main, avec
  deux jeux de seuils et deux sélections de lignes ; échoue aussi si le corpus ne déclenche plus l'une des
  25 règles attendues.
- Validé par mutation : quatre régressions volontaires (seuils, filtre inversé, drapeau ignoré) sont toutes
  détectées. Les références sont indépendantes de la machine (dossier de travail normalisé, aucun chemin
  local).
- `.claude/supervisor.config.json` rend le superviseur silencieux sur le corpus et les fixtures, qui
  contiennent du code volontairement fautif.

### Corrigé — encodage du superviseur de code sous Windows

Quand Claude Code lance le hook, `stdin` et `stdout` sont des tubes : Python y utilise la page de codes
de Windows (cp1252) au lieu de l'UTF-8 que Claude Code envoie et lit. Trois effets :

- les accents des messages du superviseur arrivaient déformés (`�`) : octets cp1252 lus comme de l'UTF-8 ;
- la sortie du hook plantait (`UnicodeEncodeError`, code 1) dès qu'elle contenait un caractère absent de
  cp1252, par exemple une flèche dans la sortie d'un outil externe ; le verdict était alors perdu ;
- un dépôt dont le chemin contient un accent n'était pas trouvé : le chemin de la charge utile était mal
  décodé, et le superviseur ne relisait rien, sans le signaler.

Correctif : la charge utile est lue en UTF-8, la sortie du hook est du JSON en ASCII pur (accents
échappés), et les sorties redirigées du mode manuel (`--check`, `--self-test`) passent en UTF-8. L'auto-test
échoue si la lecture ou l'encodage régresse. Un moteur déjà installé doit être réinstallé.

### Sécurité — noms de fichiers dans les commandes `external_tools`

`{files}` était remplacé par les noms des fichiers modifiés, protégés par `shlex.quote`, puis la ligne
partait à `shell=True`. Or ces noms viennent du dépôt supervisé, et le quoting POSIX ne protège pas
`cmd.exe` : sous Windows, un fichier nommé `a&commande b.py` (nom valide) séparait la ligne de commande et
exécutait `commande`, même avec un outil déclaré par l'utilisateur. Un nom avec espace était aussi coupé en
deux arguments.

- Sous Windows, les noms passent entre guillemets doubles, et un nom qui contient un caractère que
  `cmd.exe` interprète même entre guillemets (`& | ^ < > % ! "` ou un caractère de contrôle) est écarté,
  avec un avertissement sur la sortie d'erreur. Ailleurs, `shlex.quote` reste le bon quoting.
- L'auto-test échoue si l'un de ces noms est de nouveau accepté.
- La passe d'analyse de duplication, optionnelle, signale sa panne sur la sortie d'erreur au lieu de
  l'avaler (`except Exception: pass`, relevé CRITICAL par le superviseur).
- Un moteur déjà installé doit être réinstallé pour en profiter. Suite : #11.

### Sécurité — le superviseur de code n'exécute plus rien venu de la configuration du projet

Le hook est installé globalement et lisait `<projet>/.claude/supervisor.config.json` et
`<projet>/.supervisor.json`, c'est-à-dire des fichiers du dépôt supervisé, qui peut être un dépôt tiers.
Trois clés de cette configuration désignaient un programme à lancer ou un emplacement d'écriture :

- `external_tools` : commandes lancées avec `shell=True` à la fin de chaque réponse d'agent ;
- `llm.cli` : programme lancé pour la relecture par modèle ;
- `log_dir` : dossier où le superviseur écrit ses rapports et son état.

Ces trois clés sont désormais ignorées dans une configuration de projet, avec un avertissement sur la
sortie d'erreur. Elles restent honorées dans `~/.claude/supervisor.config.json` et dans le fichier livré
avec le moteur. Tous les autres réglages restent surchargeables par projet. Effet de bord corrigé : une
liste `external_tools` déclarée par l'utilisateur n'est plus écrasée par celle d'un projet.

- **À faire si vous utilisiez `external_tools` dans un projet** : déplacer la déclaration dans
  `~/.claude/supervisor.config.json`.
- Un fichier de configuration qui n'est pas un objet JSON est ignoré au lieu de faire échouer le hook.
- L'auto-test échoue si une configuration de projet hostile parvient à fixer l'une de ces clés.
- Un moteur déjà installé doit être réinstallé pour en profiter. Suite : #11.

### Modifié — nettoyage des règles du superviseur de code

Aucun changement de comportement : sur un corpus de 129 fichiers (stdlib Python, JavaScript et
TypeScript réels, Java et Python synthétiques, fixtures) analysés avec deux jeux de seuils et deux
sélections de lignes modifiées, `check_lines`, `check_blocks` et `check_file` produisent exactement les
mêmes 32 848 constats qu'avant.

- `rules_bugs.check_lines` : les exceptions propres à chaque règle passent dans une table
  (`_SKIP_WHEN`) au lieu d'une cascade de `if`.
- `rules_bugs.check_blocks` : découpée en `_c_family_blocks`, `_catch_findings`,
  `_resource_leak_finding` et `_python_except_blocks`.
- `rules_quality.check_file` : découpée en `_file_findings`, `_form_findings` et
  `_magic_number_finding` ; les seuils en dur deviennent des constantes nommées.

### Modifié — nettoyage interne du superviseur de code

Aucun changement de comportement : 23 scénarios de bout en bout (payloads du hook, rounds anti-boucle,
transcript, état corrompu, `--check`, `--self-test`) donnent la même sortie qu'avant.

- La logique de `resources/supervisor.py` passe dans `resources/supervisor/runner.py`, découpée en
  petites fonctions (`hook_main`, `touched_files`, `log_dir_for`, `cli_main`, `self_test`).
  `supervisor.py` ne garde que le point d'entrée, qui place le moteur sur le chemin d'import : les six
  `# noqa: E402` disparaissent. Un moteur déjà installé doit être réinstallé (le nouveau module
  `runner.py` est copié par l'installateur).
- `llm.review` est découpée (`_build_prompt`, `_run_reviewer`, `_to_finding`).
- Les `except Exception` de `supervisor.py` et de `llm.py` sont restreints aux erreurs attendues ou
  journalisent sur stderr.
- L'empreinte anti-boucle passe de SHA-1 à SHA-256 : les états de session existants sont ignorés une
  fois, sans conséquence.
- `engine.counts` : la variable `res` devient `per_severity` (sans changement de comportement).

### Corrigé — faux positifs du superviseur de code

- `BUG.SUPPRESS` ne se déclenche plus sur un marqueur cité dans une chaîne ou dans un fichier de
  configuration (`# noqa` mentionné par une règle de documentation, par exemple) : il ne vise que les
  vraies suppressions, dans le code ou ses commentaires.
- `CNV.MAGIC_NUMBER` ne s'applique plus aux fichiers de configuration (`yaml`, `json`, `xml`) : leurs
  valeurs sont des données.
- L'auto-test échoue désormais si ces règles se déclenchent sur les fixtures `clean_*`. Un moteur déjà
  installé doit être réinstallé pour en profiter.

### Modifié — rapports du superviseur de code

- Les rapports et l'état anti-boucle s'écrivent désormais dans `<projet>/docs/rapport-supervisor/`
  et non plus dans `<projet>/.claude/supervisor/`. Le dossier porte son propre `.gitignore` (`*`) :
  les rapports ne sont jamais commités. Un moteur déjà installé doit être réinstallé pour en profiter.
- Ajout de `.claude/CLAUDE.md` et `.claude/settings.json` : configuration Claude partagée du dépôt.

### Modifié — restructuration du dépôt

Le dépôt s'appelait `ai-skills-registry` et rangeait tout sous `skills/`, y compris ce qui n'est pas
une skill. Chaque dossier de premier niveau porte désormais **un type d'artefact**, et son nom dit ce
que l'artefact est.

- Dépôt et marketplace renommés `ai-toolkit-registry`. Le nom de la marketplace est le suffixe
  d'installation des plugins : il passe de `@ai-skills-registry` à `@ai-toolkit-registry`, et une
  marketplace déjà ajoutée doit être retirée puis rajoutée.
- Nouvelle arborescence par type : `skills/`, `plugins/`, `agents/`, `commands/`, `hooks/`,
  `instructions/`, `mcp/`, `output-styles/`. Chacun porte un `README.md` qui documente le type, sa
  forme attendue et son installation.
- Le niveau `skills/shared/` est supprimé : la portabilité est déclarée par le champ `compatibility`,
  l'encoder aussi dans le chemin faisait la même information à deux endroits. Les skills vivent
  maintenant sous `skills/<catégorie>/<nom>/`.
- Les dossiers `skills/copilot/`, `skills/chatgpt/` et `skills/opencode/` sont supprimés. Le registre
  cible Claude et ses surfaces ; les autres assistants ne sont plus une dimension du dépôt.
- `schemas/skill.schema.json` devient `schemas/artifact.schema.json` et valide **tous** les types. Le
  champ `kind` devient obligatoire, le champ `compatibility` prend pour valeurs les surfaces Claude
  (`claude-code`, `claude-desktop`, `claude-ai`, `claude-api`), et les champs facultatifs `requires`,
  `homepage` et `replaces` apparaissent.
- `docs/compatibility.md` devient `docs/surfaces.md` : surfaces Claude au lieu d'outils IA.
- Nouveau `docs/install.md` : comment consommer chaque type d'artefact, par surface et par portée.
- Un gabarit par type dans `templates/`.

### Ajouté

- Plugin `code-supervisor` (`plugins/code-supervisor/`) : supervision automatique du code produit par
  un agent Claude Code. Hooks `Stop` et `SubagentStop`, moteur d'analyse statique portable sans
  dépendance (sécurité, bugs introduits, duplication, complexité, nommage, conventions), relecture
  par modèle via `claude -p`, et renvoi de l'agent en correction sur un constat bloquant. Installable
  comme plugin, et installable à la main.
- Le dépôt est une marketplace de plugins Claude Code : `.claude-plugin/marketplace.json` à la
  racine.
- Outillage du dépôt : `tools/validate.py` (métadonnées contre schéma, cohérence `kind` / chemin /
  `name` / `category`, fichiers obligatoires, front matter synchronisé avec `metadata.yaml`,
  manifestes de plugin et marketplace, absence de chemin absolu et de secret, index à jour) avec son
  `--self-test`, et `tools/generate_index.py` qui produit `INDEX.md`.
- `INDEX.md` : catalogue généré de tous les artefacts, par type.
- Workflow GitHub `validate` : auto-test du validateur, validation du registre, vérification de
  l'index et auto-tests des moteurs livrés, sur chaque pull request.
- Skill `generate-windows-exe` (`skills/development/generate-windows-exe/`) : génération d'un
  exécutable Windows via Inno Setup ou jpackage, avec un driver PowerShell reproductible.

### Déplacé

- `skills/shared/development/java-code-review/` → `skills/development/java-code-review/` (version
  1.1.0 : métadonnées au nouveau schéma)
- `skills/shared/development/generate-windows-exe/` → `skills/development/generate-windows-exe/`
  (version 1.1.0 : métadonnées au nouveau schéma)
- `skills/claude/code-supervisor/` → `plugins/code-supervisor/`

### Corrigé — revue par modèle du superviseur de code sous Windows

- Le prompt de la revue passe par l'entrée standard de `claude -p` et non plus en argument : un diff
  de plus de 30 000 caractères dépassait la limite de ligne de commande de Windows
  (`WinError 206`) et la revue LLM était indisponible. Un moteur déjà installé doit être réinstallé
  pour en profiter.

---

## [0.1.0] - 2026-07-02

### Ajouté

- Création de l'architecture initiale du registre de skills IA
- Structure de dossiers : `skills/`, `docs/`, `schemas/`, `templates/`, `tools/`
- Schéma JSON de validation des métadonnées (`schemas/skill.schema.json`)
- Template de skill réutilisable (`templates/skill-template/`)
- Skill d'exemple : `skills/shared/development/java-code-review/`
- Documentation principale : `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`
- Documentation technique : `docs/architecture.md`, `docs/conventions.md`, `docs/compatibility.md`, `docs/contributing.md`
- Modèles GitHub : templates d'issues et de pull request
- Fichiers de configuration Git : `.gitignore`, `.editorconfig`, `.gitattributes`
- Licence MIT

[0.1.0]: https://github.com/FTurleque/ai-skills-registry/releases/tag/v0.1.0
