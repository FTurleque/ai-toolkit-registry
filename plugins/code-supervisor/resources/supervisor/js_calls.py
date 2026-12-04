"""JavaScript et TypeScript : distinguer un appel d'une signature de fonction, le `;` etant facultatif."""
from __future__ import annotations

import re
from typing import Optional

# Ce qui suit les parametres d'une fonction : son corps, son type de retour ou sa fleche.
_BODY_AFTER_PARAMS = re.compile(r"\s*(?:\{|:|=>)")
# Ligne qui poursuit l'instruction precedente : appel de methode chaine.
_CHAINED_LINE = re.compile(r"\s*\??\.(?!\.)")


def _closing_parenthesis(after: str) -> Optional[int]:
    """Position de la `)` qui ferme la parenthese ouverte juste avant `after`, parentheses echappees ignorees."""
    depth = 1
    for position, character in enumerate(after):
        if character in "()" and after[position - 1:position] != "\\":
            depth += 1 if character == "(" else -1
            if depth == 0:
                return position
    return None


def _ends_statement(between: str) -> bool:
    """`between` franchit, hors de toute paire ouverte, une fin de ligne qu'aucun chainage ne prolonge."""
    depth = 0
    for position, character in enumerate(between):
        if character in "([{":
            depth += 1
        elif character in ")]}":
            depth -= 1
        elif character == "\n" and depth <= 0 and not _CHAINED_LINE.match(between, position + 1):
            return True
    return False


def is_call_without_body(after: str, body_mark: int) -> bool:
    """`after`, qui suit `nom(`, montre un appel : la `{` ou la `=>` en position `body_mark` appartient a une
    instruction suivante, que l'absence de `;` ne separe pas. Une marque entre les parentheses, ou dans la meme
    instruction, est celle d'un rappel, mesure sous le nom de l'appele."""
    closing = _closing_parenthesis(after)
    if closing is None or body_mark < closing or _BODY_AFTER_PARAMS.match(after, closing + 1):
        return False
    return _ends_statement(after[closing + 1:body_mark])
