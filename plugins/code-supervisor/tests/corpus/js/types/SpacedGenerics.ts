// Un generique ecrit avec des blancs autour de `<` reste un seul parametre.
export function charger(index: Map < string, number >, source: string, taille: number) {
  return index.get(source) ?? taille
}

export function indexer(table: Map < string, Array < number > >, cle: string) {
  return table.get(cle)
}

// `<-1` ouvre des arguments de type : ce n'est pas le canal de Go.
export function borner(plage: Range<-1, 1>, valeur: number) {
  return plage.contains(valeur)
}

// Des comparaisons ecrites entre blancs ne fusionnent pas les parametres.
export function encadrer(bas = Taille < maximum, haut = niveau > 0, libelle = '') {
  return bas || haut ? libelle : null
}

// Une parenthese echappee dans une expression reguliere ne cache pas le rappel.
retry(/\)$/, async () => {
  await relancer()
})

// Un `>` suivi d'un nombre compare : les deux arguments restent distincts.
retry(Config.Max < limit, size > 0, async () => {
  await relancer()
})

check(Total<-1, size>0, () => {
  signaler()
})
