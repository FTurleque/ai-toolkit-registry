// Le `>` d'une fleche ne ferme aucune paire : chaque parametre est lu.
fun retry(operation: (attempt: Int) -> Boolean, attempts: Int, delayMillis: Long) {
    repeat(attempts) { operation(it + delayMillis.toInt()) }
}

fun <T> transform(values: List<T>, mapper: (T) -> T, accepted: (T) -> Boolean): List<T> {
    return values.map(mapper).filter(accepted)
}

fun register(handlers: Map<String, (Int) -> Unit>, name: String, retries: Int) {
    attach(handlers, name, retries)
}
