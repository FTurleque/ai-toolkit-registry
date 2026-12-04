# Code Supervisor

Un garde-fou qui se declenche **tout seul, dans n'importe quel projet**, des qu'un agent a fini
d'ecrire du code. Il relit ce qui vient d'etre modifie et, si quelque chose cloche, **renvoie
l'agent corriger avant qu'il ne rende la main**.

---

## Ce que c'est, exactement

**Ce n'est pas une skill : c'est un plugin.** Il vit sous `plugins/`, et le registre separe les
deux pour cette raison : une skill est un fichier d'instructions que Claude lit quand il en a
besoin, un plugin est un paquet qui branche du code sur des evenements de l'outil.

Un plugin Claude Code est un paquet qui peut livrer plusieurs sortes de composants. Celui-ci en
livre trois, plus son moteur :

| Fichier | Ce que c'est | Qui le declenche |
|---|---|---|
| `hooks/hooks.json` | **le coeur** — la partie automatique | Claude Code lui-meme, a la fin de chaque reponse d'agent (`Stop`) et de chaque sous-agent (`SubagentStop`) |
| `agents/code-supervisor.md` | un sous-agent de relecture | vous, quand vous l'appelez |
| `SKILL.md` | la procedure de relecture, en instructions | vous via `/code-supervisor`, ou Claude quand la tache s'y prete |
| `resources/` | le moteur Python : analyse statique, relecture par modele, rapport | les trois composants ci-dessus |

Le `SKILL.md` est la porte d'entree manuelle : il decrit la procedure de relecture, pour quand vous
voulez un verdict a la demande. Mais ce n'est pas lui qui fait tourner le superviseur : c'est le
hook.

Specifique a Claude Code, donc, et non portable vers un autre assistant : les hooks et les
sous-agents sont des mecanismes propres a l'outil.

---

## Comment ca se branche

1. Vous lancez les deux commandes d'installation ci-dessous.
2. Claude Code copie le plugin dans son propre dossier de plugins, lit `hooks/hooks.json`, et
   enregistre deux abonnements : « a la fin d'une reponse d'agent, executer
   `python <plugin>/resources/supervisor.py` ».
3. A partir de la, plus rien a faire. Dans **tous** vos projets, chaque fois qu'un agent finit
   d'ecrire du code et s'apprete a rendre la main, Claude Code lance le script, lui passe le
   contexte de la session sur l'entree standard, et attend sa reponse.
4. Si le script repond « bloque », l'agent ne rend pas la main : il recoit la liste des corrections
   a faire et repart au travail. Sinon, les constats non bloquants sont injectes dans son contexte
   et un rapport est ecrit sur disque.

Votre `settings.json` n'est pas modifie : c'est le plugin qui porte la declaration des hooks.
Pour verifier que tout est en place : `claude plugin list` puis `claude plugin details
code-supervisor`.

### Les trois usages, par ordre d'importance

