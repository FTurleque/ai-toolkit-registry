package main

// Sans point-virgule : un appel ou une signature d'interface n'est pas une fonction.
type Closer interface {
	Close() error
	Name() (string, error)
}

func ratio(items []int) int {
	return sum(items) / len(items)
}

func next(value int) int {
	return value
}

func publish(queue *Queue) {
	flush(queue)
	defer release(queue)
	if queue.size > 0 {
		queue.pop()
	}
	register(func() {
		next(1)
	})
}

// Fonctions reelles : toutes restent vues.
func spread(
	first int,
	second int,
) (total int, err error) {
	return first + second, nil
}

func (q *Queue) Drain() []struct{ id int } {
	return q.items
}
