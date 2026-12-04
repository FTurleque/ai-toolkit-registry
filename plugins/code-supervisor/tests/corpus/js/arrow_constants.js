// Une fonction flechee affectee a une constante est une fonction.
const doubler = (valeur) => {
  return valeur * 2
}

export const charger = async (adresse) => {
  return lire(adresse)
}

const unSeul = valeur => {
  return valeur
}

let surPlusieursLignes = (
  gauche,
  droite,
) => {
  return gauche + droite
}

const avecDefaut = (fabrique = () => 1, suivant) => {
  return suivant(fabrique())
}

const court = (gauche, droite) => gauche + droite

const memoriser = (cle) => async (envoyer) => {
  envoyer(cle)
}

const Carte = ({ titre }) => (
  <section>
    <h1>{titre}</h1>
  </section>
)

const surLaLigneSuivante =
  (valeur) => {
    return valeur
  }

// Aucune fleche n'est affectee : ni parenthese, ni appel ne devient une fonction.
const somme = (premier + second)
const choisi = (valeur) ? gauche : droite
const resultats = elements.map((element) => {
  return element
})
const groupe = (valeur || defaut)
registre.surChaque((element) => {
  element()
})

// Sans accolades, le corps ne se poursuit que par la paire qu'il ouvre en fin de ligne, dans sa declaration.
const vide = () => {}, journal = {
  niveau: 1,
}
const tripler = (valeur) => valeur * 3, usine = construire({
  taille: 1,
})
const nettoyer = (texte) => texte.replace(/[<[].+/, '').trim()
const paliers = [
  1,
]
const publier = (message) => envoyer({
  message,
})
