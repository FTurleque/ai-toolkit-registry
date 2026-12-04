// Un guillemet sans fermante sur sa ligne (regex, texte) n'ouvre pas de chaine : la suite reste lue.
function listLinks(page) {
  const found = {}
  found.links = [...page.matchAll(/href="([^"]*)"/g)].map((match) => match[1])
  return found
}

function stripQuotes(raw) {
  if (/^'/.test(raw)) {
    return raw.replace(/"/g, '')
  }
  return raw.split('"').join("'")
}

// `\/` n'ouvre pas de commentaire, `\"` n'ouvre pas de chaine.
function stripSlashes(raw) {
  return raw.replace(/\//g, '').replace(/\"/g, '')
}

// Un accent grave qui ferme une classe de caracteres n'ouvre pas de gabarit.
function unquoteAll(raw) {
  return raw.replace(/['"`]/g, '').split(/[^'`]/)
}

function afterQuotes(userInput) {
  const label = "a \
suite"
  console.log(userInput + label)
  return label
}
