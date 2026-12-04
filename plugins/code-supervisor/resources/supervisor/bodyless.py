"""Langages ou le `;` est facultatif : reconnaitre une signature apparente qu'aucun corps ne suit."""
from __future__ import annotations

import re
from typing import Optional

# Le `:` qui suit les parametres y ouvre un type de retour (ou la branche d'un ternaire).
_ANNOTATED_LANGS = {"js", "ts"}
# Ces langages declarent une fonction par un mot : la ligne qui le porte n'est jamais un appel, meme quand
# `throws`, `-> T` ou `where` separent d'une fin de ligne ses parametres de son corps.
_KEYWORD_LANGS = {"go", "kotlin", "swift"}
_SEMICOLONLESS_LANGS = _ANNOTATED_LANGS | _KEYWORD_LANGS
_DECLARATION_WORD = re.compile(r"\bfunc?\s")
# `init` et `subscript` declarent sans autre mot : le nom qui clot la signature en tient lieu.
_DECLARING_NAME = re.compile(r"\b(?:init|subscript)$")
# Ce qui suit les parametres d'une fonction : son corps, son type de retour, sa fleche, ou le `=` d'un
# corps-expression (accesseur Kotlin `get() = valeur`).
_BODY_AFTER_PARAMS = re.compile(r"\s*(?:\{|:|=(?!=))")
_RETURN_TYPE = re.compile(r"\s*:")
# Ligne qui poursuit l'instruction precedente : appel de methode chaine.
_CHAINED_LINE = re.compile(r"\s*\??\.(?!\.)")
# Un type de retour se poursuit : fin de ligne qui attend une suite, ou ligne suivante qui la donne (`{` compris).
_UNFINISHED_TYPE = (":", "|", "&", "?", "=>", " extends", " is", " keyof", " typeof")
_TYPE_CONTINUATION = re.compile(r"\s*(?:[{|&?:.]|=>|(?:extends|is)\b)")


def _declares(signature: str) -> bool:
    """La ligne declare une fonction : aucun appel ne s'ecrit ainsi."""
    return bool(_DECLARATION_WORD.search(signature) or _DECLARING_NAME.search(signature))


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


def _ends_return_type(after: str, start: int, body_mark: int) -> bool:
    """Le type de retour ecrit a partir de `start` s'acheve par une fin de ligne avant `body_mark`."""
    depth = 0
    for position in range(start, body_mark):
        character = after[position]
        if character in "([{<":
            depth += 1
        elif character in ")]}>" and after[position - 1:position + 1] != "=>":
            depth -= 1
        elif (character == "\n" and depth <= 0 and not _TYPE_CONTINUATION.match(after, position + 1)
              and not after[start:position].rstrip().endswith(_UNFINISHED_TYPE)):
            return True
    return False


def lacks_body(lang: str, signature: str, after: str, body_mark: int) -> bool:
    """La `{` ou la `=>` en position `body_mark` de `after`, qui suit `nom(`, appartient a une instruction
    suivante, que l'absence de `;` ne separe pas : `nom(` est un appel, ou une signature sans corps.

    `signature` est la ligne jusqu'au nom. Une marque entre les parentheses, ou dans la meme instruction, est
    celle d'un rappel, mesure sous le nom de l'appele."""
    if lang not in _SEMICOLONLESS_LANGS or (lang in _KEYWORD_LANGS and _declares(signature)):
        return False
    closing = _closing_parenthesis(after)
    if closing is None or body_mark < closing:
        return False
    if lang in _ANNOTATED_LANGS and _RETURN_TYPE.match(after, closing + 1):
        return _ends_return_type(after, closing + 1, body_mark)
    if _BODY_AFTER_PARAMS.match(after, closing + 1):
        return False
    return _ends_statement(after[closing + 1:body_mark])
