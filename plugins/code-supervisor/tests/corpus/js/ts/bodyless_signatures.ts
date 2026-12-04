// Signatures sans corps ni `;`, a type de retour : aucune n'est une fonction.
interface Port {
  fermer(): void
  lire(taille: number): Promise<string>
  abonner(rappel: (valeur: string) => void): () => void
  readonly taille: number
}

export function ouvrir(chemin: string): void
export function ouvrir(chemin: number): void
export function ouvrir(chemin: unknown) {
  connect(chemin)
}

abstract class Base {
  abstract vider(): Promise<void>
  protected journal(entree: string): void {
    append(entree)
  }
}

// Fonctions reelles a type de retour sur plusieurs lignes : toutes restent vues.
export function choisir(valeur: string):
  | Premier
  | Second {
  return lire(valeur)
}

export function charger(cle: string): Promise<
  Record<string, number>
> {
  return fetchAll(cle)
}

export function accolade(cle: string): number
{
  return cle.length
}

export function conditionnel(valeur: Valeur): Valeur extends string
  ? Texte
  : Autre {
  return convertir(valeur)
}

export function rappel(): (valeur: string) =>
  void {
  return ignorer
}
