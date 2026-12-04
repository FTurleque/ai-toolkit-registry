class KeywordNames {
    fun match(candidat: String): Boolean {
        return candidat.isNotEmpty()
    }

    infix fun and(autre: KeywordNames): KeywordNames {
        return autre
    }

    fun controler(valeur: Int) {
        assert(valeur > 0) {
            "attendu"
        }
        match(valeur) {
            compter()
        }
    }
}

// Signatures sans corps : un nom reserve n'en fait pas des fonctions.
external class Cache {
    fun match(requete: Requete = definedExternally): Promesse
    fun assert(condition: Boolean): Unit
}

fun vider() {
    compter()
}
