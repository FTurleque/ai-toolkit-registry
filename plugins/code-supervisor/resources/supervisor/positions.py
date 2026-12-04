"""Calculs de position dans le texte nettoye : parametres, parenthese et accolade fermantes, numero de ligne."""
from __future__ import annotations

import re
from typing import List, NamedTuple, Optional, Tuple

# Ce que lisent le decoupage des parametres et la recherche d'un rappel. Dans `inert`, ni `<` ni `>` n'ouvre ou ne
# ferme une paire : fleche, decalage, `<=`, canal Go `<-`, comparaison ecrite entre deux blancs.
_PARAMETER_TOKEN = re.compile(r"(?P<inert>=>|->|<<|<=|<-|(?<=\s)<(?=\s))|[()\[\]{}<>,]")
_CLOSINGS = {"(": ")", "[": "]", "{": "}", "<": ">"}
# La fleche d'un rappel. Un `<=` ou un `<-` qui prend son premier caractere n'en laisse pas de lexeme.
_ARROWS = ("=>", "->")
# Debut facultatif d'une fonction passee a un appel, et le nom seul de son parametre (`x =>`).
_ASYNC = re.compile(r"(?:async\s+(?=[\w$(]))?")
_NAME = re.compile(r"[\w$]+")
# Ce qui suit la `)` d'un appel et jamais celle d'une declaration : chainage, argument suivant, fermante.
_CALL_CONTINUATION = re.compile(r"\s*(?:\?\.|[.,)\]])")


def closing_parenthesis(after: str) -> Optional[int]:
    """Position de la `)` qui ferme la parenthese ouverte juste avant `after`, parentheses echappees ignorees."""
    depth = 1
    for position, character in enumerate(after):
        if character in "()" and after[position - 1:position] != "\\":
            depth += 1 if character == "(" else -1
            if depth == 0:
                return position
    return None


def match_params(sig_text: str) -> Optional[Tuple[List[str], int]]:
    """A partir d'un texte commencant juste apres '(' : retourne (params, index apres ')')."""
    closing = closing_parenthesis(sig_text)
    return None if closing is None else (parameters(sig_text[:closing]), closing + 1)


def parameters(raw: str) -> List[str]:
    """Parametres de la liste `raw`, sans les blancs ni les elements vides (virgule finale)."""
    return [part.strip() for part in split_top(raw) if part.strip()]


class _Pair(NamedTuple):
    """Paire ouverte pendant la lecture : sa fermante, les virgules qu'elle entoure, et `generic` si un `<` reste
    ouvert ici ou plus bas dans la pile."""
    closing: str
    commas: List[int]
    generic: bool


def _unopened() -> List[_Pair]:
    """Pile des paires avant toute lecture : la racine seule."""
    return [_Pair("", [], False)]


def _abandon_angles(opened: List[_Pair]) -> None:
    """Un `<` reste sans `>` est une comparaison : ses virgules reviennent a la paire qui l'entoure. Chaque virgule
    n'est deplacee qu'une fois."""
    first = len(opened)
    while opened[first - 1].closing == ">":
        first -= 1
    for abandoned in opened[first:]:
        opened[first - 1].commas.extend(abandoned.commas)
    del opened[first:]


def _read_token(opened: List[_Pair], token: re.Match) -> None:
    """Porte dans `opened` ce que le lexeme ouvre, ferme ou separe. Une fermante sans ouvrante est ignoree."""
    value = token.group()
    if token.group("inert"):
        return
    if value == ",":
        opened[-1].commas.append(token.start())
    elif value in _CLOSINGS:
        closing = _CLOSINGS[value]
        opened.append(_Pair(closing, [], closing == ">" or opened[-1].generic))
    else:
        if value != ">":
            _abandon_angles(opened)
        if opened[-1].closing == value:
            opened.pop()


