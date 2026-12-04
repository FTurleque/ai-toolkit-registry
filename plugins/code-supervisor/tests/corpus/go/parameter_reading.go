package demo

// Le `<` d'un canal n'ouvre aucune paire : la fonction est vue avec tous ses parametres.
func Drain(source <-chan int, sink chan<- int, limit int) {
	for index := 0; index < limit; index++ {
		sink <- <-source
	}
}

func Merge[Item any](left <-chan Item, size int, right <-chan Item) <-chan Item {
	return fanIn(left, size, right)
}