| Usage | Ce que vous faites | Ce que vous voyez |
|---|---|---|
| **Passif** (la raison d'etre) | rien | une ligne d'etat : « Superviseur de code : 3 fichier(s) relu(s), 1 critical — agent renvoye en correction », et l'agent qui corrige de lui-meme |
| **A la demande** | `@code-supervisor:code-supervisor relis mes modifications` | le verdict dans la conversation |
| **En ligne de commande** | `python <plugin>/resources/supervisor.py --check` | le rapport sur la sortie standard, utile avant un commit |

---

## Ce qu'il surveille

| Domaine | Exemples de controles |
|---|---|
| Securite | secrets en dur, injection SQL ou de commande, deserialisation non sure, crypto faible, TLS desactive, secrets dans les journaux, XXE, CSRF desactive |
| Bugs introduits | exception avalee, comparaison de chaines par reference, ressource non fermee, modification d'une collection pendant son parcours, `Optional.get()` sans garde, division par zero, montant en `double`, formateur de date statique, comparaison a NaN |
| Duplication | bloc reecrit ailleurs dans le diff **ou deja present dans le depot** |
| Complexite | complexite cyclomatique, longueur de methode et de fichier, imbrication, nombre de parametres, conditions a rallonge |
| Nommage | noms vides de sens (`data`, `tmp`, `truc`), abreviations, noms numerotes, `get*` qui ecrit ou ne retourne rien, verbe passe-partout (`doStuff`), casse non conforme |
| Conventions | imports generiques ou inutilises, code commente, nombres magiques, indentation mixte, TODO laisses, **neutralisation d'un controle qualite** (`@SuppressWarnings`, `// NOSONAR`, `# noqa`, test desactive) |

Analyse structurelle : Java, Kotlin, Scala, JS/TS, C#, Go, Rust, Swift, C/C++, PHP, Groovy, Dart,
Python. Les autres fichiers reconnus passent par les controles de securite et de forme.

---

## Comment ca marche

```text
agent termine sa reponse
        |
        v
hook Stop / SubagentStop  -->  resources/supervisor.py
                                 |
                                 |- racine : le depot du projet ou un de ses worktrees, rien d'autre
                                 |- perimetre : git status + commits depuis la derniere passe de la session
                                 |- lignes modifiees : git diff -U0
                                 |- couche 1 : analyse statique portable, sans dependance
                                 |- couche 2 : relecture par modele (claude -p isole du depot relu)
                                 v
                        CRITICAL ?  --oui-->  decision "block" + consignes  -->  l'agent corrige
                             |
                             non
                             v
                      avertissement non bloquant dans le contexte + rapport ecrit
```

Deux couches, parce qu'elles ne savent pas les memes choses. La couche statique est deterministe
et gratuite : elle mesure ce qui se mesure. La couche modele juge ce qui ne se mesure pas — est-ce
que ce nom decrit vraiment la chose, est-ce que ce diff casse un appelant, est-ce que ca reinvente
ce qui existe deja dans le depot.

---

## Ce qui est de confiance

Votre configuration (`~/.claude`) et celle livree avec le plugin sont de confiance. Le depot relu ne l'est pas :
un worktree peut porter la branche d'un inconnu.

| Sujet | Regle |
|---|---|
| Depot supervise | le projet de la session (`CLAUDE_PROJECT_DIR`) et ses worktrees. Le hook compare leur dossier git commun avant tout `git status`, `git diff`, lecture de configuration ou ecriture de rapport. Depuis un autre depot (clone, sous-module, depot imbrique), c'est le projet qui est supervise. Sans `CLAUDE_PROJECT_DIR`, le hook ne fait rien |
| Projet hors depot Git | le dossier du projet est relu d'apres les fichiers ecrits pendant la session ; aucun depot qu'il contient n'est interroge |
| Relecteur | `claude -p` lance depuis `~/.claude/code-supervisor/reviewer`, avec vos seuls reglages (`--setting-sources user`), sans hook, sans serveur MCP, avec `Read`, `Grep` et `Glob` seulement. Le depot relu lui est ouvert en lecture : ni ses reglages, ni ses skills, ni son `CLAUDE.md` ne sont charges. Vos regles `permissions.allow` s'appliquent : sans regle qui l'elargisse, il ne lit que ce depot et son propre dossier |
| git | `core.fsmonitor`, les hooks git, `diff.external`, les pilotes `diff` et `textconv`, l'ouverture des depots imbriques et l'ecriture opportuniste de l'index sont coupes a chaque appel. Les filtres `clean` de la configuration git d'un depot ne peuvent pas l'etre : c'est la regle du depot supervise qui les tient a distance |
| Programmes | `git` (sous Windows, un `git.exe`) et `claude` sont cherches dans les entrees absolues du `PATH`, jamais dans le dossier courant. `llm.cli` est un nom de programme ou un chemin absolu |
| Liens et fichiers lus | un lien du depot qui sort de la racine n'est ni relu ni donne au relecteur, et un lien depose dans le dossier de rapport n'est pas suivi a l'ecriture. `llm.convention_files` ne lit ni hors de la racine ni sous `.git` |

**La configuration git du projet reste la votre** : ses filtres `clean` s'executent a chaque `git status` ou
`git diff`. Ne travaillez pas dans un dossier dont le `.git` ne vient pas de vous (archive recue, copie d'un autre
poste) ; un depot que vous avez clone vous-meme n'en apporte pas.

**`--check` s'execute dans le depot que vous designez** : `CLAUDE_PROJECT_DIR`, ou a defaut le dossier courant. Les
regles ci-dessus s'appliquent, sauf celle du depot supervise : aucun depot n'est ecarte, c'est vous qui choisissez.

---

## Installation

Deux voies. La voie plugin est la voie normale ; l'installation manuelle existe pour les
environnements ou les plugins ne sont pas disponibles.

### Voie 1 — plugin Claude Code (recommandee)

```bash
# depuis GitHub
claude plugin marketplace add FTurleque/ai-toolkit-registry
claude plugin install code-supervisor@ai-toolkit-registry

# ou depuis un clone local, pour tester avant publication
claude plugin marketplace add ./ai-toolkit-registry
claude plugin install code-supervisor@ai-toolkit-registry
```

Verifier :

```bash
claude plugin list
claude plugin details code-supervisor
```

Mettre a jour, retirer :

```bash
claude plugin update code-supervisor@ai-toolkit-registry
claude plugin uninstall code-supervisor@ai-toolkit-registry
```

Rien n'est ecrit dans votre `settings.json` : les hooks sont declares par le plugin, dans
`hooks/hooks.json`.

**Prerequis** : `python` doit etre resolvable dans le PATH du shell qui lance le hook. Le hook est
declare en forme shell (`command`) : `python "${CLAUDE_PLUGIN_ROOT}/resources/supervisor.py"`.
Claude Code passe cette chaine a `sh -c` sous Linux et macOS, a Git Bash sous Windows, ou a
PowerShell si Git Bash est absent ; les guillemets doubles couvrent un chemin avec espaces ou
accents dans les trois shells. La forme exec (`args`) n'est pas utilisee : la version minimale
de Claude Code qui la prend en charge n'est pas documentee. Il n'y a pas de repli vers `python3` :
sur une distribution Linux ou seul `python3` existe, installer `python-is-python3` ou utiliser
l'installation manuelle, qui detecte l'interpreteur.

### Voie 2 — installation manuelle dans `~/.claude`

```powershell
# Windows
cd plugins\code-supervisor\resources
.\install.ps1
```

```bash
# Linux / macOS
cd plugins/code-supervisor/resources
./install.sh
```

L'installateur copie le moteur dans `~/.claude/`, declare les hooks `Stop` et `SubagentStop` dans
`~/.claude/settings.json` **sans toucher a ce qui s'y trouve deja** (sauvegarde en
`settings.json.bak`), puis lance l'auto-test. Relancer l'installateur est sans danger.

