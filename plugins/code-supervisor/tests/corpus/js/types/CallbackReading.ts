// Un argument qui est une fonction a fleche fait de la ligne un appel, mesure sous le nom de l'appele.
test('ne reference que le paquet', () => {
  verify()
})

watch(source, async (value: string): Promise<void> => {
  await publish(value)
})

// Un rappel dans un objet d'options reste mesure sous le nom de l'appele.
configure({
  onReady: () => {
    start()
  },
})

// La lecture s'arrete a la fleche du rappel : une expression reguliere de son corps, qui desequilibre les
// parentheses, ne raccourcit pas la fonction.
test('lit les adresses', (contexte) => {
  const urls = [...css.matchAll(/url\(([^)]+)\)/g)].map((match) => match[1])
  contexte.check(urls)
  contexte.done()
})
