export class Selecteur {
  match(chemin) {
    return chemin
  }

  and(autre) {
    return autre
  }

  static or(autre) {
    return autre
  }

  async assert(condition) {
    await condition
  }
}

export function lambda(valeur) {
  return valeur
}

// Des appels, sans `;` : aucun n'est une declaration.
assert(condition)
verifier(() => {
  assert(valeur, () => {
    compter()
  })
  match(chemin)
  {
    compter()
  }
})