```bash
python install.py --project /chemin/du/projet   # limiter a un projet
./install.sh --uninstall                        # desinstaller
```

---

## Usage manuel

```bash
python <racine>/resources/supervisor.py --check                  # relit les fichiers modifies
python <racine>/resources/supervisor.py --check --llm            # avec la relecture par modele
python <racine>/resources/supervisor.py --check src/Foo.java     # un fichier precis
python <racine>/resources/supervisor.py --self-test              # verifie le moteur
```

`<racine>` est le dossier du plugin installe, ou `~/.claude` apres une installation manuelle.

Depuis une session Claude Code :

- skill : `/code-supervisor` — la procedure de relecture complete
- sous-agent, installation plugin : `@code-supervisor:code-supervisor relis mes modifications`
- sous-agent, installation manuelle : `@code-supervisor relis mes modifications`

---

## Reglages

Fusion du plus general au plus specifique : valeurs du code, `supervisor.config.json` livre a cote
du moteur, `~/.claude/supervisor.config.json`, puis `<projet>/.claude/supervisor.config.json`
(ou `<projet>/.supervisor.json`).

`<projet>` designe la **racine supervisee** : la racine Git du dossier courant de la session quand c'est un
worktree du depot du projet, sinon celle de `CLAUDE_PROJECT_DIR` (ou ce dossier lui-meme hors depot Git). Une
session qui travaille dans un sous-dossier lit la meme configuration, ecrit dans le meme dossier de rapport et
retrouve le meme etat.

