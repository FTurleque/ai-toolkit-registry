// Sans point-virgule : un appel n'est pas une fonction.
struct Basket {
    func ratio() -> Int {
        return sum(items) / count(items)
    }

    func publish() {
        flush(items)
        try check(items)
        if items.isEmpty {
            reset()
        }
    }

    // Fonctions reelles : toutes restent vues.
    init(items: [Int])
        throws
    {
        try check(items)
    }

    subscript(index: Int)
        -> Int
    {
        return items[index]
    }

    mutating func load(source: String)
        async throws
        -> [Int]
    {
        flush(source)
        return []
    }
}
