"""Duree de lecture : une entree qui s'allonge ne doit pas manger le delai du hook.

La suite affirme la lecture attendue et un plafond large. Une lecture lineaire de ces entrees prend quelques
dixiemes de seconde au plus, une lecture quadratique des dizaines de secondes : le plafond ne mesure pas la vitesse
de la machine."""
from __future__ import annotations

import sys
import time
from typing import List, NamedTuple, Optional

BUDGET_SECONDS = 5.0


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


def _problems_of(positions, case: _Case) -> List[str]:
    started = time.perf_counter()
    callback = positions.match_callback(case.text)
    elapsed = time.perf_counter() - started
    found = []
    arguments = None if callback is None else len(callback[0])
    if arguments != case.arguments:
        found.append("%s : %s argument(s) lus jusqu'au rappel, %s attendus"
                     % (case.title, arguments, case.arguments))
    if elapsed > BUDGET_SECONDS:
        found.append("%s (%d caracteres) : %.1f s, plafond %.1f s"
                     % (case.title, len(case.text), elapsed, BUDGET_SECONDS))
    return found


def problems(engine_dir: str) -> List[str]:
    sys.path.insert(0, engine_dir)
    try:
        import positions
    finally:
        sys.path.remove(engine_dir)
    for case in _cases():
        found = _problems_of(positions, case)
        if found:
            return found    # un moteur lent sur une entree le serait bien davantage sur les suivantes
    return []