> **Securite.** La configuration du **projet** ne peut pas fixer `external_tools`, `llm.cli`
> ni `log_dir` (ils designent un programme a lancer ou un emplacement d'ecriture libre). Ces cles sont
> ignorees, avec un avertissement sur la sortie d'erreur ; declarez-les dans
> `~/.claude/supervisor.config.json` si c'est voulu. Elle ne peut pas non plus rallumer ce que vous coupez :
> `enabled: false` et `llm.enabled: false`, dans votre configuration ou celle du moteur, l'emportent. Les autres
> reglages, `llm.on_subagent_stop`, `llm.code_files_only` et `llm.min_changed_lines` compris, restent
> surchargeables projet par projet.
>
> **Pourquoi un shell pour `external_tools`.** La commande est la votre, ecrite dans votre configuration :
> meme confiance que la commande du hook dans `settings.json`. Elle est lancee par un shell (`&&`, redirections
> et variables fonctionnent), et le moteur ne change pas cela a dessein : sous Windows, `npx` et `mvn` sont des
> scripts `.cmd` que `cmd.exe` interprete de toute facon, avec ou sans liste d'arguments (mesure : un nom
> `a&ver` y execute `ver`). Ce qui vient du depot supervise, les noms de fichiers, est cite par le moteur ;
> sous Windows, un nom contenant `"%^&|<>!` ou un caractere de controle n'est pas passe a l'outil, et
> l'auto-test verifie de bout en bout qu'aucun nom de fichier n'execute de commande.

| Cle | Effet |
|---|---|
| `block_on_severity` | severites qui renvoient l'agent au travail. `["CRITICAL"]` par defaut ; `["CRITICAL","MAJOR"]` pour serrer, `[]` pour un mode purement consultatif |
| `never_block_categories` | categories qui n'arretent jamais l'agent, ex. `["nommage","convention"]` |
| `max_block_rounds` | nombre maximal de renvois pour un **meme** lot de problemes (3). Au-dela, avertissement sans blocage |
| `thresholds` | tous les seuils : complexite, longueur, parametres, imbrication, taille du bloc duplique |
| `llm.enabled`, `llm.model` | couche modele : la couper, ou changer de modele (`sonnet` par defaut). `llm.model` n'accepte qu'un nom de modele (lettres, chiffres, `. _ : / @ [ ] -`), sinon le defaut s'applique avec un avertissement |
| `llm.convention_files` | fichiers de conventions donnes au relecteur (les trois premiers qui existent). Chemins sous la racine supervisee et hors de `.git` seulement : tout autre, liens symboliques resolus, est ignore avec un avertissement |
| `llm.timeout_seconds` | delai de la revue par modele (180 s). Avec `time_budget_seconds` (45 s), il doit rester sous le timeout du hook, 300 s : au-dela, Claude Code interrompt le hook et la passe ne rend rien. Un depassement est annonce dans le verdict (« delai de N s depasse ») |
| `llm.min_changed_lines` | pas de revue par modele sous ce nombre de lignes modifiees, un fichier nouveau comptant en entier. `0` par defaut : revue a chaque passe |
| `llm.code_files_only` | `true` : pas de revue par modele quand aucun fichier relu n'est dans un langage a analyse structurelle (un diff de JSON, YAML ou SQL seul). `false` par defaut |
| `llm.on_subagent_stop` | `false` : analyse statique seule a la fin d'un sous-agent (`SubagentStop`), revue complete a la fin de l'agent principal. `true` par defaut |
| `external_tools` | outils a appeler (ruff, eslint, checkstyle). **Vide par defaut** : rien ne s'execute sans declaration explicite, aucun build ni CI n'est declenche par surprise. **Honore uniquement depuis la configuration utilisateur ou celle du moteur, jamais depuis un projet.** Des exemples prets a copier sont dans le fichier |
| `quiet_paths` | chemins ou le superviseur se tait |
| `accepted_findings` | constats precis que le projet ecarte en ecrivant pourquoi ils sont faux : une liste d'entrees `{"rule", "path", "symbol", "reason"}`. `path` est un chemin relatif a la racine Git ou un motif comme `exclude`, `symbol` (facultatif) le symbole du constat, ex. `Classe.methode`, et `reason` est obligatoire : une entree sans raison n'ecarte rien et est signalee. Le message et le rapport disent combien de constats sont acceptes, le rapport avec leur raison. Une entree dont un fichier a ete relu sans qu'elle ecarte rien devient un constat MINOR `SUP.STALE_ACCEPTANCE` ; une entree pour un fichier non relu n'est pas jugee. **Admis dans la configuration du projet** : la cle ne peut que retirer des constats |
| `log_subdir` | sous-dossier des rapports et de l'etat, relatif a la racine Git (`docs/rapport-supervisor` par defaut). **Admis dans la configuration du projet**, confine sous sa racine : un chemin absolu, avec lecteur, `..`, `.git` ou caractere de motif, ou qui sort de la racine par un lien symbolique, est refuse avec un avertissement et le defaut s'applique ; si le defaut sort lui-meme de la racine par un lien, les rapports vont dans `<temp>/code-supervisor/<empreinte de la racine>`. Les rapports y sont exclus de la relecture |
| `enabled` | `false` pour tout desactiver sans desinstaller |

