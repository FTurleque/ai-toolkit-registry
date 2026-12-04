// Le crochet d'un key path s'ouvre apres une barre oblique inverse : sa fermante ne ferme rien d'autre.
func trier(chemins: [AnyKeyPath] = [\[Int].count, \[Int].first], limite: Int) {
    appliquer(chemins, limite)
}
