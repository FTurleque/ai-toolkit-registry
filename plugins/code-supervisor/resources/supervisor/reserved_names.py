"""`match`, `and`, `or`, `assert` et `lambda` : mot-cle, operateur ou appel courant dans un langage, nom de
fonction dans un autre. Un tel nom n'est retenu que si sa ligne le declare et qu'un corps suit, la ou le `;`
facultatif ne separe pas une signature de la suite."""
from __future__ import annotations

import re

from bodyless import body_position

SHARED_NAMES = frozenset({"match", "and", "or", "assert", "lambda"})

# Le mot qui declare, juste devant le nom (`fn and(`, `fun <T> match(`, `function* or(`).
_DECLARING_WORD = re.compile(r"(?:^|\s)(?:fun|func|fn|def|function)\b[ \t]*(?:[*&][ \t]*)?(?:<.*>[ \t]*)?$")
# Ces langages declarent toujours par un mot : sans lui, la ligne emploie le nom, elle ne le declare pas.
_WORD_DECLARED_LANGS = {"php", "rust", "scala"}
# Langages ou `bodyless.body_position` situe le corps, avec la grammaire d'en-tete a leur appliquer.
_HEADER_GRAMMARS = {"go": "go", "kotlin": "kotlin", "swift": "swift", "js": "ts", "ts": "ts"}
_JAVASCRIPT_LANGS = {"js", "ts"}
# Devant une methode JavaScript ou TypeScript sans `function`, rien d'autre que `*` et ces modificateurs.
_METHOD_MODIFIERS = frozenset({
    "abstract", "async", "get", "override", "private", "protected", "public", "set", "static",
})
# Ailleurs un type precede le nom ; ces mots disent une instruction ou un motif, non un type.
_STATEMENT_WORDS = frozenset({
    "await", "case", "co_await", "co_return", "co_yield", "do", "else", "goto", "if", "in", "is", "new", "not",
    "of", "return", "then", "throw", "typeof", "when", "yield",
})
_WORD = re.compile(r"[A-Za-z_]\w*")
# Une methode JavaScript ou TypeScript poursuit la ligne de sa `)` : `nom(x)` puis un bloc est un appel.
_METHOD_BODY_START = re.compile(r"[ \t]*[{:]")
# Entre la `)` des parametres et le corps : qualificatifs, `throws`, `where`, type de retour.
_TYPED_BODY = re.compile(r"\s*(?:(?:const|noexcept|override|final|throws|where|->|:)[^;{}()=]*)?\{")
_EXPRESSION_ARROW = re.compile(r"\s*=>")


def _typed_declaration(prefix: str, modifiers: str, after_parameters: str) -> bool:
    """Langages a type de retour (Java, C#, C, C++...) : un type ou un modificateur, puis un corps."""
    words = _WORD.findall(prefix)
    if not words or _STATEMENT_WORDS.intersection(words):
        return False
    # `=>` ouvre aussi la branche d'un motif C# : seul un modificateur en fait un corps.
    return bool(_TYPED_BODY.match(after_parameters)
                or (modifiers and _EXPRESSION_ARROW.match(after_parameters)))


def declares_shared_name(lang: str, signature: re.Match, after_name: str, closing: int) -> bool:
    """La ligne de `signature` (groupes `mods` et `name`) declare la fonction qu'elle nomme ; `after_name` suit
    la `(` des parametres, dont after_name[closing] est la `)`."""
    after_parameters = after_name[closing + 1:]
    prefix = signature.string[:signature.start("name")]
    declared = bool(_DECLARING_WORD.search(prefix))
    grammar = _HEADER_GRAMMARS.get(lang)
    if grammar:
        method = (lang in _JAVASCRIPT_LANGS and _METHOD_MODIFIERS.issuperset(prefix.replace("*", " ").split())
                  and _METHOD_BODY_START.match(after_parameters))
        # Un type de retour objet (`match(x): { total: number }`) n'est pas un corps.
        return bool(declared or method) and body_position(grammar, after_name, closing) is not None
    if declared or lang in _WORD_DECLARED_LANGS:
        return declared
    return _typed_declaration(prefix, signature.group("mods").strip(), after_parameters)
