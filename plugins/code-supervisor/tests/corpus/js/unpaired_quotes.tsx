// Apostrophe dans un texte JSX, et barres obliques entre balises : le code qui suit reste lu.
export function Notice({ limit }: { limit: number }) {
  return <p>L'accueil / <b>in</b> : /mois {limit} 100 % / <i title="a/b">of</i></p>
}

export function afterNotice(userInput: string) {
  const half = console.log(userInput) / 2
  return half
}

// La valeur d'un attribut peut courir sur plusieurs lignes : `/*` et `//` n'y ouvrent pas de commentaire.
export function Upload({ onPick }: { onPick: () => void }) {
  return (
    <input accept="image/png,
      image/*" title="voir
      http://exemple.invalid" onClick={() => console.log('onPick')} />
  )
}

// Une accolade echappee dont la fermante est nue ne desequilibre pas la fonction.
export function fill(template: string) {
  const filled = template.replace(/\{(\w+)}/g, '$1')
  return filled.replace(/\{\{(\w+)}}/g, '$1')
}

export function afterFill(userInput: string) {
  const filled = console.log(userInput)
  return filled
}
