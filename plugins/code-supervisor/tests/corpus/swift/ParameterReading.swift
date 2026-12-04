// Le `>` d'une fleche ne ferme aucune paire, chemin des fonctions generiques compris.
func observe(onChange: @escaping (Int) -> Void, queue: Int, label: String) {
    onChange(queue)
}

func apply<Value>(transform: (Value) -> Value, to value: Value, times: Int) -> Value {
    return transform(value)
}
