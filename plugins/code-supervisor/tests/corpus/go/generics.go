// Fonctions generiques : les parametres de type separent le nom de la parenthese.
package main

func Largest[T int | float64](values []T) T {
    best := values[0]
    for _, value := range values {
        if value > best {
            best = value
        }
    }
    return best
}

func Project[K comparable, V interface{ ~[]int }](source map[K]V, keep func(K) bool) []K {
    return nil
}

func Convert[
    Input any,
    Output any,
](source Input, transform func(Input) Output) Output {
    return transform(source)
}

// Un type generique et un appel instancie ne sont pas des fonctions.
type Registry[T any] struct{ entries []T }

func use() {
    registry[string](entries)
    handlers[index](request)
}

// Un type `interface{` ou `struct{` en retour n'est pas le corps.
func Wrap[T any](value T) interface{} {
    return value
}

func Pair[T any](value T) struct{ left, right T } {
    return struct{ left, right T }{value, value}
}
