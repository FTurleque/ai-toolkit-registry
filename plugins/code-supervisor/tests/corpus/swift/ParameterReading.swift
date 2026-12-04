// Le `>` d'une fleche ne ferme aucune paire, chemin des fonctions generiques compris.
func observe(onChange: @escaping (Int) -> Void, queue: Int, label: String) {
    onChange(queue + label.count)
}

func apply<Value>(transform: (Value) -> Value, to value: Value, times: Int) -> Value {
    return times > 0 ? transform(value) : value
}
