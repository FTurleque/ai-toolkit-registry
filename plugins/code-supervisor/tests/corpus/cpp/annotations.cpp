// Une annotation SAL n'est pas une fonction : le corps qui suit est celui de `lire`.
_Success_(return >= 0)
int __cdecl lire(int taille, int limite) {
    if (taille > limite) {
        return limite;
    }
    return taille;
}

int ecrire(
    _Pre_satisfies_(taille >= 2)
    int taille) {
    return taille;
}

// Sur la ligne de la signature, l'annotation ne cache pas la fonction.
_Success_(return >= 0) int borner(int valeur) {
    return valeur;
}

_Ret_maybenull_ _Post_writable_byte_size_(taille) void* allouer(size_t taille) {
    return nullptr;
}

// Une annotation sur deux lignes.
_When_(mode > 0,
       _Pre_satisfies_(taille > 0))
void remplir(int mode, int taille) {
    vider(mode, taille);
}
