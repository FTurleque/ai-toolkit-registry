fun String.abreger(taille: Int): String {
    return take(taille)
}

private fun <Element> List<Element>.second(): Element {
    return this[1]
}

fun List<Map<String, Int>>.cumuler(): Int = sumOf { it.size }

fun Int?.ouZero(): Int {
    return this ?: 0
}

fun Foo.Companion.creer(): Foo {
    return Foo()
}

fun ((Int) -> String).appliquer(): String {
    return this(1)
}

fun <Cle, Valeur> Map<Cle, (Int) -> Valeur>.evaluer(
    cle: Cle,
    argument: Int,
): Valeur? {
    return this[cle]?.invoke(argument)
}

class Routes {
    override suspend fun Route.declarer(): Unit {
        enregistrer()
    }

    @Composable fun Modifier.encadrer(epaisseur: Int): Modifier {
        return border(epaisseur)
    }

    infix fun Boolean.and(autre: Boolean): Boolean {
        return autre
    }
}

// Signature sans corps, et appel d'une extension : rien a lire.
interface Convertisseur {
    fun String.convertir(): Int
    fun Int.formater(): String
}

fun lancer() {
    val resultat = cible.abreger(1)
    cible.abreger(2).let {
        compter(it)
    }
}
