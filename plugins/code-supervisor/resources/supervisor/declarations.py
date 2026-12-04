"""Decorations qui separent une declaration de la forme `nom(` que lisent les expressions regulieres de
`source` : parametres de type (`func F[T any](`, `function f<T>(`), `?` ou `!` d'un `init?` Swift,
annotations Java ou Kotlin sur la ligne de la declaration, recepteur d'une fonction d'extension Kotlin
(`fun String.nom(`).

Elles sont remplacees par autant d'espaces, sauts de ligne compris : les positions dans le texte sont
conservees, et une clause ecrite sur plusieurs lignes rejoint la ligne qui la declare. Une declaration n'est
ainsi devoilee que si son corps est situe (`bodyless.body_position`) : une signature d'interface, de protocole
ou de `.d.ts`, comme un appel instancie (`decode<T>(x)`), reste telle quelle."""
from __future__ import annotations

import re
from typing import Dict, Iterator, List, Optional, Tuple

from bodyless import body_position
from positions import closing_parenthesis

_Decoration = Tuple[int, int, int]     # (debut, fin, position de la `(` des parametres)
Header = Tuple[int, int]               # (position de la `)` des parametres, position qui ouvre le corps)

_CLAUSE_WINDOW = 1000       # caracteres examines pour trouver la fermante des parametres de type
_PARAMETERS_WINDOW = 2000   # idem pour la `)` des parametres

# Arguments d'une annotation, sur leur ligne, avec deux niveaux de parentheses imbriquees.
_ARGUMENTS = r"\((?:[^()\n]|\((?:[^()\n]|\([^()\n]*\))*\))*\)"
_KOTLIN_ANNOTATIONS = re.compile(
    r"^[ \t]*(?P<hidden>(?:@[\w.:]+(?:%s)?[ \t]*)+)(?=(?:[a-z]+[ \t]+)*fun\b)" % _ARGUMENTS, re.MULTILINE
)
_KOTLIN_FUN = re.compile(r"^[ \t]*(?:(?:@[\w.:]+(?:%s)?|[a-z]+)[ \t]+)*fun\b[ \t]*" % _ARGUMENTS, re.MULTILINE)
_EXTENSION_NAME = re.compile(r"\.[ \t]*(?P<name>[A-Za-z_]\w*)[ \t]*(?=\()")
_ENDS_WITH_WORD = re.compile(r"\w$")
# `@interface` declare une annotation, il n'en applique pas une.
_JAVA_ANNOTATION = re.compile(r"@(?!interface\b)[\w.]+(?:[ \t]*%s)?" % _ARGUMENTS)
# Debut d'une ligne Java : annotations et modificateurs, dans tout ordre.
_JAVA_PREFIX = re.compile(
    r"^[ \t]*(?:(?:%s)[ \t]*|[a-z][a-z-]*[ \t]+)+" % _JAVA_ANNOTATION.pattern, re.MULTILINE
)
_JAVA_TYPE_WORD = re.compile(r"\b(?:class|interface|enum|record)\b")
_GO_FUNCTION = re.compile(r"^[ \t]*func[ \t]+[A-Za-z_]\w*[ \t]*(?=\[)", re.MULTILINE)
_SWIFT_DECLARATION = re.compile(
    r"^[ \t]*(?:\w+[ \t]+)*(?:func[ \t]+\w+|subscript|init(?P<failable>[?!])?)(?=[<(])", re.MULTILINE
)
_TYPESCRIPT_FUNCTION = re.compile(
    r"^[ \t]*(?:[a-z]+[ \t]+)*function\b[ \t]*(?:\*[ \t]*)?[\w$]+[ \t]*(?=<)", re.MULTILINE
)
# Methode sans mot de declaration : seul son corps la distingue d'un appel instancie.
_TYPESCRIPT_METHOD = re.compile(
    r"^[ \t]*(?:(?:public|private|protected|static|override|abstract|async)[ \t]+|\*[ \t]*)*"
    r"[A-Za-z_$][\w$]*[ \t]*(?=<)",
    re.MULTILINE,
)
_OPENING_PARENTHESIS = re.compile(r"\s*\(")


def parenthesis_after_clause(text: str, start: int) -> Optional[int]:
    """Position de la `(` qui suit la clause ouverte en text[start] (`<` ou `[`), ou None."""
    angles = text[start] == "<"     # entre crochets (Go), `<-chan` n'ouvre rien
    openings, closings = ("<([{", ">)]}") if angles else ("([{", ")]}")
    depth = 0
    for position in range(start, min(len(text), start + _CLAUSE_WINDOW)):
        character = text[position]
        if character in openings:
            depth += 1
        elif character in closings and text[position - 1:position + 1] not in ("=>", "->"):
            depth -= 1
            if depth == 0:
                following = _OPENING_PARENTHESIS.match(text, position + 1)
                return following.end() - 1 if following else None
    return None


