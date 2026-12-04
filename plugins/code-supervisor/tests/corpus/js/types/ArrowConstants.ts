export const doubler = (valeur: number): number => {
  return valeur * 2
}

export const traiter: Gestionnaire<Evenement> = async (evenement) => {
  return evenement
}

const identite = <Valeur,>(valeur: Valeur): Valeur => {
  return valeur
}

const filtrer = <Entree extends { id: string }>(entrees: Entree[]): Promise<Entree[]> => {
  return envoyer(entrees)
}

const estTexte = (valeur: unknown): valeur is string => {
  return typeof valeur === 'string'
}

export const lireCode = (): { code: number } => {
  return { code: 1 }
}

const relier: (suite: (code: number) => void) => void = (suite) => {
  suite(0)
}

const annoncer = (rappel: (code: number) => void, code: number) => {
  rappel(code)
}

// Types et declarations : une fleche y decrit une signature, sans corps.
type Rappel = (code: number) => {
  accepte: boolean
}
declare const fermer: (code: number) => void
const inactif: (code: number) => void = rien
let attente: () => Promise<void>

// Corps-expression : mesure jusqu'a la fermante de ce que sa premiere ligne laisse ouvert.
const signaler = (message: string) => contexte.ajouter({
  code: 'invalide',
  message,
})

// Signatures au nom reserve et au type de retour objet : sans corps.
export class Recherche {
  match(requete: string, page: number): {
    trouve: boolean
  }
  static assert(valeur: unknown, nom: string): asserts valeur is {
    code: number
  }
  and(autre: Recherche): { total: number }
  or(autre: Recherche): { total: number } {
    return { total: 1 }
  }
}

export function match(texte: string): { total: number }
declare function assert(valeur: unknown): asserts valeur is {
  code: number
}
