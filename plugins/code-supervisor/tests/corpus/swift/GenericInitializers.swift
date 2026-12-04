// Initialiseurs faillibles et generiques, et fonctions generiques.
struct Token {
    init?(raw: Int)
    {
        value = raw
    }

    init!(text: String) {
        value = text.count
    }

    public init<S: Sequence>(_ sequence: S) {
        value = sequence.underestimatedCount
    }

    init<S>(contentsOf source: S)
        where S: Collection
    {
        value = source.count
    }

    func largest<T: Comparable>(of values: [T]) -> T? {
        return values.max()
    }

    subscript<Index: BinaryInteger>(position: Index) -> Int {
        return value
    }

    // Des appels : aucune declaration.
    func reset() {
        self.value = Int.init(text) ?? 0
        decode<Int>(from: raw)
        let ready = initialized
    }
}

// Exigences de protocole : sans corps, ce ne sont pas des fonctions.
protocol Decoder {
    init?(raw: Int)
    func decode<T: Decodable>(_ type: T.Type) throws -> T
}

struct Optionals {
    func first<T>(of values: [T]) -> T?
    {
        return values.first
    }
}