def _top_commas(raw: str) -> List[int]:
    """Positions des virgules de `raw` qu'aucune paire n'entoure."""
    opened = _unopened()
    for token in _PARAMETER_TOKEN.finditer(raw):
        _read_token(opened, token)
    _abandon_angles(opened)
    return opened[0].commas


def split_top(raw: str) -> List[str]:
    """Decoupe `raw` aux virgules qu'aucune paire n'entoure."""
    commas = _top_commas(raw)
    return [raw[start:end] for start, end in zip([0] + [comma + 1 for comma in commas], commas + [len(raw)])]


def match_callback(sig_text: str) -> Optional[Tuple[List[str], int]]:
    """Comme `match_params`, mais arrete a la premiere fleche ecrite parmi les arguments, hors de toute
    parenthese, de tout crochet et de tout generique : (arguments jusqu'a elle, index qui la suit), ou None sans
    rappel. Les accolades n'eloignent pas des arguments : un rappel s'ecrit aussi dans un objet d'options. La suite,
    corps du rappel compris, n'est pas lue, et la duree reste lineaire."""
    depth = 0
    opened = _unopened()
    for token in _PARAMETER_TOKEN.finditer(sig_text):
        value = token.group()
        _read_token(opened, token)
        if value in ("(", "["):
            depth += 1
        elif value in (")", "]"):
            depth -= 1
            if depth < 0:
                return None
        elif value in _ARROWS and depth == 0 and not opened[-1].generic:
            return parameters(sig_text[:token.end()]), token.end()
    return None


def is_arrow_function(argument: str) -> bool:
    """`argument`, qui s'acheve par une fleche (`=>`, `->`), est lui-meme une fonction passee a un appel : `x =>`,
    `(a, b) ->`, `async (a): T =>`. Un parametre declare commence par son nom (`ecoute: (a) => void`,
    `rappel = () => {}`)."""
    head = argument[_ASYNC.match(argument).end():-2].rstrip()
    if _NAME.fullmatch(head):
        return True
    closing = closing_parenthesis(head[1:]) if head.startswith("(") else None
    if closing is None:
        return False
    annotation = head[closing + 2:].lstrip()    # apres la `)` : rien, ou le type de retour
    return not annotation or annotation.startswith(":")


def signature_readings(sig_text: str) -> List[Tuple[List[str], int]]:
    """Lectures de la parenthese ouverte juste avant `sig_text`, par ordre de preference : (parametres, index qui
    les clot).

    Un rappel passe en argument, ou une `)` que suit un chainage, font de la ligne un appel : rien n'est lu
    au-dela de la fleche du rappel. Sinon la liste entiere, puis le rappel d'un objet d'options."""
    callback, whole = match_callback(sig_text), match_params(sig_text)
    if callback and (is_arrow_function(callback[0][-1])
                     or (whole and _CALL_CONTINUATION.match(sig_text, whole[1]))):
        return [callback]
    return [reading for reading in (whole, callback) if reading]


def line_offsets(lines: List[str]) -> List[int]:
    """Position, dans le texte joint par des sauts de ligne, du premier caractere de chaque ligne."""
    offsets, position = [], 0
    for line in lines:
        offsets.append(position)
        position += len(line) + 1
    return offsets


def match_brace(text: str, open_idx: int) -> Optional[int]:
    """Position de l'accolade qui ferme celle de text[open_idx], ou None."""
    depth = 0
    for position in range(open_idx, len(text)):
        if text[position] == "{":
            depth += 1
        elif text[position] == "}":
            depth -= 1
            if depth == 0:
                return position
    return None


def line_of(offsets: List[int], abs_idx: int) -> int:
    """Numero de la ligne (1-indexe) qui contient la position `abs_idx`."""
    low, high = 0, len(offsets) - 1
    while low < high:
        middle = (low + high + 1) // 2
        if offsets[middle] <= abs_idx:
            low = middle
        else:
            high = middle - 1
    return low + 1