Variables d'environnement : `SUPERVISOR_NO_LLM=1` coupe la couche modele pour une execution,
`SUPERVISOR_LOG_DIR` deplace les rapports, `CLAUDE_CODE_STOP_HOOK_BLOCK_CAP` releve le plafond de
blocages de Claude Code (8 par defaut).

Quand l'un de ces trois reglages saute la revue, le verdict le dit, par exemple « analyse statique seule :
revue LLM non demandee sur SubagentStop (llm.on_subagent_stop) ».

### Ce que coute une passe

Le hook ne fait rien tant qu'aucun fichier n'a change depuis la passe precedente. Des qu'il en trouve, il fait
l'analyse statique, puis une revue par `claude -p`, a chaque `Stop` comme a chaque `SubagentStop`. Mesures :

| Mesure | Valeur |
|---|---|
| Duree d'une passe, sur 526 passes de trois projets | mediane 20 s, 9 sur 10 sous 26 s |
| Cout d'une revue avec `haiku`, diff de 8 lignes (suite `llm` des tests) | 0,06 a 0,07 USD, 126 000 a 170 000 jetons en entree |
| Passes sans fichier dans un langage a analyse structurelle (JSON, YAML, SQL seuls) | 19 a 27 % selon le projet |

Le volume en entree vient du contexte de `claude -p` et des fichiers que le relecteur lit, pas du diff : une
revue coute a peu pres autant pour 3 lignes que pour 300. Le cout avec `sonnet`, le modele par defaut, n'a pas
ete mesure ; il est plus eleve par jeton. Pour reduire le nombre d'appels, dans `~/.claude/supervisor.config.json` :

```json
{ "llm": { "code_files_only": true, "on_subagent_stop": false } }
```

---

## Garde-fous

- **Pas de boucle.** Le drapeau `stop_hook_active` est respecte, et un meme lot de problemes ne
  peut renvoyer l'agent que `max_block_rounds` fois : ensuite il est signale sans blocage.