def _clause_decorations(pattern: re.Pattern, text: str) -> Iterator[_Decoration]:
    """Parametres de type qui suivent chaque declaration reconnue par `pattern`."""
    for match in pattern.finditer(text):
        parenthesis = parenthesis_after_clause(text, match.end())
        if parenthesis is not None:
            yield match.end(), parenthesis, parenthesis


def _go_decorations(text: str) -> Iterator[_Decoration]:
    return _clause_decorations(_GO_FUNCTION, text)


def _typescript_decorations(text: str) -> Iterator[_Decoration]:
    yield from _clause_decorations(_TYPESCRIPT_FUNCTION, text)
    yield from _clause_decorations(_TYPESCRIPT_METHOD, text)


def _swift_decorations(text: str) -> Iterator[_Decoration]:
    for match in _SWIFT_DECLARATION.finditer(text):
        end = match.end()
        parenthesis = parenthesis_after_clause(text, end) if text[end] == "<" else end
        start = match.start("failable") if match.group("failable") else end
        if parenthesis is not None and start < parenthesis:     # sans `?` ni parametres de type, rien a masquer
            yield start, parenthesis, parenthesis


def _extension_name(text: str, start: int) -> Optional[re.Match]:
    """`.nom` suivi de sa `(`, apres le recepteur d'une fonction d'extension ecrit a partir de `start`, ou None."""
    depth = 0
    for position in range(start, min(len(text), start + _CLAUSE_WINDOW)):
        character = text[position]
        if depth == 0:
            name = _EXTENSION_NAME.match(text, position)
            if name:
                return name
            # `nom(` sans point : les parametres d'une fonction qui n'est pas une extension.
            plain = character == "(" and _ENDS_WITH_WORD.search(text[start:position].rstrip())
            if plain or character in "={\n":
                return None
        if character in "<(":
            depth += 1
        elif character in ">)" and text[position - 1:position + 1] != "->":
            depth -= 1
    return None


def _kotlin_decorations(text: str) -> Iterator[_Decoration]:
    for match in _KOTLIN_ANNOTATIONS.finditer(text):
        start, end = match.span("hidden")
        parenthesis = text.find("(", end, end + _PARAMETERS_WINDOW)
        if parenthesis != -1:
            yield start, end, parenthesis
    # Apres les annotations : sur une meme ligne, l'en-tete du recepteur prevaut.
    for match in _KOTLIN_FUN.finditer(text):
        name = _extension_name(text, match.end())
        if name:
            yield match.end(), name.start("name"), name.end()


def _java_decorations(text: str) -> Iterator[_Decoration]:
    for prefix in _JAVA_PREFIX.finditer(text):
        annotations = list(_JAVA_ANNOTATION.finditer(text, prefix.start(), prefix.end()))
        # Un type annote (`record Point(`) n'est pas une methode.
        if not annotations or _JAVA_TYPE_WORD.search(_JAVA_ANNOTATION.sub(" ", prefix.group())):
            continue
        line_end = text.find("\n", prefix.end())
        parenthesis = text.find("(", prefix.end(), len(text) if line_end == -1 else line_end)
        if parenthesis != -1:
            for annotation in annotations:
                yield annotation.start(), annotation.end(), parenthesis


_DECORATIONS = {
    "go": _go_decorations,
    "java": _java_decorations,
    "kotlin": _kotlin_decorations,
    "swift": _swift_decorations,
    "ts": _typescript_decorations,
}


def _header(lang: str, text: str, parenthesis: int) -> Optional[Header]:
    """En-tete de la declaration dont la `(` est en text[parenthesis], ou None si aucun corps ne la suit."""
    closing = closing_parenthesis(text[parenthesis + 1:parenthesis + 1 + _PARAMETERS_WINDOW])
    if closing is None:
        return None
    closing += parenthesis + 1
    body = body_position(lang, text, closing)
    return None if body is None else (closing, body)


def signature_lines(lang: str, lines: List[str]) -> Tuple[List[str], Dict[int, Header]]:
    """Pour chaque ligne nettoyee, le texte ou chercher une signature (la ligne sans ses decorations), et, par
    indice de ligne, l'en-tete des declarations ainsi devoilees."""
    find_decorations = _DECORATIONS.get(lang)
    if not find_decorations:
        return lines, {}
    text = "\n".join(lines)
    characters = list(text)
    headers: Dict[int, Header] = {}
    for start, end, parenthesis in find_decorations(text):
        header = _header(lang, text, parenthesis)
        if header:
            characters[start:end] = " " * (end - start)
            headers[text.count("\n", 0, start)] = header
    plain = "".join(characters)
    result, start = [], 0
    for line in lines:
        end = plain.find("\n", start)
        result.append(plain[start:end] if end != -1 else plain[start:])
        start += len(line) + 1
    return result, headers
