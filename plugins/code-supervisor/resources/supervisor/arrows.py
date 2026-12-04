"""Constantes flechees JavaScript et TypeScript : `const nom = (...) => ...`.

La signature `nom(` que lisent les expressions regulieres de `source` n'y existe pas : le nom precede un `=`.
Une declaration n'est retenue que si la `=>` et le debut de son corps sont situes : un type fonction
(`type F = (a) => void`), une parenthese ou un appel affectes ne sont pas des fonctions."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from bodyless import closing_parenthesis
from declarations import parenthesis_after_clause
from positions import split_top

_BINDING = re.compile(r"[ \t]*(?P<mods>(?:export[ \t]+)?(?:const|let|var))[ \t]+(?P<name>[A-Za-z_$][\w$]*)")
_ASSIGNMENT = re.compile(r"[ \t]*=(?![=>])")
_ANNOTATION = re.compile(r"[ \t]*!?:")
_RETURN_TYPE = re.compile(r"\s*:")
_ARROW = re.compile(r"\s*=>")
_SPACES = re.compile(r"\s*")
_ASYNC = re.compile(r"(?:async\b(?!\s*=>)\s*)?")
_SINGLE_PARAMETER = re.compile(r"(?P<name>[A-Za-z_$][\w$]*)\s*=>")
# Ce qui compte pour suivre un type : ses paires, et ce qui le termine hors de toute paire.
_TYPE_TOKEN = re.compile(r"=>|[()\[\]{}<>;=\n]")
_WINDOW = 2000      # caracteres examines pour un type ou une liste de parametres
_CLOSERS = {"(": ")", "[": "]", "{": "}"}


@dataclass
class Arrow:
    name: str
    modifiers: str
    params: List[str]
    body: int       # position ou commence le corps
    end: int        # position qui le clot (`_body_end`)


def _after_top_level(text: str, start: int, target: str) -> Optional[int]:
    """Position qui suit le premier `target` ecrit hors de toute paire depuis `start`, avant la fin de
    l'instruction, ou None."""
    depth = 0
    for token in _TYPE_TOKEN.finditer(text, start, start + _WINDOW):
        value = token.group()
        if depth == 0 and value == target:
            return token.end()
        if depth == 0 and value in (";", "\n"):
            return None
        if value in ("(", "[", "{", "<"):
            depth += 1
        elif value in (")", "]", "}", ">"):
            depth -= 1
            if depth < 0:
                return None
    return None


def _value_position(text: str, start: int) -> Optional[int]:
    """Position qui suit le `=` d'affectation du nom qui s'acheve en `start`, annotation de type comprise."""
    annotation = _ANNOTATION.match(text, start)
    if annotation:
        return _after_top_level(text, annotation.end(), "=")
    assignment = _ASSIGNMENT.match(text, start)
    return assignment.end() if assignment else None


def _after_arrow(text: str, closing: int) -> Optional[int]:
    """Position qui suit la `=>` ecrite apres la `)` text[closing], type de retour compris, ou None."""
    arrow = _ARROW.match(text, closing + 1)
    if arrow:
        return arrow.end()
    return_type = _RETURN_TYPE.match(text, closing + 1)
    return _after_top_level(text, return_type.end(), "=>") if return_type else None


def _parameters(raw: str) -> List[str]:
    """Parametres de `raw`. Le `>` d'une `=>` (type fonction, valeur par defaut) ne ferme aucune paire."""
    parts, start = [], 0
    for masked in split_top(raw.replace("=>", "=_")):
        parts.append(raw[start:start + len(masked)].strip())
        start += len(masked) + 1
    return [part for part in parts if part]


def _head(text: str, start: int, generics: bool) -> Optional[Tuple[List[str], int]]:
    """Tete de fonction flechee ecrite en `start` : (parametres, position qui suit sa `=>`), ou None."""
    start = _ASYNC.match(text, start).end()
    single = _SINGLE_PARAMETER.match(text, start)
    if single:
        return [single.group("name")], single.end()
    parenthesis = parenthesis_after_clause(text, start) if generics and text.startswith("<", start) else start
    if parenthesis is None or not text.startswith("(", parenthesis):
        return None
    length = closing_parenthesis(text[parenthesis + 1:parenthesis + 1 + _WINDOW])
    if length is None:
        return None
    closing = parenthesis + 1 + length
    after = _after_arrow(text, closing)
    return None if after is None else (_parameters(text[parenthesis + 1:closing]), after)


def _body_start(text: str, after_arrow: int, generics: bool) -> int:
    """Debut du corps, les tetes d'une fonction curryfiee (`(a) => (b) => {`) passees."""
    position = _SPACES.match(text, after_arrow).end()
    inner = _head(text, position, generics)
    while inner:
        position = _SPACES.match(text, inner[1]).end()
        inner = _head(text, position, generics)
    return position


def _continued_pair(text: str, body: int) -> Optional[int]:
    """Position de la premiere paire du corps sans accolades que sa premiere ligne laisse ouverte, ou None. Seule
    une ligne qui s'acheve sur une ouvrante se poursuit ainsi : ailleurs, une paire seule peut venir d'une
    expression reguliere. Un `,` ou un `;` hors de toute paire clot la declaration."""
    line = text[body:].partition("\n")[0].rstrip()
    if not line.endswith(tuple(_CLOSERS)):
        return None
    opened: List[int] = []
    for position, character in enumerate(line, body):
        if character in _CLOSERS:
            opened.append(position)
        elif character in _CLOSERS.values():
            if not opened:
                return None
            opened.pop()
        elif character in ",;" and not opened:
            return None
    return opened[0]


def _closing_of(text: str, opening: int) -> Optional[int]:
    """Position de la fermante de la paire ouverte en text[opening], les autres sortes de paires ignorees."""
    opener, closer = text[opening], _CLOSERS[text[opening]]
    depth = 0
    for position in range(opening, len(text)):
        if text[position] == opener:
            depth += 1
        elif text[position] == closer:
            depth -= 1
            if depth == 0:
                return position
    return None


def _body_end(text: str, body: int) -> int:
    """Fin du corps : son accolade fermante, ou la fermante de la paire par laquelle il se poursuit. Sinon son
    debut : la suite d'une expression nue ne se devine pas."""
    opening = body if text[body] == "{" else _continued_pair(text, body)
    closing = None if opening is None else _closing_of(text, opening)
    return body if closing is None else closing


def read_arrow(text: str, start: int, generics: bool) -> Optional[Arrow]:
    """Constante flechee declaree sur la ligne qui commence en text[start], ou None. `generics` admet les
    parametres de type (`<T,>(`) de TypeScript."""
    binding = _BINDING.match(text, start)
    if not binding:
        return None
    value = _value_position(text, binding.end())
    if value is None:
        return None
    head = _head(text, _SPACES.match(text, value).end(), generics)
    if not head:
        return None
    params, after_arrow = head
    body = _body_start(text, after_arrow, generics)
    if body >= len(text) or text[body] in ";,)]}":
        return None
    return Arrow(binding.group("name"), " ".join(binding.group("mods").split()), params, body,
                 _body_end(text, body))