- **Pas de recursion.** Le relecteur est lance avec les hooks desactives et une variable de garde.
- **Rien du depot relu ne s'execute**, hors de ce que font les outils que vous declarez (`external_tools`). Voir
  [Ce qui est de confiance](#ce-qui-est-de-confiance).
- **Pas de jugement sur du code non touche.** Seules les lignes du diff sont evaluees, plus les
  fonctions qui les contiennent. Un fichier nouveau est lu en entier.
- **Pas de relecture du deja relu.** Le superviseur retient, par session, le commit de la derniere
  passe et l'empreinte du contenu des fichiers relus sans blocage : un fichier inchange depuis, commite
  entre-temps ou non, n'est pas relu. Un fichier qui portait un point bloquant l'est a la passe suivante.
  A la premiere passe d'une session, la base est le dernier commit anterieur au debut du transcript.
- **Une revue par modele absente se voit.** Si `claude -p` echoue (session expiree, quota, modele refuse),
  le message du CLI est repris dans le verdict, qui se dit « analyse statique seule » au lieu d'annoncer
  une relecture complete. Pour une session expiree : `claude` puis `/login` dans un terminal.
- **Pas de contournement.** Neutraliser un avertissement ou desactiver un test pour faire taire un
  controle est lui-meme signale comme un defaut.
- **Budget borne.** 45 s d'analyse statique par defaut, 60 fichiers au plus, corpus de duplication
  plafonne. Au-dela, le superviseur rend ce qu'il a.
- **Degradation propre.** Pas de depot git, pas de CLI `claude`, fichier illisible, outil absent :
  il fait ce qu'il peut et ne bloque jamais la session sur une erreur interne.

---

## Rapports

Chaque passage ecrit `<projet>/<log_subdir>/rapport-<horodatage>.md` (par defaut
`<projet>/docs/rapport-supervisor/`) : constats par
categorie, fichiers relus, verdict. L'etat anti-boucle de la session est dans
`state-<session>.json`. Le dossier contient son propre `.gitignore` (`*`) : les rapports ne sont
jamais commites et le `.gitignore` du projet supervise reste intact.

Pour ranger les rapports d'un projet ailleurs sous sa racine, versionner dans
`<projet>/.claude/supervisor.config.json` :

```json
{ "log_subdir": "docs/project/rapport-supervisor" }
```

Priorite : `log_dir` (configuration utilisateur ou du moteur, chemin libre), puis
`SUPERVISOR_LOG_DIR`, puis `<projet>/<log_subdir>`.

---

## Limites connues

- **Expressions regulieres, pas d'arbre syntaxique.** L'extraction des fonctions et les regles par bloc
  lisent le texte ligne a ligne. Un corps-expression ecrit sur plusieurs lignes (`fun total() = a +` puis
  `b` en Kotlin) n'est compte que sur sa premiere ligne ; un litteral ou un appel coupe sur plusieurs lignes
  n'est vu que morceau par morceau.
- **Parametres.** Un `<` et un `>` ne forment une paire que s'ils se repondent : deux comparaisons de valeurs
  par defaut qui s'ecrivent sans blancs (`debut=a<b, fin=c>d`) sont lues comme un seul parametre. Un `<` entre
  deux blancs, ou devant un nombre negatif, n'ouvre un generique qu'apres un nom en `PascalCase` ou qualifie
  par `::`, et devant une liste de types fermee a moins de 200 caracteres, faite de noms et de `. , : ? * & | [ ]`,
  dont le `>` final n'est suivi ni d'un nombre, ni d'un litteral, ni de `-` ou `!`. Sinon il compare :
  `vector < int, alloc >` ou `x: T < string, number >` sont decoupes a leurs virgules. A l'inverse,
  `Max < limit, size > count` parmi les arguments d'un appel a rappel se lit comme un seul argument. Un rappel a
  fleche mesure sous le nom de l'appele a pour parametres les arguments de l'appel jusqu'a sa fleche. En
  Python, les separateurs `*` et `/` comptent comme des parametres.
- **Annotations SAL.** En C et C++, `_Xxx_(...)` est efface avant la lecture des fonctions : une fonction ainsi
  nommee n'est pas vue. Les annotations de l'ancienne forme (`__success(`, `__drv_when(`) ne sont pas
  reconnues.
- **Appels et signatures sans `;`** (JavaScript, TypeScript, Go, Kotlin, Swift). Un appel suivi d'une `{` ou
  d'une `=>` dans la meme instruction (`return creer({`, `if valide(x) {` en Go, Rust et Swift) est lu comme une
  fonction au nom de l'appele. En TypeScript, une signature sans corps dont le type de retour contient une
  accolade (`lire(): { code: number }`) est comptee comme une fonction d'une ligne. En Kotlin et Swift, une
  signature `fun` ou `func` sans corps (interface, protocole) s'etend jusqu'a l'accolade suivante. En Scala et
  Groovy, un appel peut etre pris pour une fonction. En Swift, `class func` est lu comme une classe : la
  fonction n'est pas vue.
- **Formes de declaration non vues.** En JavaScript et TypeScript, une fonction affectee n'est lue que sous la
  forme d'une constante ou d'une variable flechee (`const`, `let`, `var`) : ni `const f = function () {`, ni
  propriete flechee de classe ou d'objet (`traiter = (evenement) => {`). Une fleche sans accolades dont la
  premiere ligne s'acheve sur une ouvrante (`=> (`, `=> envoyer({`) va jusqu'a la fermante de cette paire ; sinon
  elle est lue jusqu'a cette seule ligne (chaine d'appels ou ternaire poursuivis ensuite). Une fonction generique
  est lue en Go, Swift et TypeScript, pas en C# ni en Rust. Annotations sur la ligne de la declaration : lues en
  Java et, devant `fun`, en Kotlin, pas en Swift (`@objc func`), en TypeScript, ni quand leurs arguments courent
  sur plusieurs lignes. Une methode Java generique sans modificateur (`<T> T lire(`), une definition C++
  qualifiee (`Classe::methode(`) et un nom Kotlin entre accents graves ne sont pas vus. Une fonction generique,
  un `init?`, une extension Kotlin ou une declaration annotee n'est lue qu'avec son corps. Sans parametres de
  type, un type de retour TypeScript qui contient une accolade avant le corps (`? { code: number }`) arrete la
  fonction a cette accolade.
