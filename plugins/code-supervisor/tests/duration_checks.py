"""Duree de lecture : une entree qui s'allonge ne doit pas manger le delai du hook.

La suite affirme la lecture attendue et un plafond large. Une lecture lineaire de ces entrees prend quelques
dixiemes de seconde au plus, une lecture quadratique des dizaines de secondes : le plafond ne mesure pas la vitesse
de la machine.

Deux familles : la lecture des arguments d'un appel (`positions`), et l'extraction des fonctions (`source`) d'un
fichier dont une ligne porte une longue suite de blancs, ce que devient un long commentaire une fois neutralise."""
from __future__ import annotations

import sys
import time
from typing import Callable, List, NamedTuple, Optional, Tuple

BUDGET_SECONDS = 5.0
_COMMENT_LENGTH = 60000


class _Case(NamedTuple):
    """Texte qui suit un `appel(`, et nombre d'arguments lus jusqu'a la fleche d'un rappel (None : aucun)."""
    title: str
    text: str
    arguments: Optional[int]


def _cases() -> List[_Case]:
    entries = ",".join("cle%d:e=>e" % number for number in range(8000))
    return [
        # Le `<` sans blancs reste sans `>` : chaque fleche qui suit est examinee.
        _Case("8000 fleches apres un `<` ouvert", "i<n,{%s});" % entries, None),
        # Le meme `<` sous une pile de paires ouvertes.
        _Case("32000 fleches apres un `<` ouvert sous 32000 accolades",
              "{" * 32000 + "i<n," + "e=>e," * 32000, None),
        # La `}` abandonne les `<` : leurs virgules reviennent a l'appel, le rappel qui suit les compte.
        _Case("80000 `<` abandonnes avant un rappel", "a<b," * 80000 + "}e=>1)", 80001),
    ]


class _File(NamedTuple):
    """Fichier a lire, et fonctions attendues : (nom qualifie, parametres)."""
    title: str
    path: str
    text: str
    functions: List[Tuple[str, List[str]]]


def _files() -> List[_File]:
    comment = "/*%s*/" % ("x" * _COMMENT_LENGTH)
    return [
        # Une ligne de blancs seuls ; la classe qui la suit reste reconnue derriere ses propres blancs.
        _File("long commentaire seul sur sa ligne", "panier.js",
              "%s\n/* panier */ class Panier {\n  total(prix) {\n  }\n}\n" % comment, [("Panier.total", ["prix"])]),
        # Les blancs suivent un mot, qui peut ouvrir le type de retour d'une signature.
        _File("long commentaire en fin de ligne", "Compte.java",
              "return%s\nint solde(int taux) {\n}\n" % comment, [("solde", ["int taux"])]),
    ]


def _timed(title: str, text: str, read: Callable[[], object], expected: object) -> List[str]:
    """Problemes d'une lecture de `text` : resultat inattendu, ou duree au-dela du plafond."""
    started = time.perf_counter()
    observed = read()
    elapsed = time.perf_counter() - started
    found = []
    if observed != expected:
        found.append("%s : %.160r lu, %.160r attendu" % (title, observed, expected))
    if elapsed > BUDGET_SECONDS:
        found.append("%s (%d caracteres) : %.1f s, plafond %.1f s" % (title, len(text), elapsed, BUDGET_SECONDS))
    return found


def _arguments_problems(positions, case: _Case) -> List[str]:
    def read() -> Optional[int]:
        """Nombre d'arguments lus jusqu'au rappel."""
        callback = positions.match_callback(case.text)
        return None if callback is None else len(callback[0])

    return _timed(case.title, case.text, read, case.arguments)


def _extraction_problems(source, case: _File) -> List[str]:
    source_file = source.SourceFile(
        path=case.path, abspath=case.path, lang=source.lang_of(case.path), text=case.text,
        lines=case.text.splitlines(), clean_lines=source.scrub(case.text, case.path).splitlines())

    def read() -> List[Tuple[str, List[str]]]:
        return [(function.qualified, function.params) for function in source.extract_functions(source_file)]

    return _timed(case.title, case.text, read, case.functions)


def problems(engine_dir: str) -> List[str]:
    sys.path.insert(0, engine_dir)
    try:
        import positions
        import source
    finally:
        sys.path.remove(engine_dir)
    checks = ([(_arguments_problems, positions, case) for case in _cases()]
              + [(_extraction_problems, source, case) for case in _files()])
    for check, module, case in checks:
        found = check(module, case)
        if found:
            return found    # un moteur lent sur une entree le serait bien davantage sur les suivantes
    return []
