// Sans point-virgule : un appel n'est pas une fonction.
class Basket(private val items: List<Int>) {
    fun ratio(): Int {
        return sum(items) / count(items)
    }

    fun publish() {
        flush(items)
        if (items.isEmpty()) {
            reset()
        }
        withLock(items) {
            flush(items)
        }
    }

    // Fonctions reelles : toutes restent vues.
    constructor(first: Int)
    {
        seed(first)
    }

    private suspend fun <T> pick(values: List<T>): T
        where T : Any {
        return values.first()
    }
}

// Accesseurs a corps-expression : ni `fun`, ni accolade, et ce sont des fonctions.
val Basket.empty: Boolean
    get() = items.isEmpty()

fun afterAccessor() {
    reset()
}
