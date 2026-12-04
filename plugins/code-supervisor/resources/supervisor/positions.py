"""Calculs de position dans le texte nettoye : parametres, accolade fermante, numero de ligne."""
from __future__ import annotations

from typing import List, Optional, Tuple


def match_params(sig_text: str) -> Optional[Tuple[List[str], int]]:
    """A partir d'un texte commencant juste apres '(' : retourne (params, index apres ')')."""
    depth = 1
    for position, character in enumerate(sig_text):
        if character in "(<[":
            depth += 1
        elif character in ")>]":
            depth -= 1
            if depth == 0:
                params = [part.strip() for part in split_top(sig_text[:position]) if part.strip()]
                return params, position + 1
    return None


def split_top(raw: str) -> List[str]:
    """Decoupe `raw` aux virgules qu'aucune paire n'entoure."""
    parts, depth, current = [], 0, []
    for character in raw:
        if character in "(<[{":
            depth += 1
        elif character in ")>]}":
            depth -= 1
        if character == "," and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        current.append(character)
    parts.append("".join(current))
    return parts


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
