"""Situer le corps qui suit une signature apparente, ou reconnaitre qu'aucun ne la suit : le `;` n'est pas
partout obligatoire."""
from __future__ import annotations

import re
from typing import Optional, Tuple

from positions import closing_parenthesis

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

# En-tete d'une declaration, de la `)` des parametres a son corps. Ce qui peut l'ouvrir (en Go, tout type) :
_HEADER_START = {
    "go": re.compile(""),
    "java": re.compile(r"\s*(?:\{|throws\b)"),
    "kotlin": re.compile(r"\s*(?:\{|:|=(?!=)|where\b)"),
    "swift": re.compile(r"\s*(?:\{|->|(?:async|throws|rethrows|where)\b)"),
    "ts": re.compile(r"\s*[{:]"),
}
# Ce qui, en fin de ligne ou en tete de la suivante, le prolonge. Le `?` final n'attend une suite qu'en
# TypeScript : en Kotlin et Swift il termine un type optionnel.
_UNFINISHED_HEADER = (":", "|", "&", "->", ",", "=", " where")
_HEADER_CONTINUATION = re.compile(r"\s*(?:[{|&?:.,=]|->|(?:extends|is|where|async|throws|rethrows)\b)")
# Apres ceci, une `{` ouvre un type (objet TypeScript, `struct{` ou `interface{` Go), non le corps.
_TYPE_BRACE = {
    "go": re.compile(r"\b(?:struct|interface)$"),
    "ts": re.compile(r"(?:[:|&?<]|=>|\b(?:extends|is))$"),
}
_HEADER_WINDOW = 2000   # caracteres examines apres la `)` pour trouver le corps

_BODY_SEARCH_WINDOW = 400   # caracteres examines apres la liste de parametres pour trouver `{`, `;` ou `=>`
# Corps-expression (Kotlin, Scala) : `= valeur` juste apres les parametres, avec un type de retour eventuel.
# `= {` ouvre un corps a bloc (Scala) ; `=>` est traite a part.
_EXPRESSION_BODY = re.compile(r"^\s*(?::[^={;]*)?=(?![=>])\s*(?=[^\s{])")


def _declares(signature: str) -> bool:
    """La ligne declare une fonction : aucun appel ne s'ecrit ainsi."""
    return bool(_DECLARATION_WORD.search(signature) or _DECLARING_NAME.search(signature))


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
    closing = closing_parenthesis(after)
    if closing is None or body_mark < closing:
        return False
    if lang in _ANNOTATED_LANGS and _RETURN_TYPE.match(after, closing + 1):
        return _ends_return_type(after, closing + 1, body_mark)
    if _BODY_AFTER_PARAMS.match(after, closing + 1):
        return False
    return _ends_statement(after[closing + 1:body_mark])


def _opens_body(lang: str, text: str, start: int, position: int) -> bool:
    """text[position], hors de toute paire, ouvre le corps de l'en-tete commence a `start`."""
    if text[position] == "{":
        type_brace = _TYPE_BRACE.get(lang)
        return not (type_brace and type_brace.search(text[start:position].rstrip()))
    return lang == "kotlin" and text[position] == "=" and text[position + 1:position + 2] != "="


def _ends_header(lang: str, text: str, start: int, position: int) -> bool:
    """text[position], hors de toute paire, clot un en-tete qu'aucun corps ne suit."""
    if text[position] != "\n":
        return text[position] in ";)]}"
    unfinished = _UNFINISHED_HEADER + (_UNFINISHED_TYPE if lang == "ts" else ())
    return not (_HEADER_CONTINUATION.match(text, position + 1) or text[start:position].rstrip().endswith(unfinished))


def body_position(lang: str, text: str, closing: int) -> Optional[int]:
    """Position de la `{` (ou du `=` d'un corps-expression Kotlin) qui ouvre le corps de la declaration dont
    la `)` des parametres est en text[closing], ou None : signature sans corps, ou appel."""
    start = closing + 1
    if not _HEADER_START[lang].match(text, start):
        return None
    openings, closings = ("([{", ")]}") if lang == "go" else ("([{<", ")]}>")     # Go : `<-chan`
    depth = 0
    for position in range(start, min(len(text), start + _HEADER_WINDOW)):
        character = text[position]
        if depth == 0:
            if _opens_body(lang, text, start, position):
                return position
            if _ends_header(lang, text, start, position):
                return None
        if character in openings:
            depth += 1
        elif character in closings and text[position - 1:position + 1] not in ("=>", "->"):
            depth -= 1
    return None


def _body_marks(tail: str) -> Tuple[Optional[int], Optional[int]]:
    """Positions, dans `tail`, de la `{` et de la `=>` qui precedent tout `;`, ou None."""
    semi = tail.find(";")
    brace, arrow = (mark if mark != -1 and (semi == -1 or mark < semi) else None
                    for mark in (tail.find("{"), tail.find("=>")))
    return brace, arrow


def body_after(lang: str, signature: str, after: str, consumed: int) -> Optional[int]:
    """Position, dans `after` qui suit `nom(`, de ce qui ouvre le corps place apres les parametres clos en
    `consumed` : sa `{`, ou le `=` d'un corps tenu sur sa ligne. None : declaration sans corps, ou appel.

    `signature` est la ligne jusqu'au nom."""
    tail = after[consumed:consumed + _BODY_SEARCH_WINDOW]
    brace, arrow = _body_marks(tail)
    mark = arrow if brace is None else brace
    if mark is not None and lacks_body(lang, signature, after, consumed + mark):
        return None
    semi = tail.find(";")
    # Corps-expression : il n'a pas d'accolade a lui, celle qui suit est a une autre fonction. Un `;` sur la
    # meme ligne dit autre chose (`= default;`, `= delete;`, `= 0;` en C++) : pas de corps.
    ends_on_line = semi != -1 and "\n" not in tail[:semi]
    if _EXPRESSION_BODY.match(tail) and not ends_on_line:
        return consumed + tail.index("=")
    return None if mark is None else consumed + mark