- **Noms partages avec un mot-cle.** Une fonction nommee `match`, `and`, `or`, `assert` ou `lambda` n'est lue que
  si sa ligne la declare : mot `fun`, `func`, `fn`, `def` ou `function`, obligatoire en Go, Kotlin, PHP, Rust,
  Scala et Swift ; ailleurs un type ou un modificateur devant le nom, et son corps. En Go, JavaScript, Kotlin,
  Swift et TypeScript, une signature de ce nom sans corps n'est pas lue. Une methode JavaScript ou TypeScript de
  ce nom ouvre son accolade ou son type de retour sur la ligne de la `)`.
- **Litteraux JavaScript et TypeScript.** Les expressions regulieres ne sont pas reconnues. Un guillemet sans
  fermante sur sa ligne n'ouvre pas de chaine ; hors chaine, une barre oblique inverse ne neutralise qu'une
  barre (`/` ou `\`), un guillemet ou un accent grave qui la suit. Une accolade ou un accent grave nus dans une
  expression reguliere comptent encore (`/[&<>"'`=]/g` ouvre un gabarit) et peuvent masquer la suite. En texte
  JSX, `/*` ouvre un commentaire. Une valeur d'attribut sur plusieurs lignes n'est reconnue que collee a `nom=`,
  avec une fermante suivie d'un blanc, de `/`, de `>` ou d'une fin de ligne.
- **Types TypeScript et duplication.** La duplication ecarte les interfaces et les types objet (`type X = {`)
  dont l'accolade ouvre sur la ligne de la declaration ; les autres formes de type restent comparees.
- **Gardes reconnues localement.** `BUG.DIV_ZERO` ne regarde que les diviseurs nommes `size()`, `length`,
  `count`, `total` ou `n`, et ne reconnait qu'un test sur le diviseur lui-meme dans la meme fonction. En
  JavaScript et TypeScript, seule une barre qui suit un operande est lue comme une division ; une expression
  reguliere placee apres une parenthese fermante (`if (ok) /count/.test(x)`) reste confondue avec une division.
- **Origine des valeurs inconnue.** `SEC.SQL_CONCAT` (variante hors appel d'execution, MAJOR) signale toute
  concatenation apres un litteral qui contient un mot SQL, constante ou message d'erreur compris : la regle
  ne sait pas d'ou vient la valeur concatenee.
- **Fichiers de donnees.** JSON, YAML ou XML passent par les controles de forme : un fichier de donnees aux
  longues lignes produit une serie de MINOR « ligne trop longue ».
- **Tests de caracterisation.** Les suites `hook`, `rules` et `install` figent le comportement, defauts
  compris. Seule `precision` affirme un resultat (aucun CRITICAL sur du code propre), et seulement sur les
  motifs de son corpus.
- **Couche modele testee sur option.** La suite `llm` (`SUPERVISOR_LLM_IT=1`) l'exerce avec le vrai CLI,
  et la suite `isolation` (`SUPERVISOR_CLI_IT=1`) verifie sans appel au modele ce que le relecteur charge du
  depot ; la CI ne lance ni l'une ni l'autre, et une reponse de modele varie d'un passage a l'autre. Une mise a
  jour de Claude Code est le moment de relancer `isolation`.
- **Le relecteur lit un contenu non fiable.** Un diff peut contenir des consignes adressees au modele. Elles ne
  lui donnent aucun outil de plus, mais elles peuvent fausser son verdict.
- **`external_tools` s'execute dans le depot supervise.** Un linter y charge la configuration, les greffons et les
  dependances du depot : n'en declarez pas si vous relisez du code que vous n'executeriez pas. Sous Windows, un
  programme nomme sans chemin est pris dans le `PATH` ; un script du depot se designe par `.\outil`.
- **`--check` sans chemin appelle aussi le modele**, meme sans `--llm` ; `SUPERVISOR_NO_LLM=1` l'evite.

---

## Verifications effectuees

| Verification | Resultat |
|---|---|
| Auto-test sur fixtures fautives | les 11 regles attendues se declenchent |
| Bruit sur 10 fichiers reels d'un projet Java (~2 000 lignes) | 21 constats, 0 critical, 4 major tous plausibles |
| Anti-boucle sur 5 passes du meme lot | blocage 3 fois, puis avertissement, stable |
| Gardes `stop_hook_active`, anti-recursion, hors depot git, auto-supervision | sortie vide, aucun effet |
| Chaine de bout en bout avec la couche modele | suite `llm`, vrai CLI et `haiku` : bug detecte, diff propre sans CRITICAL, session absente, delai depasse et sortie non JSON sans blocage |
| Frontiere de confiance | suite `security` : depots jetables a temoins inoffensifs, aucun temoin execute. Suite `isolation`, Windows et Claude Code 2.1.292 : rien du depot relu n'est charge par le relecteur |
| Fonctions generiques en Go et TypeScript | 341 extractions TypeScript ajoutees, toutes aux bornes du compilateur TypeScript ; 189 extractions Go aux bornes que donne la mise en forme `gofmt`. Swift : verifie sur le corpus seulement |
| Constantes flechees, annotations Java, extensions Kotlin | 12 871 extractions JavaScript et TypeScript ajoutees, comparees au compilateur TypeScript : toutes des fonctions reelles, 12 640 aux bornes exactes, aucune fin au-dela de la fin reelle. 1 953 extractions Java, toutes exactes selon `javac` |
| CRITICAL en usage reel (526 passes, trois projets) | 67 constats distincts relus : faux positifs corriges dans six motifs, cas de corpus pour chacun |
| Justesse des CRITICAL | suite `precision` : aucun CRITICAL sur 8 fichiers propres en six langages |
| Extraction des fonctions JavaScript et TypeScript sans `;` | 212 fichiers `.js`, `.mjs` et `.ts` d'un projet, compares au compilateur TypeScript : aucune fonction nommee perdue, 95 % des extractions aux bornes exactes. `.jsx` et `.tsx` : non verifies sur du code reel |
| Surfaces | exerce dans Claude Code seulement (installation manuelle, onglet Code de l'application de bureau compris). Non declarees : `claude-desktop` (mode Cowork), `claude-ai` et `claude-api`, ou les hooks ne s'executent pas |

---

## Structure

```text
code-supervisor/
├── .claude-plugin/plugin.json   manifeste du plugin
├── hooks/hooks.json             declaration des hooks Stop et SubagentStop
├── agents/code-supervisor.md    sous-agent de relecture a la demande
├── SKILL.md                     instructions du skill (registre + skill du plugin)
├── metadata.yaml                metadonnees du registre
├── README.md                    ce fichier
├── examples/example.md          un diff fautif, le verdict, le message a l'agent
├── tests/                       tests de caracterisation du moteur (voir tests/README.md)
└── resources/
    ├── supervisor.py            point d'entree : place le moteur sur le chemin d'import et delegue
    ├── supervisor/              moteur
    │   ├── runner.py            hook, mode manuel, auto-test, etat anti-boucle
    │   ├── model.py             constat, severites, deduplication
    │   ├── source.py            langages, nettoyage, extraction des fonctions, diff git
    │   ├── bodyless.py          corps qui suit une signature, ou appel et signature sans corps
    │   ├── declarations.py      parametres de type, `init?`, annotations et recepteurs qui cachent une declaration
    │   ├── arrows.py            constantes flechees JavaScript et TypeScript
    │   ├── reserved_names.py    fonctions dont le nom est aussi un mot-cle ou un appel courant
    │   ├── positions.py         parametres, parenthese et accolade fermantes, numero de ligne
    │   ├── line_rules.py        parcours par ligne commun aux regles de securite et de bugs
    │   ├── rules_security.py    secrets, injections, crypto, configuration dangereuse
    │   ├── rules_bugs.py        bugs probables, par ligne, par bloc, par fonction
    │   ├── rules_quality.py     complexite, taille, imbrication, conventions de forme
    │   ├── rules_naming.py      pertinence des noms
    │   ├── rules_duplication.py empreintes de fenetres de lignes normalisees
    │   ├── engine.py            orchestration, outils externes, verdict
    │   ├── llm.py               relecture par modele
    │   └── report.py            message a l'agent, message utilisateur, rapport
    ├── supervisor.config.json   reglages par defaut, commentes
    ├── fixtures/                code volontairement fautif, pour l'auto-test
    └── install.py / .ps1 / .sh  installation manuelle, mise a jour, desinstallation
```

---

## Voir aussi

- [`java-code-review`](../../skills/development/java-code-review/README.md) — grille de revue Java
  pensee pour une relecture humaine exhaustive. Complementaire : ce skill-ci cible le diff d'une
  session agent, celui-la une revue de fond.
