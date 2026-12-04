// Une annotation sur la ligne de la declaration ne cache pas la fonction.
class CatalogTest {
    @Test fun loadsCatalog() {
        check(load())
    }

    @Throws(IOException::class) fun read(path: String): String {
        return path
    }

    @Test @Timeout(value = 5) private fun staysFast() {
        check(load())
    }

    @Deprecated("remplacee", ReplaceWith("read(path)")) suspend fun fetch(path: String) = read(path)

    @JvmStatic
    @Synchronized fun reload() {
        load()
    }

    // Annotation d'une declaration qui n'est pas une fonction.
    @Serializable(with = Codec::class) data class Entry(val name: String)
    @Json(name = "total") val total: Int = count(entries)
    @Suppress("unused") val factory = fun(size: Int): Int {
        return size
    }
}

// Fonctions annotees sans corps (interface Retrofit ou DAO) : ce ne sont pas des fonctions.
interface CatalogApi {
    @GET("entries") fun entries(): List<Entry>
    @GET("entries/{name}") suspend fun entry(@Path("name") name: String): Entry?

    @Query("select 1") fun ping()
}

class Optionals {
    @Synchronized fun first(values: List<String>): String?
    {
        return values.firstOrNull()
    }

    @Test fun lambdaReturn(action: () -> Unit): () -> Unit {
        return action
    }
}
